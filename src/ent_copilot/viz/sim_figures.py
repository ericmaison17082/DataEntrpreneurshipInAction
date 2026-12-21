"""Biểu đồ kiểm tra dữ liệu mô phỏng (Phase 2), bản VI và EN, 300 DPI.

Chạy:  python -m ent_copilot.viz.sim_figures
Đầu ra: outputs/figures/{vi,en}/sim_check.png
"""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from ent_copilot.common.config import project_path, setup_console
from ent_copilot.viz.style import BLUE, DARK, LIGHT, RED, apply_style

T = {
    "vi": {"title": "Kiểm tra dữ liệu MÔ PHỎNG – phòng khám TMH 2 ghế (môi trường: Open-Meteo, thật)",
           "a": "Lượt khám/ngày (TB 7 ngày) và PM2.5", "visits": "Lượt khám", "pm": "PM2.5 TB trễ 1–3 ngày (µg/m³)",
           "b": "Lượt khám TB theo tháng", "month": "Tháng",
           "c": "Cơ cấu bệnh theo mức PM2.5", "low": "PM2.5 thấp", "mid": "Trung bình", "high": "Cao",
           "share": "Tỷ trọng"},
    "en": {"title": "SIMULATED data check – 2-chair ENT clinic (environment: Open-Meteo, real)",
           "a": "Daily visits (7-day mean) and PM2.5", "visits": "Visits", "pm": "PM2.5 mean lag 1–3 d (µg/m³)",
           "b": "Mean visits by month", "month": "Month",
           "c": "Case mix by PM2.5 level", "low": "Low PM2.5", "mid": "Medium", "high": "High",
           "share": "Share"},
}
COND = {"viem_mui_di_ung": ("Viêm mũi dị ứng", "Allergic rhinitis"),
        "viem_mui_xoang_cap": ("Viêm mũi xoang cấp", "Acute rhinosinusitis"),
        "viem_hong_cap": ("Viêm họng cấp", "Acute pharyngitis"),
        "viem_tai_giua_cap": ("Viêm tai giữa cấp", "Acute otitis media"),
        "nut_ray_tai": ("Nút ráy tai", "Cerumen impaction"),
        "viem_tai_ngoai": ("Viêm tai ngoài", "Otitis externa"),
        "trao_nguoc_hong_TQ": ("Trào ngược họng-TQ", "Laryngopharyngeal reflux"),
        "kham_khac_khong_ke": ("Khám khác", "Other")}


def main() -> None:
    setup_console()
    apply_style()
    daily = pd.read_csv(project_path("data", "sim", "daily_visits.csv"), parse_dates=["date"])
    visits = pd.read_csv(project_path("data", "sim", "visits.csv"), parse_dates=["date"])
    op = daily[daily["open"]]
    visits = visits.merge(daily[["date", "pm25_lag13"]], on="date")
    visits["pm_bin"] = pd.qcut(visits["pm25_lag13"], 3, labels=["low", "mid", "high"])
    mix = visits.groupby("pm_bin", observed=True)["condition"].value_counts(normalize=True).unstack(0)
    for lang, t in T.items():
        fig = plt.figure(figsize=(12, 7))
        gs = fig.add_gridspec(2, 2, height_ratios=[1.1, 1])
        ax = fig.add_subplot(gs[0, :])
        ax.plot(op["date"], op["visits"].rolling(7).mean(), color=DARK, lw=1.2, label=t["visits"])
        ax.set_ylabel(t["visits"]); ax.set_title(t["a"], loc="left")
        ax2 = ax.twinx(); ax2.fill_between(daily["date"], daily["pm25_lag13"], color=BLUE, alpha=0.35, lw=0)
        ax2.set_ylabel(t["pm"], color=BLUE); ax2.grid(False)
        ax.set_zorder(ax2.get_zorder() + 1); ax.patch.set_visible(False)
        bx = fig.add_subplot(gs[1, 0])
        m = op.groupby(op["date"].dt.month)["visits"].mean()
        bx.bar(m.index, m.values, color=BLUE, edgecolor=DARK, lw=0.5)
        bx.set_xticks(range(1, 13)); bx.set_xlabel(t["month"]); bx.set_title(t["b"], loc="left")
        cx = fig.add_subplot(gs[1, 1])
        idx = 0 if lang == "vi" else 1
        mm = mix.rename(index={k: v[idx] for k, v in COND.items()})
        mm.columns = [t[c] for c in mm.columns]
        mm.plot.barh(ax=cx, color=[LIGHT, BLUE, RED], width=0.8, edgecolor="none")
        cx.set_xlabel(t["share"]); cx.set_ylabel(""); cx.set_title(t["c"], loc="left"); cx.legend(fontsize=8, frameon=False)
        fig.suptitle(t["title"], fontsize=12, color=DARK, fontweight="bold")
        fig.tight_layout()
        out = project_path("outputs", "figures", lang, "sim_check.png")
        fig.savefig(out); plt.close(fig)
        print("đã lưu", out)


if __name__ == "__main__":
    main()
