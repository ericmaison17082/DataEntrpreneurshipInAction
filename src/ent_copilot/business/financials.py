"""Phase 6 – Mô hình kinh doanh: TAM/SAM/SOM, giá trị cho phòng khám, unit economics, tài chính 3 năm × 3 kịch bản,
cỡ mẫu A/B test và khoản gọi vốn (The Ask).

Chạy:    python -m ent_copilot.business.financials        (sau Phase 4)
Đầu vào: config.yaml > business (GIẢ ĐỊNH, có ghi chú nguồn), experiment_results.json (simulation, inventory)
Đầu ra:  experiment_results.json > business.*, outputs/figures/{vi,en}/financials.png
"""
from __future__ import annotations

import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import norm

from ent_copilot.common.config import load_config, project_path, setup_console
from ent_copilot.common.results import load_results, save_result
from ent_copilot.viz.style import BLUE, DARK, LIGHT, RED, apply_style

BLUE_D = "#4F7CA3"


def monthly_path(end_counts: list[int], churn: float) -> np.ndarray:
    """Số phòng khám trả phí theo tháng (36 tháng): tăng tuyến tính trong năm tới mục tiêu cuối năm."""
    path, start = [], 0.0
    for target in end_counts:
        for m in range(1, 13):
            path.append(start + (target - start) * m / 12)
        start = target
    return np.array(path)


def scenario(b: dict, counts: list[int]) -> dict:
    arpa = b["advanced_mix"] * b["pricing_vnd_month"]["advanced"] + (1 - b["advanced_mix"]) * b["pricing_vnd_month"]["basic"]
    active = monthly_path(counts, b["churn_month"])
    churned = active * b["churn_month"]
    prev = np.r_[0, active[:-1]]
    new = np.clip(active - prev + churned, 0, None)          # khách mới cần có = tăng ròng + bù rời bỏ
    out = {"years": []}
    cum = 0.0
    worst = 0.0
    for y in range(3):
        sl = slice(12 * y, 12 * y + 12)
        sub_rev = float(active[sl].sum() * arpa)
        setup_rev = float(new[sl].sum() * b["setup_fee_vnd"])
        rev = sub_rev + setup_rev
        cogs = float(active[sl].sum() * b["cogs_vnd_clinic_month"] + new[sl].sum() * b["capture_card_cost_vnd"])
        cac = float(new[sl].sum() * b["cac_vnd"])
        opex = sum(v[y] for v in b["opex_vnd_year"].values()) + cac
        ebitda = rev - cogs - opex
        for m in range(12 * y, 12 * y + 12):
            mrev = active[m] * arpa + new[m] * b["setup_fee_vnd"]
            mcost = (active[m] * b["cogs_vnd_clinic_month"] + new[m] * (b["capture_card_cost_vnd"] + b["cac_vnd"])
                     + sum(v[y] for v in b["opex_vnd_year"].values()) / 12)
            cum += mrev - mcost
            worst = min(worst, cum)
        out["years"].append({"year": y + 1, "clinics_end": counts[y], "revenue": round(rev), "subscription": round(sub_rev),
                             "cogs": round(cogs), "gross_margin_pct": round((rev - cogs) / rev * 100, 1) if rev else None,
                             "opex": round(opex), "ebitda": round(ebitda), "new_clinics": round(float(new[sl].sum()), 1)})
    out["cum_cash_y3"] = round(cum)
    out["max_cash_deficit"] = round(-worst)
    be = next((i + 1 for i in range(36) if (active[i] * arpa - active[i] * b["cogs_vnd_clinic_month"]) >=
               sum(v[i // 12] for v in b["opex_vnd_year"].values()) / 12), None)
    out["breakeven_month"] = be
    if be is None:  # số phòng khám cần để hòa vốn với chi phí cố định năm 3
        fixed = sum(v[2] for v in b["opex_vnd_year"].values()) / 12
        out["clinics_needed_breakeven_y3"] = math.ceil(fixed / (arpa - b["cogs_vnd_clinic_month"]))
    return out


def ab_sample_size(p1: float, p2: float, alpha: float, power: float) -> int:
    za, zb = norm.ppf(1 - alpha / 2), norm.ppf(power)
    pbar = (p1 + p2) / 2
    n = ((za * math.sqrt(2 * pbar * (1 - pbar)) + zb * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2) / (p2 - p1) ** 2
    return math.ceil(n)


def main() -> None:
    setup_console()
    cfg = load_config()
    b = cfg["business"]
    R = load_results()
    m = b["market"]
    pr = b["pricing_vnd_month"]
    arpa = b["advanced_mix"] * pr["advanced"] + (1 - b["advanced_mix"]) * pr["basic"]

    # ---------- TAM / SAM / SOM (bottom-up, theo năm)
    tam_n = m["ent_facilities_hanoi"] + m["ent_facilities_hcmc"]
    sam_hn = round(m["ent_facilities_hanoi"] * m["small_clinic_share"])
    sam_n = round(tam_n * m["small_clinic_share"])
    som_n = b["scenarios"]["base"][2]
    market = {"tam_clinics": tam_n, "tam_vnd_year": round(tam_n * pr["advanced"] * 12),
              "sam_clinics": sam_n, "sam_hanoi_clinics": sam_hn, "sam_vnd_year": round(sam_n * arpa * 12),
              "som_clinics": som_n, "som_vnd_year": round(som_n * arpa * 12),
              "som_share_of_sam_pct": round(som_n / sam_n * 100, 1),
              "arpa_vnd_month": round(arpa)}

    # ---------- unit economics
    gm_month = arpa - b["cogs_vnd_clinic_month"]
    life_months = 1 / b["churn_month"]
    ltv = gm_month * life_months
    cac_net = b["cac_vnd"] + b["capture_card_cost_vnd"] - b["setup_fee_vnd"]
    unit = {"arpa_vnd_month": round(arpa), "gross_margin_vnd_month": round(gm_month),
            "gross_margin_pct": round(gm_month / arpa * 100, 1), "lifetime_months": round(life_months),
            "ltv_vnd": round(ltv), "cac_vnd": b["cac_vnd"], "cac_net_of_setup_vnd": cac_net,
            "ltv_cac": round(ltv / b["cac_vnd"], 1), "payback_months": round(b["cac_vnd"] / gm_month, 1)}

    # ---------- giá trị cho phòng khám (dùng số mô phỏng + backtest)
    sim = R["simulation"]["clinic"]
    vc = b["value_to_clinic"]
    scopes_day = sim["visits_per_open_day_mean"] * cfg["simulation"]["endoscopy_share"]
    hours_month = scopes_day * vc["minutes_saved_per_scope"] * vc["open_days_month"] / 60
    time_value = hours_month * vc["doctor_hour_value_vnd"]
    inv = R["inventory"]
    pol = inv["backtest"]["policies"]
    freed = pol["manual"]["avg_inv_value"]["mean"] - pol["fefo_forecast"]["avg_inv_value"]["mean"]
    holding_value_month = freed * cfg["inventory"]["holding_cost_rate_year"] / 12
    expiry_upper_month = inv["stress"]["fefo_only_expired_saving_vnd_year"] / 12
    value = {"scopes_per_day": round(scopes_day, 1), "hours_saved_month": round(hours_month, 1),
             "time_value_vnd_month": round(time_value), "inventory_capital_freed_vnd": round(freed),
             "holding_value_vnd_month": round(holding_value_month),
             "expiry_avoided_upper_vnd_month": round(expiry_upper_month),
             "value_base_vnd_month": round(time_value + holding_value_month),
             "price_advanced_vnd_month": pr["advanced"], "price_basic_vnd_month": pr["basic"],
             "roi_basic_x": round(time_value / pr["basic"], 1),
             "roi_advanced_base_x": round((time_value + holding_value_month) / pr["advanced"], 1),
             "price_share_of_value_pct": round(pr["advanced"] / (time_value + holding_value_month) * 100, 1)}

    # ---------- tài chính 3 kịch bản
    fin = {k: scenario(b, v) for k, v in b["scenarios"].items()}

    # ---------- A/B test & The Ask
    ab = b["ab_test"]
    n = ab_sample_size(ab["baseline_activation"], ab["target_activation"], ab["alpha"], ab["power"])
    base = fin["base"]
    ask_raw = base["max_cash_deficit"] * b["ask"]["buffer"]
    ask = int(math.ceil(ask_raw / 1e8) * 1e8)
    use = {"product_ai": 0.40, "pilot_sales": 0.25, "compliance_regulatory": 0.15, "ops_support": 0.10, "buffer": 0.10}

    save_result("business.market", market, simulated=False, n=tam_n, split="none",
                note="TAM: cơ sở TMH HN (S01) + TP.HCM (S22) × giá gói Nâng cao; SAM: phòng khám nhỏ 1–3 ghế (70% giả định) × ARPA; SOM: kịch bản cơ sở năm 3")
    save_result("business.unit_economics", unit, simulated=False, note="Giả định giá/chi phí ở config.yaml > business")
    save_result("business.value_to_clinic", value, simulated=True,
                note="Thời gian tiết kiệm/ca là giả định; tồn kho từ backtest MÔ PHỎNG")
    save_result("business.financials", fin, simulated=False, note="Kế hoạch tài chính 3 năm × 3 kịch bản (giả định)")
    save_result("business.ab_test", {**ab, "n_per_arm": n, "n_total": 2 * n,
                                     "metric": "Tỷ lệ bệnh nhân tái khám đúng hẹn (tin nhắc Zalo OA kèm ảnh trước–sau vs tin chữ)", "unit": "bệnh nhân"},
                simulated=False, note="Cỡ mẫu kiểm định 2 tỷ lệ, 2 phía")
    save_result("business.ask", {"amount_vnd": ask, "runway_months": b["ask"]["runway_months"],
                                 "max_cash_deficit_base_vnd": base["max_cash_deficit"], "use_of_funds": use},
                simulated=False, note="Pre-seed = thâm hụt tiền mặt lớn nhất kịch bản cơ sở × 1,2")

    # ---------- biểu đồ
    apply_style()
    T = {"vi": ("Kế hoạch tài chính 3 năm – 3 kịch bản (giả định)", "Doanh thu (triệu VND)", "EBITDA (triệu VND)",
                {"conservative": "Thận trọng", "base": "Cơ sở", "optimistic": "Lạc quan"}, "Năm"),
         "en": ("3-year financial plan – 3 scenarios (assumptions)", "Revenue (million VND)", "EBITDA (million VND)",
                {"conservative": "Conservative", "base": "Base", "optimistic": "Optimistic"}, "Year")}
    colors = {"conservative": LIGHT, "base": BLUE_D, "optimistic": DARK}
    for lang, (title, ylab1, ylab2, names, yr) in T.items():
        fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
        x = np.arange(1, 4)
        w = 0.26
        for i, k in enumerate(["conservative", "base", "optimistic"]):
            rev = [y["revenue"] / 1e6 for y in fin[k]["years"]]
            eb = [y["ebitda"] / 1e6 for y in fin[k]["years"]]
            for ax, vals in zip(axes, [rev, eb]):
                bars = ax.bar(x + (i - 1) * w, vals, w - 0.02, color=colors[k], edgecolor=DARK, lw=0.4, label=names[k])
                for bb, v in zip(bars, vals):
                    ax.text(bb.get_x() + bb.get_width() / 2, v + (25 if v >= 0 else -25), f"{v:,.0f}".replace(",", "."),
                            ha="center", va="bottom" if v >= 0 else "top", fontsize=7, color=DARK)
        for ax, lab in zip(axes, [ylab1, ylab2]):
            ax.set_xticks(x); ax.set_xticklabels([f"{yr} {i}" for i in x]); ax.set_title(lab, loc="left", fontsize=10)
            ax.axhline(0, color=DARK, lw=0.8); ax.grid(axis="x", visible=False)
        axes[1].margins(y=0.15)
        axes[0].legend(frameon=False, fontsize=8, loc="upper left")
        fig.suptitle(title, fontsize=12, color=DARK, fontweight="bold")
        fig.tight_layout()
        fig.savefig(project_path("outputs", "figures", lang, "financials.png")); plt.close(fig)

    print("TAM/SAM/SOM:", market)
    print("Unit economics:", unit)
    print("Giá trị cho phòng khám:", value)
    for k, v in fin.items():
        print(k, [(y["revenue"] // 1_000_000, y["ebitda"] // 1_000_000) for y in v["years"]], "hòa vốn tháng", v["breakeven_month"],
              "thâm hụt max", v["max_cash_deficit"] // 1_000_000)
    print("A/B n mỗi nhóm:", n, "| Ask:", ask)


if __name__ == "__main__":
    main()
