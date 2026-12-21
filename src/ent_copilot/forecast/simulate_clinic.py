"""Mô phỏng hoạt động 1 phòng khám TMH nhỏ (2 ghế) tại Hà Nội, hiệu chỉnh theo dữ liệu môi trường thật.

DỮ LIỆU MÔ PHỎNG — mọi tham số trong config.yaml > simulation là GIẢ ĐỊNH (ghi trong
docs/simulation_assumptions.md) và sẽ hiệu chỉnh bằng phỏng vấn bác sĩ / pilot (Test Card).

Chạy:   python -m ent_copilot.forecast.simulate_clinic
Đầu vào: data/public/hanoi_env_daily.csv (Open-Meteo, THẬT), data/public/drug_catalog.csv
Đầu ra (data/sim/, cột simulated=True):
    daily_visits.csv     ngày, mở cửa, lượt khám, nội soi, trẻ em, tái khám, biến môi trường
    visits.csv           từng lượt: visit_id, date, patient_pseudo_id, is_child, condition, endoscopy, revisit
    prescriptions.csv    từng dòng thuốc: visit_id, date, drug_id, qty
    sku_master.csv       danh mục tủ thuốc: giá (thật/giả định), hạn dùng, thời gian giao hàng
    daily_demand.csv     nhu cầu thuốc theo ngày x drug_id (đầu vào Phase 4)
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ent_copilot.common.config import load_config, project_path, setup_console
from ent_copilot.common.results import save_result


def _daily_mu(env: pd.DataFrame, sc: dict) -> pd.DataFrame:
    d = env[["date", "pm25_mean", "temperature_2m_mean", "relative_humidity_2m_mean"]].copy()
    d["pm25_lag13"] = d["pm25_mean"].shift(1).rolling(3).mean().bfill()
    t3 = d["temperature_2m_mean"].rolling(3).mean()
    d["temp_shock"] = (t3 - t3.shift(3)).abs().fillna(0)
    d["dow"] = d["date"].dt.dayofweek
    d["month"] = d["date"].dt.month
    # Tết
    d["open"] = True
    d["tet_factor"] = 1.0
    lo, hi = sc["tet_closed_days"]
    for t in pd.to_datetime(sc["lunar_new_year"]):
        closed = (d["date"] >= t + pd.Timedelta(days=lo)) & (d["date"] <= t + pd.Timedelta(days=hi))
        d.loc[closed, "open"] = False
        after = (d["date"] > t + pd.Timedelta(days=hi)) & (d["date"] <= t + pd.Timedelta(days=hi + 7))
        d.loc[after, "tet_factor"] = sc["tet_after_surge"]
    mf = {int(k): v for k, v in sc["month_factor"].items()}
    rel = (
        d["month"].map(mf)
        * np.where(d["dow"] >= 5, sc["weekend_factor"], 1.0)
        * np.exp(np.log1p(sc["pm25_effect_per_10ug"]) * (d["pm25_lag13"] - sc["pm25_reference"]) / 10)
        * np.exp(np.log1p(sc["temp_shock_effect_per_c"]) * d["temp_shock"])
        * d["tet_factor"]
    )
    # hiệu chỉnh hằng số để trung bình ngày mở cửa = mean_visits_open_day
    scale = sc["mean_visits_open_day"] / rel[d["open"]].mean()
    d["mu"] = np.where(d["open"], rel * scale, 0.0)
    return d


def _condition_probs(pm25: float, is_child: bool, sc: dict) -> tuple[list[str], np.ndarray]:
    names, w = [], []
    for name, c in sc["conditions"].items():
        v = c["base"] * (1 + c["pm25_sens"]) ** ((pm25 - sc["pm25_reference"]) / 10)
        if is_child:
            v *= c.get("child_only_weight", 1.0)
            if name == "trao_nguoc_hong_TQ":
                v *= 0.1
        names.append(name)
        w.append(v)
    w = np.array(w)
    return names, w / w.sum()


def build_sku_master(cfg: dict) -> pd.DataFrame:
    sc = cfg["simulation"]
    cat = pd.read_csv(project_path("data", "public", "drug_catalog.csv"))
    used = sorted({k for p in sc["protocols"].values() for grp in p.values() for k in grp})
    sku = cat[cat["drug_id"].isin(used)][["drug_id", "active_ingredient", "brand_example", "group_vi",
                                         "group_en", "pack", "ref_price_vnd", "price_per"]].copy()
    sku["price_assumed"] = sku["ref_price_vnd"].isna()
    sku["unit_price_vnd"] = sku["ref_price_vnd"].fillna(sku["drug_id"].map(sc["assumed_prices_vnd"]))
    sl = sc["shelf_life_months"]
    sku["shelf_life_months"] = sku["drug_id"].map(lambda x: sl.get(x, sl["default"]))
    sku["lead_time_min"], sku["lead_time_max"] = sc["lead_time_days"]
    sku["simulated"] = True
    return sku.drop(columns=["ref_price_vnd"])


def main() -> None:
    setup_console()
    cfg = load_config()
    sc = cfg["simulation"]
    rng = np.random.default_rng(cfg["project"]["seed"])

    env = pd.read_csv(project_path("data", "public", "hanoi_env_daily.csv"), parse_dates=["date"])
    env = env[(env["date"] >= sc["start_date"]) & (env["date"] <= sc["end_date"])].reset_index(drop=True)
    d = _daily_mu(env, sc)

    k = sc["nb_dispersion"]
    p = k / (k + d["mu"].clip(lower=1e-9))
    d["visits"] = np.where(d["open"], rng.negative_binomial(k, p), 0)

    # ---- từng lượt khám
    rows, rx = [], []
    pool_size = int(d["visits"].sum() * 0.55)  # số bệnh nhân khác nhau (giả định 45% lượt là bệnh nhân cũ)
    vid = 0
    protocols = sc["protocols"]
    for _, r in d[d["visits"] > 0].iterrows():
        for _ in range(int(r["visits"])):
            vid += 1
            child = rng.random() < sc["child_share"]
            names, probs = _condition_probs(r["pm25_lag13"], child, sc)
            cond = names[rng.choice(len(names), p=probs)]
            rows.append({
                "visit_id": vid, "date": r["date"].date(), "patient_pseudo_id": f"P{rng.integers(pool_size):06d}",
                "is_child": child, "condition": cond,
                "endoscopy": rng.random() < sc["endoscopy_share"], "revisit": rng.random() < sc["revisit_share"],
            })
            prot = sc["conditions"][cond]["protocol"]
            if prot != "NONE":
                for drug, qty in protocols[prot]["child" if child else "adult"].items():
                    rx.append({"visit_id": vid, "date": r["date"].date(), "drug_id": drug, "qty": qty})
    visits = pd.DataFrame(rows).assign(simulated=True)
    pres = pd.DataFrame(rx).assign(simulated=True)
    sku = build_sku_master(cfg)

    daily = d[["date", "open", "visits", "mu", "pm25_mean", "pm25_lag13", "temperature_2m_mean",
               "relative_humidity_2m_mean", "temp_shock"]].copy()
    agg = visits.groupby("date").agg(endoscopy=("endoscopy", "sum"), children=("is_child", "sum"),
                                     revisits=("revisit", "sum")).reset_index()
    agg["date"] = pd.to_datetime(agg["date"])
    daily = daily.merge(agg, on="date", how="left").fillna({"endoscopy": 0, "children": 0, "revisits": 0})
    daily["simulated"] = True

    dem = pres.assign(date=pd.to_datetime(pres["date"])).pivot_table(
        index="date", columns="drug_id", values="qty", aggfunc="sum", fill_value=0)
    dem = dem.reindex(daily["date"], fill_value=0).rename_axis("date").reset_index()

    out = {"daily_visits": daily, "visits": visits, "prescriptions": pres, "sku_master": sku, "daily_demand": dem}
    for name, df in out.items():
        df.to_csv(project_path("data", "sim", f"{name}.csv"), index=False, encoding="utf-8")

    opened = daily[daily["open"]]
    corr = float(opened["visits"].corr(opened["pm25_lag13"]))
    summary = {
        "days": int(len(daily)), "open_days": int(opened.shape[0]),
        "visits_total": int(daily["visits"].sum()),
        "visits_per_open_day_mean": round(float(opened["visits"].mean()), 2),
        "visits_per_open_day_p95": float(opened["visits"].quantile(0.95)),
        "corr_visits_pm25_lag13": round(corr, 3),
        "prescription_lines": int(len(pres)), "skus": int(len(sku)),
        "skus_price_assumed": int(sku["price_assumed"].sum()),
        "child_share_realized": round(float(visits["is_child"].mean()), 3),
    }
    save_result("simulation.clinic", summary, simulated=True, n=int(len(visits)), split="none",
                note="Mô phỏng 1 phòng khám 2 ghế; môi trường là dữ liệu thật Open-Meteo")
    print(pd.Series(summary).to_string())


if __name__ == "__main__":
    main()
