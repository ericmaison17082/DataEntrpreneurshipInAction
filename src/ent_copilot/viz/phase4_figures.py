"""Biểu đồ Phase 4 (dự báo & tủ thuốc), bản VI và EN, 300 DPI. Mọi số đọc từ experiment_results.json / data/interim.

Chạy:   python -m ent_copilot.viz.phase4_figures
Đầu ra: outputs/figures/{vi,en}/forecast_backtest.png, inventory_tradeoff.png, inventory_comparison.png
"""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from ent_copilot.common.config import project_path, setup_console
from ent_copilot.common.results import load_results
from ent_copilot.viz.style import BLUE, DARK, LIGHT, RED, apply_style

BLUE_D = "#4F7CA3"   # xanh thương hiệu đậm hơn cho đường/điểm của ScopericFlo
GREY = "#9A948C"

T = {
    "vi": {
        "f_title": "Dự báo lượt khám 7 ngày tới – walk-forward 52 tuần (dữ liệu vận hành MÔ PHỎNG)",
        "f_a": "Tổng lượt khám theo tuần: thực tế và dự báo trước 1–7 ngày", "week": "Lượt khám/tuần",
        "actual": "Thực tế", "naive": "Seasonal Naive (tuần trước)", "best": "Ridge – lịch (tốt nhất, triển khai được)",
        "mu": "Kỳ vọng thật μ (giới hạn lý thuyết)", "oracle": "LightGBM + PM2.5 dự báo hoàn hảo (cận trên)",
        "envobs": "LightGBM + PM2.5 đã quan sát",
        "f_b": "Sai số theo tầm dự báo", "h": "Số ngày dự báo trước (h)", "mae": "MAE (lượt/ngày)",
        "floor": "sàn nhiễu ngẫu nhiên",
        "wkend": "h=6–7 = T7, CN\n(đông hơn ×1,3)",
        "t_title": "Đánh đổi tồn kho – mức phục vụ, 52 tuần × 30 lần lặp (MÔ PHỎNG)",
        "t_x": "Giá trị tồn kho bình quân (triệu VND, giá nhập)", "t_y": "Tỷ lệ đáp ứng đơn thuốc (%)",
        "manual": "Thủ công (định mức cố định, xuất ngẫu nhiên)", "ff": "FEFO + dự báo (ScopericFlo)",
        "wk": "{:g} tuần", "z": "z={:g}",
        "c_title": "So sánh 3 cách quản lý tủ thuốc – TB 30 lần lặp (MÔ PHỎNG)",
        "base": "Cơ sở", "stress": "Mua đợt lớn +\nlô ngắn hạn",
        "p_manual": "Thủ công", "p_fefo_fixed": "FEFO, định mức cố định", "p_fefo_forecast": "FEFO + dự báo",
        "inv": "Tồn kho bình quân (triệu VND)", "exp": "Thuốc hủy do hết hạn (triệu VND/năm)",
        "out": "Số ngày thiếu ≥1 mã thuốc",
    },
    "en": {
        "f_title": "7-day visit forecast – 52-week walk-forward (SIMULATED operations data)",
        "f_a": "Weekly visits: actual vs forecast made 1–7 days ahead", "week": "Visits/week",
        "actual": "Actual", "naive": "Seasonal Naive (last week)", "best": "Ridge – calendar (best deployable)",
        "mu": "True expectation μ (theoretical limit)", "oracle": "LightGBM + perfect PM2.5 forecast (upper bound)",
        "envobs": "LightGBM + observed PM2.5",
        "f_b": "Error by forecast horizon", "h": "Days ahead (h)", "mae": "MAE (visits/day)",
        "floor": "random-noise floor",
        "wkend": "h=6–7 = Sat, Sun\n(×1.3 busier)",
        "t_title": "Inventory vs service trade-off, 52 weeks × 30 runs (SIMULATED)",
        "t_x": "Average inventory value (million VND, at cost)", "t_y": "Prescription fill rate (%)",
        "manual": "Manual (fixed par level, random lot picking)", "ff": "FEFO + forecast (ScopericFlo)",
        "wk": "{:g} wk", "z": "z={:g}",
        "c_title": "Three ways to run the drug cabinet – mean of 30 runs (SIMULATED)",
        "base": "Base", "stress": "Bulk buying +\nshort-dated lots",
        "p_manual": "Manual", "p_fefo_fixed": "FEFO, fixed par level", "p_fefo_forecast": "FEFO + forecast",
        "inv": "Average inventory (million VND)", "exp": "Expired stock written off (million VND/yr)",
        "out": "Days with ≥1 SKU out of stock",
    },
}


def fig_forecast(R: dict, t: dict, lang: str) -> None:
    test = pd.read_csv(project_path("data", "interim", "forecast_visits_test.csv"), parse_dates=["origin", "date"])
    best = R["forecast"]["visits"]["best_realistic_model"]
    wk = test.groupby("origin")[["y", "seasonal_naive", best, "true_mu"]].sum()
    wk = wk[wk["y"] > 0]
    wk.index = wk.index + pd.Timedelta(days=1)  # tuần bắt đầu Thứ Hai
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(13, 4.8), gridspec_kw={"width_ratios": [2.1, 1]})
    ax.plot(wk.index, wk["true_mu"], color=GREY, lw=1.2, ls=":", label=t["mu"])
    ax.plot(wk.index, wk["seasonal_naive"], color=RED, lw=1.2, ls="--", label=t["naive"])
    ax.plot(wk.index, wk[best], color=BLUE_D, lw=2, label=t["best"])
    ax.plot(wk.index, wk["y"], color=DARK, lw=1.6, marker="o", ms=3, label=t["actual"])
    ax.set_ylabel(t["week"]); ax.set_title(t["f_a"], loc="left")
    ax.legend(frameon=False, fontsize=8, ncol=2, loc="upper right")
    ax.set_ylim(bottom=100, top=wk.to_numpy().max() * 1.25)

    byh = R["forecast"]["visits"]["mae_by_horizon"]
    h = np.arange(1, len(byh["seasonal_naive"]) + 1)
    series = [("seasonal_naive", t["naive"], RED, "--", "s"), (best, t["best"], BLUE_D, "-", "o"),
              ("lgbm_env_obs", t["envobs"], BLUE, "-", "^"), ("lgbm_env_oracle", t["oracle"], DARK, "-.", "D")]
    for key, lab, c, ls, mk in series:
        bx.plot(h, byh[key], color=c, ls=ls, marker=mk, ms=5, lw=1.6, label=lab)
    floor = R["forecast"]["visits"]["noise_floor_mae"]
    bx.axhline(floor, color=GREY, ls=":", lw=1.2)
    bx.text(h[0] - 0.3, floor + 0.15, f"{t['floor']} ≈ {floor:.1f}", ha="left", va="bottom", fontsize=8, color=DARK)
    bx.axvspan(5.5, 7.5, color=LIGHT, alpha=0.35, lw=0)
    bx.text(6.5, floor - 1.3, t["wkend"], ha="center", va="bottom", fontsize=7.5, color=DARK)
    bx.set_xticks(h); bx.set_xlabel(t["h"]); bx.set_ylabel(t["mae"]); bx.set_title(t["f_b"], loc="left")
    bx.set_ylim(floor - 1.5, max(byh["seasonal_naive"]) + 4)
    bx.legend(frameon=False, fontsize=7.5, loc="upper left")
    bx.set_xlim(0.5, 7.5)
    fig.suptitle(t["f_title"], fontsize=12, color=DARK, fontweight="bold")
    fig.tight_layout()
    fig.savefig(project_path("outputs", "figures", lang, "forecast_backtest.png")); plt.close(fig)


def fig_tradeoff(R: dict, t: dict, lang: str) -> None:
    pts = pd.DataFrame(R["inventory"]["tradeoff"]["points"])
    man = pts[pts["policy"] == "manual"].sort_values("cover_weeks")
    man = man[man["fill_rate_pct"] >= 98]  # điểm 1 tuần (88%) nằm ngoài vùng hợp lý, ghi chú riêng
    ff = pts[pts["policy"] == "fefo_forecast"].sort_values("z")
    fig, ax = plt.subplots(figsize=(8.5, 5))
    ax.plot(man["avg_inv_value"] / 1e6, man["fill_rate_pct"], color=RED, marker="s", ms=8, lw=2, label=t["manual"])
    ax.plot(ff["avg_inv_value"] / 1e6, ff["fill_rate_pct"], color=BLUE_D, marker="o", ms=8, lw=2, label=t["ff"])
    for _, r in man.iterrows():
        ax.annotate(t["wk"].format(r["cover_weeks"]), (r["avg_inv_value"] / 1e6, r["fill_rate_pct"]),
                    xytext=(6, -12), textcoords="offset points", fontsize=8, color=DARK)
    for _, r in ff.iterrows():
        ax.annotate(t["z"].format(r["z"]), (r["avg_inv_value"] / 1e6, r["fill_rate_pct"]),
                    xytext=(-8, 8), textcoords="offset points", fontsize=8, color=DARK, ha="right")
    ax.set_xlabel(t["t_x"]); ax.set_ylabel(t["t_y"]); ax.set_title(t["t_title"], loc="left", fontsize=11)
    ax.legend(frameon=False, fontsize=9, loc="lower right")
    fig.tight_layout()
    fig.savefig(project_path("outputs", "figures", lang, "inventory_tradeoff.png")); plt.close(fig)


def fig_comparison(R: dict, t: dict, lang: str) -> None:
    pols = ["manual", "fefo_fixed", "fefo_forecast"]
    colors = {"manual": RED, "fefo_fixed": LIGHT, "fefo_forecast": BLUE_D}
    scen = {"base": R["inventory"]["backtest"]["policies"], "stress": R["inventory"]["stress"]["policies"]}
    metrics = [("avg_inv_value", t["inv"], 1e6), ("expired_value", t["exp"], 1e6), ("stockout_days", t["out"], 1)]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.6))
    x = np.arange(2); w = 0.26
    for ax, (key, lab, div) in zip(axes, metrics):
        for i, p in enumerate(pols):
            vals = [scen[s][p][key]["mean"] / div for s in ("base", "stress")]
            bars = ax.bar(x + (i - 1) * w, vals, w - 0.02, color=colors[p], edgecolor=DARK, lw=0.4,
                          label=t[f"p_{p}"])
            for b_, v in zip(bars, vals):
                ax.text(b_.get_x() + b_.get_width() / 2, b_.get_height(), f"{v:,.1f}" if v < 100 else f"{v:,.0f}",
                        ha="center", va="bottom", fontsize=7.5, color=DARK)
        ax.set_xticks(x); ax.set_xticklabels([t["base"], t["stress"]], fontsize=9)
        ax.set_title(lab, loc="left", fontsize=10); ax.grid(axis="x", visible=False)
    axes[0].legend(frameon=False, fontsize=8, loc="upper left")
    fig.suptitle(t["c_title"], fontsize=12, color=DARK, fontweight="bold")
    fig.tight_layout()
    fig.savefig(project_path("outputs", "figures", lang, "inventory_comparison.png")); plt.close(fig)


def main() -> None:
    setup_console()
    apply_style()
    R = load_results()
    for lang, t in T.items():
        fig_forecast(R, t, lang)
        fig_tradeoff(R, t, lang)
        fig_comparison(R, t, lang)
        print("đã lưu 3 biểu đồ", lang)


if __name__ == "__main__":
    main()
