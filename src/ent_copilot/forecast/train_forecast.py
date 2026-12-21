"""Phase 4a – Dự báo lượt khám 7 ngày tới & nhu cầu thuốc theo PM2.5/thời tiết (walk-forward).

DỮ LIỆU VẬN HÀNH LÀ MÔ PHỎNG (data/sim, Phase 2); dữ liệu môi trường là THẬT (Open-Meteo).

Chạy:    python -m ent_copilot.forecast.train_forecast
Đầu vào: data/sim/daily_visits.csv, data/sim/daily_demand.csv, config.yaml > forecast
Đầu ra:
    data/interim/forecast_visits_test.csv   mỗi dòng = (điểm dự báo, ngày đích, h): thực tế + dự báo các mô hình
    data/interim/forecast_sku_daily.csv     dự báo nhu cầu từng mã thuốc (đầu vào backtest tủ thuốc)
    outputs/experiment_results.json > forecast.*   (MAE, MAPE, WAPE, phát hiện tuần cao điểm, nhu cầu thuốc)

Thiết kế:
- Điểm dự báo (origin) = tối Chủ nhật, dự báo Thứ Hai..Chủ nhật tuần sau (h = 1..7).
- Walk-forward: tập kiểm tra = 52 tuần cuối; mô hình huấn luyện lại mỗi `refit_every_weeks` tuần
  chỉ bằng dữ liệu trước điểm dự báo (không rò rỉ tương lai).
- 3 bộ đặc trưng:
    calendar     lịch (thứ, tháng, Tết) + lượt khám quá khứ tại điểm dự báo
    env_obs      + PM2.5/nhiệt độ ĐÃ QUAN SÁT đến điểm dự báo (thực tế triển khai được ngay)
    env_oracle   + PM2.5/nhiệt độ THẬT của ngày đích (cận trên – tương đương dự báo AQI 5–7 ngày hoàn hảo)
- Mô hình: Seasonal Naive (cùng thứ tuần trước) → Ridge (log1p) → LightGBM (Poisson).
- Nhu cầu thuốc: top-down = dự báo lượt khám × (đơn vị thuốc / lượt khám, cửa sổ trượt 56 ngày).
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ent_copilot.common.config import load_config, project_path, setup_console
from ent_copilot.common.results import save_result

FEATS_CAL = ["h", "dow_sin", "dow_cos", "is_weekend", "mon_sin", "mon_cos", "tet_after",
             "lag_same_dow", "mean7", "mean28", "mean364_same_month"]
FEATS_ENV_OBS = ["pm_o0", "pm_o3", "pm_o7", "pm_o14", "temp_o3", "dtemp_o"]
FEATS_ENV_ORACLE = ["pm25_lag13_t", "temp_shock_t"]
FEATURE_SETS = {
    "calendar": FEATS_CAL,
    "env_obs": FEATS_CAL + FEATS_ENV_OBS,
    "env_oracle": FEATS_CAL + FEATS_ENV_OBS + FEATS_ENV_ORACLE,
}


# ----------------------------------------------------------------------------- dữ liệu
def load_daily(cfg: dict) -> pd.DataFrame:
    d = pd.read_csv(project_path("data", "sim", "daily_visits.csv"), parse_dates=["date"])
    d = d.sort_values("date").reset_index(drop=True)
    sc = cfg["simulation"]
    d["tet_after"] = 0
    lo, hi = sc["tet_closed_days"]
    for t in pd.to_datetime(sc["lunar_new_year"]):
        m = (d["date"] > t + pd.Timedelta(days=hi)) & (d["date"] <= t + pd.Timedelta(days=hi + 7))
        d.loc[m, "tet_after"] = 1
    return d


def origin_features(d: pd.DataFrame) -> pd.DataFrame:
    """Đặc trưng biết được tại điểm dự báo t (chỉ dùng dữ liệu ≤ t)."""
    v = d["visits"].where(d["open"])  # ngày nghỉ Tết -> NaN, không kéo trung bình xuống
    o = pd.DataFrame({"date": d["date"]})
    o["mean7"] = v.rolling(7, min_periods=3).mean()
    o["mean28"] = v.rolling(28, min_periods=10).mean()
    pm = d["pm25_mean"]
    o["pm_o0"] = pm
    o["pm_o3"] = pm.rolling(3).mean()
    o["pm_o7"] = pm.rolling(7).mean()
    o["pm_o14"] = pm.rolling(14).mean()
    o["temp_o3"] = d["temperature_2m_mean"].rolling(3).mean()
    o["dtemp_o"] = o["temp_o3"] - o["temp_o3"].shift(3)
    return o


def build_rows(d: pd.DataFrame, origins: pd.DatetimeIndex, horizon: int) -> pd.DataFrame:
    """Mỗi dòng = (origin, h): đặc trưng tại origin + lịch của ngày đích + biến đích."""
    of = origin_features(d).set_index("date")
    dd = d.set_index("date")
    vis_open = dd["visits"].where(dd["open"])
    month_mean = vis_open.groupby([vis_open.index.year, vis_open.index.month]).mean()
    rows = []
    for t in origins:
        base = of.loc[t]
        for h in range(1, horizon + 1):
            td = t + pd.Timedelta(days=h)
            if td not in dd.index:
                continue
            same = td - pd.Timedelta(days=7)
            lag = vis_open.get(same, np.nan)
            if np.isnan(lag):
                lag = vis_open.get(same - pd.Timedelta(days=7), np.nan)
            prev_year = (td.year - 1, td.month)
            rows.append({
                "origin": t, "date": td, "h": h,
                "dow_sin": np.sin(2 * np.pi * td.dayofweek / 7), "dow_cos": np.cos(2 * np.pi * td.dayofweek / 7),
                "is_weekend": int(td.dayofweek >= 5),
                "mon_sin": np.sin(2 * np.pi * td.month / 12), "mon_cos": np.cos(2 * np.pi * td.month / 12),
                "tet_after": int(dd.at[td, "tet_after"]), "open": bool(dd.at[td, "open"]),
                "lag_same_dow": lag, "mean7": base["mean7"], "mean28": base["mean28"],
                "mean364_same_month": month_mean.get(prev_year, np.nan),
                **{k: base[k] for k in FEATS_ENV_OBS},
                "pm25_lag13_t": dd.at[td, "pm25_lag13"], "temp_shock_t": dd.at[td, "temp_shock"],
                "y": dd.at[td, "visits"],
            })
    X = pd.DataFrame(rows)
    # năm đầu chưa có "cùng tháng năm trước": dùng trung bình 28 ngày
    X["mean364_same_month"] = X["mean364_same_month"].fillna(X["mean28"])
    return X


# ----------------------------------------------------------------------------- mô hình
def make_model(name: str, fc: dict, seed: int):
    if name == "ridge":
        return make_pipeline(StandardScaler(), Ridge(alpha=fc["ridge_alpha"]))
    p = fc["lgbm"]
    return LGBMRegressor(objective="poisson", n_estimators=p["n_estimators"], learning_rate=p["learning_rate"],
                         num_leaves=p["num_leaves"], min_child_samples=p["min_child_samples"],
                         subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=seed, verbose=-1)


def fit_predict(name: str, feats: list[str], train: pd.DataFrame, test: pd.DataFrame, fc: dict, seed: int):
    tr = train[train["open"]].dropna(subset=feats + ["y"])
    m = make_model(name, fc, seed)
    if name == "ridge":
        m.fit(tr[feats], np.log1p(tr["y"]))
        pred = np.expm1(m.predict(test[feats].fillna(tr[feats].median())))
    else:
        m.fit(tr[feats], tr["y"])
        pred = m.predict(test[feats])
    return np.where(test["open"], np.clip(pred, 0, None), 0.0)


def metrics(y: np.ndarray, p: np.ndarray) -> dict:
    err = np.abs(y - p)
    return {"mae": round(float(err.mean()), 3),
            "mape_pct": round(float((err / np.maximum(y, 1)).mean() * 100), 2),
            "wape_pct": round(float(err.sum() / y.sum() * 100), 2),
            "bias_pct": round(float((p - y).sum() / y.sum() * 100), 2)}


def peak_metrics(weekly: pd.DataFrame, col: str, thr: float) -> dict:
    actual = weekly["y"] >= thr
    pred = weekly[col] >= thr
    tp = int((actual & pred).sum()); fp = int((~actual & pred).sum()); fn = int((actual & ~pred).sum())
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return {"precision": round(prec, 3), "recall": round(rec, 3), "f1": round(f1, 3), "tp": tp, "fp": fp, "fn": fn}


# ----------------------------------------------------------------------------- chính
def main() -> None:
    setup_console()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--quick", action="store_true", help="chạy nhanh (ít cây LightGBM) để thử code")
    args = ap.parse_args()

    cfg = load_config()
    fc = cfg["forecast"]
    seed = cfg["project"]["seed"]
    if args.quick:
        fc = {**fc, "lgbm": {**fc["lgbm"], "n_estimators": 60}}
    H = fc["horizon_days"]
    d = load_daily(cfg)
    test_start = pd.Timestamp(fc["test_start"])
    last = d["date"].max()
    origins_all = pd.DatetimeIndex(d["date"][(d["date"] >= d["date"].min() + pd.Timedelta(days=28))
                                             & (d["date"] <= last - pd.Timedelta(days=1))])
    test_origins = pd.date_range(test_start, last - pd.Timedelta(days=H), freq="7D")
    print(f"Tập kiểm tra: {len(test_origins)} điểm dự báo hàng tuần, {test_origins[0].date()} → "
          f"{(test_origins[-1] + pd.Timedelta(days=H)).date()}")

    rows_all = build_rows(d, origins_all, H)
    test = rows_all[rows_all["origin"].isin(test_origins)].copy()
    test["seasonal_naive"] = np.where(test["open"], test["lag_same_dow"].fillna(test["mean7"]), 0.0)

    model_specs = [("ridge", fs) for fs in FEATURE_SETS] + [("lgbm", fs) for fs in FEATURE_SETS]
    preds = {f"{m}_{fs}": np.full(len(test), np.nan) for m, fs in model_specs}
    refit = fc["refit_every_weeks"]
    for k in range(0, len(test_origins), refit):
        block = test_origins[k:k + refit]
        cutoff = block[0]
        # chỉ dùng các dòng mà ngày đích ≤ điểm dự báo đầu khối (đã quan sát được)
        train = rows_all[rows_all["date"] <= cutoff]
        idx = test["origin"].isin(block).to_numpy()
        for m, fs in model_specs:
            preds[f"{m}_{fs}"][idx] = fit_predict(m, FEATURE_SETS[fs], train, test[idx], fc, seed)
        print(f"  refit {k // refit + 1}/{-(-len(test_origins) // refit)} (dữ liệu đến {cutoff.date()})")
    for k, v in preds.items():
        test[k] = v

    model_cols = ["seasonal_naive"] + list(preds)
    # Mốc tham chiếu (KHÔNG phải mô hình): kỳ vọng thật μ của bộ mô phỏng -> sai số không thể giảm thêm
    # do nhiễu ngẫu nhiên Negative Binomial. Chỉ có được vì dữ liệu là MÔ PHỎNG.
    test["true_mu"] = np.where(test["open"], test["date"].map(d.set_index("date")["mu"]), 0.0)
    ref_cols = model_cols + ["true_mu"]
    ev = test[test["open"]]
    by_model = {c: metrics(ev["y"].to_numpy(), ev[c].to_numpy()) for c in ref_cols}
    by_h = {c: [round(float(np.abs(g["y"] - g[c]).mean()), 3) for _, g in ev.groupby("h")] for c in ref_cols}

    # tuần cao điểm: tổng tuần ≥ phân vị 75% các tuần trong 52 tuần trước tập kiểm tra
    dd = d.set_index("date")
    hist = dd.loc[test_start - pd.Timedelta(days=364):test_start - pd.Timedelta(days=1), "visits"]
    thr = float(hist.resample("W-SUN").sum().quantile(fc["peak_week_quantile"]))
    weekly = test.groupby("origin")[["y"] + ref_cols].sum()
    weekly = weekly[weekly["y"] > 0]  # bỏ tuần nghỉ Tết
    peaks = {c: peak_metrics(weekly, c, thr) for c in ref_cols}

    realistic = [c for c in model_cols if not c.endswith("env_oracle")]
    best = min(realistic, key=lambda c: by_model[c]["mae"])
    naive_mae = by_model["seasonal_naive"]["mae"]
    print("\nMAE lượt khám/ngày (ngày mở cửa):")
    for c in ref_cols:
        print(f"  {c:22s} MAE={by_model[c]['mae']:6.2f}  MAPE={by_model[c]['mape_pct']:5.1f}%  "
              f"F1 tuần cao điểm={peaks[c]['f1']:.2f}")

    # ---------------- nhu cầu thuốc (top-down)
    dem = pd.read_csv(project_path("data", "sim", "daily_demand.csv"), parse_dates=["date"]).set_index("date")
    skus = list(dem.columns)
    win = fc["sku_ratio_window_days"]
    vis = dd["visits"]
    sku_rows, sku_week = [], []
    for t in test_origins:
        past = slice(t - pd.Timedelta(days=win - 1), t)
        ratio = dem.loc[past].sum() / max(vis.loc[past].sum(), 1)
        g = test[test["origin"] == t]
        for _, r in g.iterrows():
            for s in skus:
                sku_rows.append({"origin": t, "date": r["date"], "h": r["h"], "drug_id": s,
                                 "fcst": float(r[best] * ratio[s]), "actual": int(dem.at[r["date"], s])})
        wk = slice(t + pd.Timedelta(days=1), t + pd.Timedelta(days=H))
        last_wk = slice(t - pd.Timedelta(days=H - 1), t)
        for s in skus:
            sku_week.append({"origin": t, "drug_id": s, "actual": dem.loc[wk, s].sum(),
                             "top_down": float((g[best].to_numpy() * ratio[s]).sum()),
                             "naive": dem.loc[last_wk, s].sum()})
    sku_daily = pd.DataFrame(sku_rows)
    sw = pd.DataFrame(sku_week)
    wape = lambda a, p: float(np.abs(a - p).sum() / a.sum() * 100)
    sku_wape = {s: {"top_down": round(wape(g["actual"], g["top_down"]), 1), "naive": round(wape(g["actual"], g["naive"]), 1)}
                for s, g in sw.groupby("drug_id")}
    sku_total = {"top_down_wape_pct": round(wape(sw["actual"], sw["top_down"]), 2),
                 "naive_wape_pct": round(wape(sw["actual"], sw["naive"]), 2)}

    # ---------------- dự báo 7 ngày TỚI (sau ngày dữ liệu cuối) bằng mô hình tốt nhất, huấn luyện trên toàn bộ dữ liệu
    m_name, fs_name = best.split("_", 1) if best != "seasonal_naive" else ("ridge", "calendar")
    fut_dates = pd.date_range(last + pd.Timedelta(days=1), periods=H)
    fut = pd.DataFrame({"date": fut_dates, "open": True, "visits": np.nan, "tet_after": 0})
    d_ext = pd.concat([d, fut], ignore_index=True)
    rows_next = build_rows(d_ext, pd.DatetimeIndex([last]), H)
    pred_next = fit_predict(m_name, FEATURE_SETS[fs_name], rows_all, rows_next, fc, seed)
    ratio_all = dem.loc[last - pd.Timedelta(days=win - 1):last].sum() / max(vis.loc[last - pd.Timedelta(days=win - 1):last].sum(), 1)
    nxt = pd.DataFrame({"date": rows_next["date"], "visits_fcst": np.round(pred_next, 1)})
    for s in skus:
        nxt[s] = np.round(pred_next * ratio_all[s], 1)
    nxt.assign(simulated=True).to_csv(project_path("data", "interim", "forecast_next7.csv"), index=False)

    # ---------------- lưu
    test.to_csv(project_path("data", "interim", "forecast_visits_test.csv"), index=False)
    sku_daily.assign(simulated=True).to_csv(project_path("data", "interim", "forecast_sku_daily.csv"), index=False)

    n_test = int(len(ev))
    split = f"walk-forward weekly, test {test_origins[0].date()}..{(test_origins[-1] + pd.Timedelta(days=H)).date()}"
    save_result("forecast.visits", {
        "horizon_days": H, "test_origins": len(test_origins), "refit_every_weeks": refit,
        "by_model": by_model, "mae_by_horizon": by_h,
        "best_realistic_model": best,
        "best_vs_naive_mae_reduction_pct": round((1 - by_model[best]["mae"] / naive_mae) * 100, 1),
        "env_gain_lgbm_mae_pct": round((1 - by_model["lgbm_env_obs"]["mae"] / by_model["lgbm_calendar"]["mae"]) * 100, 1),
        "env_gain_ridge_mae_pct": round((1 - by_model["ridge_env_obs"]["mae"] / by_model["ridge_calendar"]["mae"]) * 100, 1),
        "oracle_gain_lgbm_mae_pct": round((1 - by_model["lgbm_env_oracle"]["mae"] / by_model["lgbm_calendar"]["mae"]) * 100, 1),
        "test_mean_visits": round(float(ev["y"].mean()), 2),
        "noise_floor_mae": by_model["true_mu"]["mae"],
        "best_gap_to_floor_pct": round((by_model[best]["mae"] / by_model["true_mu"]["mae"] - 1) * 100, 1),
    }, simulated=True, n=n_test, split=split,
        note="Dự báo lượt khám 1–7 ngày; dữ liệu vận hành MÔ PHỎNG, môi trường thật")
    save_result("forecast.peak_weeks", {
        "threshold_visits_week": round(thr, 1), "quantile": fc["peak_week_quantile"],
        "n_weeks": int(len(weekly)), "n_peak_weeks_actual": int((weekly["y"] >= thr).sum()),
        "by_model": peaks,
    }, simulated=True, n=int(len(weekly)), split=split, note="Tuần cao điểm = tổng tuần ≥ P75 của 52 tuần trước")
    save_result("forecast.drug_demand", {
        "method": f"top-down: {best} × tỉ lệ đơn vị/lượt khám {win} ngày", **sku_total, "by_sku": sku_wape,
    }, simulated=True, n=int(len(sw)), split=split, note="WAPE nhu cầu tuần theo mã thuốc")
    save_result("forecast.next7", {
        "origin": str(last.date()), "model": best,
        "visits_by_day": {str(r.date.date()): float(r.visits_fcst) for r in nxt.itertuples()},
        "visits_week_total": round(float(nxt["visits_fcst"].sum()), 1),
        "drug_units_week": {s: round(float(nxt[s].sum()), 1) for s in skus},
    }, simulated=True, n=H, split="fit on all data", note="Dự báo tuần tới cho demo (MÔ PHỎNG)")
    print(f"\nMô hình thực tế tốt nhất: {best} (giảm {round((1 - by_model[best]['mae'] / naive_mae) * 100, 1)}% MAE "
          f"so với Seasonal Naive)")
    print(f"Nhu cầu thuốc theo tuần – WAPE: top-down {sku_total['top_down_wape_pct']}% | "
          f"naive {sku_total['naive_wape_pct']}%")


if __name__ == "__main__":
    main()
