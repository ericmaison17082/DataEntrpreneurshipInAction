"""Phase 4b – Backtest tủ thuốc 52 tuần: Thủ công vs FEFO (định mức cố định) vs FEFO + dự báo.

DỮ LIỆU MÔ PHỎNG: nhu cầu thuốc lấy từ data/sim/daily_demand.csv (Phase 2); dự báo từ Phase 4a.
Mọi tham số chi phí/hạn dùng/giao hàng là GIẢ ĐỊNH trong config.yaml > inventory, simulation.

Chạy:    python -m ent_copilot.inventory.backtest            (cần chạy train_forecast trước)
Đầu vào: data/sim/daily_demand.csv, data/sim/sku_master.csv, data/interim/forecast_sku_daily.csv
Đầu ra:  data/interim/inventory_backtest_runs.csv (mỗi lần lặp × chính sách)
         outputs/experiment_results.json > inventory.backtest, inventory.tradeoff

Ba chính sách (cùng nhu cầu, cùng tồn đầu kỳ, cùng quy trình nhà cung cấp):
  manual         kiểm kho mỗi Chủ nhật, nhập bù lên mức CỐ ĐỊNH = k tuần tiêu thụ TB năm trước;
                 xuất lô NGẪU NHIÊN (không theo hạn dùng) – mô tả cách làm bằng sổ/Excel.
  fefo_fixed     như manual nhưng xuất theo FEFO (lô hết hạn trước xuất trước) – tách riêng lợi ích FEFO.
  fefo_forecast  FEFO + mức nhập bù = dự báo 10 ngày tới + tồn an toàn z·σ; chỉ tính các lô còn hạn
                 sau chu kỳ vào tồn khả dụng (hệ thống biết hạn từng lô).
Nhà cung cấp: giao sau 1–3 ngày; lô giao tới còn 35–95% hạn dùng (có lô cận date).
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from ent_copilot.common.config import load_config, project_path, setup_console
from ent_copilot.common.results import save_result

DAYS_PER_MONTH = 30.44


@dataclass
class SkuState:
    lots: list = field(default_factory=list)      # [qty, expiry_day_index, flagged]
    pipeline: list = field(default_factory=list)  # [arrival_day, qty]


def run_policy(policy: str, dem: np.ndarray, sku: pd.DataFrame, S_manual: np.ndarray, fc: dict | None,
               inv: dict, sc: dict, rep: int, review_days: set, issue_rule: str, z: float) -> dict:
    """Mô phỏng 1 chính sách trong 1 lần lặp. dem: [ngày, sku]."""
    T, K = dem.shape
    rng = np.random.default_rng(10_000 + rep)          # nhà cung cấp (cùng hạt giống cho mọi chính sách)
    rng_init = np.random.default_rng(20_000 + rep)     # tồn đầu kỳ giống nhau
    rng_issue = np.random.default_rng(30_000 + rep)
    life = (sku["shelf_life_months"].to_numpy() * DAYS_PER_MONTH).astype(int)
    cost = sku["unit_price_vnd"].to_numpy() * inv["purchase_cost_share"]
    margin = sku["unit_price_vnd"].to_numpy() * (1 - inv["purchase_cost_share"])
    lo_share, hi_share = sc["supplier_remaining_life_share"]
    lt_lo, lt_hi = sc["lead_time_days"]
    near = inv["near_expiry_days"]
    cover = inv["coverage_days"]

    st = []
    for k in range(K):
        q = int(round(S_manual[k]))
        a, b = q // 2, q - q // 2
        st.append(SkuState(lots=[[a, int(rng_init.uniform(0.2, 0.9) * life[k]), False],
                                 [b, int(rng_init.uniform(0.2, 0.9) * life[k]), False]]))

    m = dict(demand=0, unmet=0, stockout_sku_days=0, stockout_days=0, expired_units=0, expired_value=0.0,
             inv_value_sum=0.0, lost_margin=0.0, orders=0, near_alert_lots=0, near_alert_then_expired=0)
    for t in range(T):
        any_out = False
        for k in range(K):
            s = st[k]
            # 1) nhận hàng
            arrived = [p for p in s.pipeline if p[0] == t]
            for _, q in arrived:
                s.lots.append([q, t + int(rng.uniform(lo_share, hi_share) * life[k]), False])
            s.pipeline = [p for p in s.pipeline if p[0] != t]
            # 2) hủy lô hết hạn
            keep = []
            for lot in s.lots:
                if lot[1] <= t and lot[0] > 0:
                    m["expired_units"] += lot[0]
                    m["expired_value"] += lot[0] * cost[k]
                    m["near_alert_then_expired"] += int(lot[2])
                elif lot[0] > 0:
                    keep.append(lot)
            s.lots = keep
            # 3) cảnh báo cận date (đếm 1 lần/lô)
            for lot in s.lots:
                if not lot[2] and lot[1] - t <= near:
                    lot[2] = True
                    m["near_alert_lots"] += 1
            # 4) xuất thuốc theo đơn
            need = int(dem[t, k])
            m["demand"] += need
            if policy == "manual" and issue_rule == "random":
                order = rng_issue.permutation(len(s.lots))
            elif policy == "manual" and issue_rule == "lifo":
                order = np.arange(len(s.lots))[::-1]
            else:
                order = np.argsort([lot[1] for lot in s.lots], kind="stable")
            for i in order:
                if need == 0:
                    break
                take = min(need, s.lots[i][0])
                s.lots[i][0] -= take
                need -= take
            s.lots = [lot for lot in s.lots if lot[0] > 0]
            if need > 0:
                m["unmet"] += need
                m["lost_margin"] += need * margin[k]
                m["stockout_sku_days"] += 1
                any_out = True
            # 5) kiểm kho cuối ngày & đặt hàng
            on_hand = sum(lot[0] for lot in s.lots)
            m["inv_value_sum"] += on_hand * cost[k]
            if t in review_days:
                on_order = sum(q for _, q in s.pipeline)
                if policy == "fefo_forecast":
                    f, sigma = fc[(t, k)]
                    target = f + z * sigma
                    usable = sum(lot[0] for lot in s.lots if lot[1] > t + cover)
                    qty = int(np.ceil(target - usable - on_order))
                else:
                    qty = int(np.ceil(S_manual[k] - on_hand - on_order))
                if qty > 0:
                    s.pipeline.append([t + int(rng.integers(lt_lo, lt_hi + 1)), qty])
                    m["orders"] += 1
        m["stockout_days"] += int(any_out)
    m["avg_inv_value"] = m["inv_value_sum"] / T
    m["holding_cost"] = m["avg_inv_value"] * inv["holding_cost_rate_year"] * T / 365
    m["total_cost"] = m["expired_value"] + m["holding_cost"] + m["lost_margin"]
    m["fill_rate_pct"] = 100 * (1 - m["unmet"] / max(m["demand"], 1))
    del m["inv_value_sum"]
    return m


def forecast_table(fcst: pd.DataFrame, dates: pd.DatetimeIndex, skus: list[str], cover: int) -> dict:
    """{(chỉ số ngày review, chỉ số sku): (nhu cầu dự báo trong `cover` ngày, σ)} – σ chỉ từ sai số quá khứ."""
    pos = {d: i for i, d in enumerate(dates)}
    out, hist_err = {}, {s: [] for s in skus}
    for origin, g in fcst.groupby("origin"):
        if origin not in pos:
            continue
        for k, s in enumerate(skus):
            gs = g[g["drug_id"] == s].sort_values("h")
            f7 = gs["fcst"].to_numpy()
            f = f7.sum() + (cover - len(f7)) * f7.mean()
            errs = hist_err[s]
            sigma_w = np.std(errs, ddof=1) if len(errs) >= 4 else 0.25 * f7.sum()  # dự phòng 4 tuần đầu
            out[(pos[origin], k)] = (f, sigma_w * np.sqrt(cover / 7))
            hist_err[s].append(gs["actual"].sum() - f7.sum())  # chỉ dùng cho các tuần SAU
    return out


def summarize(runs: pd.DataFrame, cols: list[str]) -> dict:
    out = {}
    for pol, g in runs.groupby("policy"):
        out[pol] = {}
        for c in cols:
            v = g[c].to_numpy(dtype=float)
            half = 1.96 * v.std(ddof=1) / np.sqrt(len(v))
            out[pol][c] = {"mean": round(float(v.mean()), 2), "ci95": [round(float(v.mean() - half), 2),
                                                                    round(float(v.mean() + half), 2)]}
    return out


def main() -> None:
    setup_console()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reps", type=int, default=None, help="số lần lặp (mặc định config)")
    args = ap.parse_args()
    cfg = load_config()
    inv, sc = cfg["inventory"], cfg["simulation"]
    reps = args.reps or inv["replications"]

    sku = pd.read_csv(project_path("data", "sim", "sku_master.csv"))
    skus = sku["drug_id"].tolist()
    dem_all = pd.read_csv(project_path("data", "sim", "daily_demand.csv"), parse_dates=["date"]).set_index("date")[skus]
    start = pd.Timestamp(inv["backtest_start"])
    dates = pd.date_range(start - pd.Timedelta(days=1), periods=inv["backtest_days"] + 1)  # gồm Chủ nhật trước
    dem = dem_all.reindex(dates, fill_value=0).to_numpy()
    hist = dem_all.loc[start - pd.Timedelta(days=364):start - pd.Timedelta(days=1)]
    weekly_mean = hist.sum().to_numpy() / 52
    review_days = {i for i, d in enumerate(dates) if d.dayofweek == 6 and i < len(dates) - 1}  # ngày cuối: không cần đặt

    fpath = project_path("data", "interim", "forecast_sku_daily.csv")
    if not fpath.exists():
        raise SystemExit("Chưa có dự báo: chạy python -m ent_copilot.forecast.train_forecast trước.")
    fc = forecast_table(pd.read_csv(fpath, parse_dates=["origin", "date"]), dates, skus, inv["coverage_days"])
    missing = [i for i in review_days if (i, 0) not in fc]
    if missing:
        raise SystemExit(f"Thiếu dự báo cho {len(missing)} ngày kiểm kho – kiểm tra forecast.test_start.")

    rule = inv["manual_issue_rule"]
    rows = []
    configs = [("manual", inv["manual_cover_weeks"], None), ("fefo_fixed", inv["manual_cover_weeks"], None),
               ("fefo_forecast", inv["manual_cover_weeks"], inv["service_z"])]
    configs += [("manual", c, None) for c in inv["manual_cover_grid"] if c != inv["manual_cover_weeks"]]
    configs += [("fefo_forecast", inv["manual_cover_weeks"], z) for z in inv["service_z_grid"] if z != inv["service_z"]]
    for rep in range(reps):
        for pol, cw, z in configs:
            m = run_policy(pol, dem, sku, cw * weekly_mean, fc, inv, sc, rep, review_days, rule, z or 0.0)
            rows.append({"rep": rep, "policy": pol, "cover_weeks": cw if pol != "fefo_forecast" else None,
                         "z": z, **m})
        if rep % 10 == 0:
            print(f"  lần lặp {rep + 1}/{reps}")
    runs = pd.DataFrame(rows).assign(simulated=True)
    runs.to_csv(project_path("data", "interim", "inventory_backtest_runs.csv"), index=False)

    cols = ["fill_rate_pct", "unmet", "stockout_days", "stockout_sku_days", "expired_units", "expired_value",
            "avg_inv_value", "holding_cost", "lost_margin", "total_cost", "orders", "near_alert_lots",
            "near_alert_then_expired"]
    main_runs = runs[((runs["policy"] != "fefo_forecast") & (runs["cover_weeks"] == inv["manual_cover_weeks"]))
                     | ((runs["policy"] == "fefo_forecast") & (runs["z"] == inv["service_z"]))]
    summ = summarize(main_runs, cols)
    man, ff = summ["manual"], summ["fefo_forecast"]
    pct = lambda a, b: round((1 - b / a) * 100, 1) if a else None
    paired = main_runs.pivot_table(index="rep", columns="policy", values="total_cost")
    saving = paired["manual"] - paired["fefo_forecast"]
    save_result("inventory.backtest", {
        "days": int(inv["backtest_days"]), "skus": len(skus), "replications": reps,
        "manual_cover_weeks": inv["manual_cover_weeks"], "manual_issue_rule": rule, "service_z": inv["service_z"],
        "demand_units_year": int(main_runs["demand"].iloc[0]),
        "policies": summ,
        "expired_value_reduction_pct": pct(man["expired_value"]["mean"], ff["expired_value"]["mean"]),
        "stockout_days_reduction_pct": pct(man["stockout_days"]["mean"], ff["stockout_days"]["mean"]),
        "avg_inv_value_reduction_pct": pct(man["avg_inv_value"]["mean"], ff["avg_inv_value"]["mean"]),
        "total_cost_saving_vnd_year": {"mean": round(float(saving.mean())),
                                       "ci95": [round(float(saving.mean() - 1.96 * saving.std(ddof=1) / np.sqrt(len(saving)))),
                                                round(float(saving.mean() + 1.96 * saving.std(ddof=1) / np.sqrt(len(saving))))]},
    }, simulated=True, n=reps, split=f"backtest {dates[1].date()}..{dates[-1].date()}",
        note="Chi phí = giá trị thuốc hủy + chi phí giữ tồn + lãi gộp mất do thiếu thuốc (giá nhập 75% giá bán, GIẢ ĐỊNH)")

    grid = runs.groupby(["policy", "cover_weeks", "z"], dropna=False)[
        ["fill_rate_pct", "avg_inv_value", "expired_value", "stockout_days", "total_cost"]].mean().round(2).reset_index()
    # so sánh CÙNG mức phục vụ: nội suy tồn kho thủ công tại fill rate của từng điểm FEFO+dự báo
    mg = grid[grid["policy"] == "manual"].sort_values("fill_rate_pct")
    eq = []
    for _, r in grid[grid["policy"] == "fefo_forecast"].iterrows():
        inv_manual = float(np.interp(r["fill_rate_pct"], mg["fill_rate_pct"], mg["avg_inv_value"]))
        eq.append({"z": r["z"], "fill_rate_pct": r["fill_rate_pct"], "avg_inv_value": r["avg_inv_value"],
                   "manual_avg_inv_value_same_fill": round(inv_manual),
                   "inv_reduction_pct": round((1 - r["avg_inv_value"] / inv_manual) * 100, 1)})
    tradeoff = [{k: (None if pd.isna(v) else v) for k, v in r.items()} for r in grid.to_dict("records")]
    save_result("inventory.tradeoff", {"points": tradeoff, "equal_service": eq}, simulated=True, n=reps, split="backtest grid",
                note="Đường đánh đổi: thủ công theo số tuần dự trữ vs FEFO+dự báo theo hệ số z")

    # ---------------- kịch bản căng thẳng: mua theo đợt lớn + lô giao tới ngắn hạn (điều kiện để FEFO có tác dụng)
    st_cfg = inv["stress_scenario"]
    sc_st = {**sc, "supplier_remaining_life_share": st_cfg["supplier_remaining_life_share"]}
    st_rows = []
    for rep in range(reps):
        for pol in ["manual", "fefo_fixed", "fefo_forecast"]:
            m = run_policy(pol, dem, sku, st_cfg["manual_cover_weeks"] * weekly_mean, fc, inv, sc_st, rep,
                           review_days, rule, inv["service_z"])
            st_rows.append({"rep": rep, "policy": pol, **m})
    st_runs = pd.DataFrame(st_rows)
    st_sum = summarize(st_runs, cols)
    st_paired = st_runs.pivot_table(index="rep", columns="policy", values="total_cost")
    save_result("inventory.stress", {
        "description": st_cfg["description"], "manual_cover_weeks": st_cfg["manual_cover_weeks"],
        "supplier_remaining_life_share": st_cfg["supplier_remaining_life_share"], "policies": st_sum,
        "total_cost_saving_vnd_year": round(float((st_paired["manual"] - st_paired["fefo_forecast"]).mean())),
        "fefo_only_expired_saving_vnd_year": round(st_sum["manual"]["expired_value"]["mean"]
                                                   - st_sum["fefo_fixed"]["expired_value"]["mean"]),
    }, simulated=True, n=reps, split=f"backtest {dates[1].date()}..{dates[-1].date()}",
        note="Kịch bản giả định để kiểm tra độ nhạy; cần dữ liệu pilot xác nhận tần suất xảy ra")

    print("\nKết quả 52 tuần (TB", reps, "lần lặp):")
    show = pd.DataFrame({p: {c: summ[p][c]["mean"] for c in cols} for p in summ}).T
    print(show[["fill_rate_pct", "stockout_days", "expired_units", "expired_value", "avg_inv_value", "total_cost"]]
          .to_string())
    print(f"Tiết kiệm chi phí/năm (thủ công → FEFO+dự báo): {saving.mean():,.0f} VND")
    print("Cùng mức phục vụ (nội suy đường thủ công):")
    print(pd.DataFrame(eq).to_string(index=False))
    show2 = pd.DataFrame({p: {c: st_sum[p][c]["mean"] for c in cols} for p in st_sum}).T
    print("\nKịch bản căng thẳng –", st_cfg["description"])
    print(show2[["fill_rate_pct", "stockout_days", "expired_units", "expired_value", "avg_inv_value", "total_cost"]]
          .to_string())


if __name__ == "__main__":
    main()
