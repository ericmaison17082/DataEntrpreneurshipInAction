"""Sinh shared/numbers_vi.tex và shared/numbers_en.tex từ outputs/experiment_results.json (NGUỒN SỐ DUY NHẤT).

Chạy:  python scripts/make_numbers_tex.py
Báo cáo LaTeX chỉ dùng macro \\N<Tên>{} – không gõ tay con số. Hai bản VI/EN dùng cùng tên macro,
chỉ khác dấu phân cách (VI: 1.234,5 – EN: 1,234.5) → scripts/check_consistency.py so sánh giá trị.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R = json.loads((ROOT / "outputs" / "experiment_results.json").read_text(encoding="utf-8"))
_audit = ROOT / "data" / "interim" / "data_audit.json"   # kiểm kê ảnh (build_manifest, Phase 1)
if _audit.exists():
    R["audit"] = json.loads(_audit.read_text(encoding="utf-8"))


def get(path: str):
    node = R
    for k in path.split("."):
        node = node[int(k)] if isinstance(node, list) else node[k]
    return node


# (tên macro, đường dẫn JSON, kiểu, số chữ số thập phân). Kiểu: num | pct | mvnd (triệu) | bvnd (tỷ) | kvnd (nghìn) | vnd
SPEC = [
    # mô phỏng
    ("SimDays", "simulation.clinic.days", "num", 0),
    ("SimOpenDays", "simulation.clinic.open_days", "num", 0),
    ("SimVisits", "simulation.clinic.visits_total", "num", 0),
    ("SimVisitsDay", "simulation.clinic.visits_per_open_day_mean", "num", 1),
    ("SimVisitsPNinetyFive", "simulation.clinic.visits_per_open_day_p95", "num", 0),
    ("SimCorrPM", "simulation.clinic.corr_visits_pm25_lag13", "num", 2),
    ("SimRxLines", "simulation.clinic.prescription_lines", "num", 0),
    ("SimSkus", "simulation.clinic.skus", "num", 0),
    ("SimSkusAssumed", "simulation.clinic.skus_price_assumed", "num", 0),
    ("SimChildShare", "simulation.clinic.child_share_realized", "pct", 0),
    # kiểm kê ảnh
    ("EntImages", "audit.entrep.n_images", "num", 0),
    ("EntPatients", "audit.entrep.n_groups", "num", 0),
    ("OtoImages", "audit.otoscopy5.n_images", "num", 0),
    ("OtoGroups", "audit.otoscopy5.n_groups", "num", 0),
    ("OtoDup", "audit.otoscopy5.exact_duplicate_images", "num", 0),
    # dự báo
    ("FcOrigins", "forecast.visits.test_origins", "num", 0),
    ("FcMaeNaive", "forecast.visits.by_model.seasonal_naive.mae", "num", 1),
    ("FcMaeRidgeCal", "forecast.visits.by_model.ridge_calendar.mae", "num", 1),
    ("FcMaeRidgeObs", "forecast.visits.by_model.ridge_env_obs.mae", "num", 1),
    ("FcMaeRidgeOracle", "forecast.visits.by_model.ridge_env_oracle.mae", "num", 1),
    ("FcMaeLgbmCal", "forecast.visits.by_model.lgbm_calendar.mae", "num", 1),
    ("FcMaeLgbmObs", "forecast.visits.by_model.lgbm_env_obs.mae", "num", 1),
    ("FcMaeLgbmOracle", "forecast.visits.by_model.lgbm_env_oracle.mae", "num", 1),
    ("FcMaeFloor", "forecast.visits.noise_floor_mae", "num", 1),
    ("FcMapeNaive", "forecast.visits.by_model.seasonal_naive.mape_pct", "num", 1),
    ("FcMapeRidgeCal", "forecast.visits.by_model.ridge_calendar.mape_pct", "num", 1),
    ("FcMapeLgbmObs", "forecast.visits.by_model.lgbm_env_obs.mape_pct", "num", 1),
    ("FcMapeLgbmOracle", "forecast.visits.by_model.lgbm_env_oracle.mape_pct", "num", 1),
    ("FcMapeFloor", "forecast.visits.by_model.true_mu.mape_pct", "num", 1),
    ("FcBiasRidgeCal", "forecast.visits.by_model.ridge_calendar.bias_pct", "num", 1),
    ("FcGainVsNaive", "forecast.visits.best_vs_naive_mae_reduction_pct", "num", 1),
    ("FcGapFloor", "forecast.visits.best_gap_to_floor_pct", "num", 1),
    ("FcEnvGainLgbm", "forecast.visits.env_gain_lgbm_mae_pct", "num", 1),
    ("FcOracleGain", "forecast.visits.oracle_gain_lgbm_mae_pct", "num", 1),
    ("FcTestMean", "forecast.visits.test_mean_visits", "num", 1),
    ("PeakThr", "forecast.peak_weeks.threshold_visits_week", "num", 0),
    ("PeakWeeks", "forecast.peak_weeks.n_peak_weeks_actual", "num", 0),
    ("PeakNWeeks", "forecast.peak_weeks.n_weeks", "num", 0),
    ("PeakFOneNaive", "forecast.peak_weeks.by_model.seasonal_naive.f1", "num", 2),
    ("PeakFOneRidge", "forecast.peak_weeks.by_model.ridge_calendar.f1", "num", 2),
    ("PeakFOneLgbmObs", "forecast.peak_weeks.by_model.lgbm_env_obs.f1", "num", 2),
    ("PeakFOneOracle", "forecast.peak_weeks.by_model.lgbm_env_oracle.f1", "num", 2),
    ("PeakFOneMu", "forecast.peak_weeks.by_model.true_mu.f1", "num", 2),
    ("DrugWapeTd", "forecast.drug_demand.top_down_wape_pct", "num", 1),
    ("DrugWapeNaive", "forecast.drug_demand.naive_wape_pct", "num", 1),
    ("NextWeekVisits", "forecast.next7.visits_week_total", "num", 0),
    # tủ thuốc
    ("InvReps", "inventory.backtest.replications", "num", 0),
    ("InvDemandUnits", "inventory.backtest.demand_units_year", "num", 0),
    ("InvManualFill", "inventory.backtest.policies.manual.fill_rate_pct.mean", "num", 2),
    ("InvFcFill", "inventory.backtest.policies.fefo_forecast.fill_rate_pct.mean", "num", 2),
    ("InvManualOut", "inventory.backtest.policies.manual.stockout_days.mean", "num", 1),
    ("InvFcOut", "inventory.backtest.policies.fefo_forecast.stockout_days.mean", "num", 1),
    ("InvManualValue", "inventory.backtest.policies.manual.avg_inv_value.mean", "mvnd", 1),
    ("InvFcValue", "inventory.backtest.policies.fefo_forecast.avg_inv_value.mean", "mvnd", 1),
    ("InvManualCost", "inventory.backtest.policies.manual.total_cost.mean", "mvnd", 1),
    ("InvFcCost", "inventory.backtest.policies.fefo_forecast.total_cost.mean", "mvnd", 1),
    ("InvManualExp", "inventory.backtest.policies.manual.expired_value.mean", "mvnd", 1),
    ("InvFcExp", "inventory.backtest.policies.fefo_forecast.expired_value.mean", "mvnd", 1),
    ("InvValueRed", "inventory.backtest.avg_inv_value_reduction_pct", "num", 1),
    ("InvEqLow", "inventory.tradeoff.equal_service.3.inv_reduction_pct", "num", 1),
    ("InvEqHigh", "inventory.tradeoff.equal_service.1.inv_reduction_pct", "num", 1),
    ("StressCover", "inventory.stress.manual_cover_weeks", "num", 0),
    ("StressManualExp", "inventory.stress.policies.manual.expired_value.mean", "mvnd", 1),
    ("StressManualExpUnits", "inventory.stress.policies.manual.expired_units.mean", "num", 0),
    ("StressManualValue", "inventory.stress.policies.manual.avg_inv_value.mean", "mvnd", 0),
    ("StressFcValue", "inventory.stress.policies.fefo_forecast.avg_inv_value.mean", "mvnd", 0),
    ("StressSaving", "inventory.stress.total_cost_saving_vnd_year", "mvnd", 0),
    ("StressFefoSaving", "inventory.stress.fefo_only_expired_saving_vnd_year", "mvnd", 1),
    # kinh doanh
    ("TamClinics", "business.market.tam_clinics", "num", 0),
    ("TamValue", "business.market.tam_vnd_year", "bvnd", 2),
    ("SamClinics", "business.market.sam_clinics", "num", 0),
    ("SamHanoi", "business.market.sam_hanoi_clinics", "num", 0),
    ("SamValue", "business.market.sam_vnd_year", "bvnd", 2),
    ("SomClinics", "business.market.som_clinics", "num", 0),
    ("SomValue", "business.market.som_vnd_year", "bvnd", 2),
    ("SomShare", "business.market.som_share_of_sam_pct", "num", 1),
    ("Arpa", "business.unit_economics.arpa_vnd_month", "kvnd", 0),
    ("GmMonth", "business.unit_economics.gross_margin_vnd_month", "kvnd", 0),
    ("GmPct", "business.unit_economics.gross_margin_pct", "num", 1),
    ("LifeMonths", "business.unit_economics.lifetime_months", "num", 0),
    ("Ltv", "business.unit_economics.ltv_vnd", "mvnd", 1),
    ("Cac", "business.unit_economics.cac_vnd", "mvnd", 1),
    ("CacNet", "business.unit_economics.cac_net_of_setup_vnd", "mvnd", 1),
    ("LtvCac", "business.unit_economics.ltv_cac", "num", 1),
    ("Payback", "business.unit_economics.payback_months", "num", 1),
    ("PriceBasic", "business.value_to_clinic.price_basic_vnd_month", "kvnd", 0),
    ("PriceAdv", "business.value_to_clinic.price_advanced_vnd_month", "kvnd", 0),
    ("ScopesDay", "business.value_to_clinic.scopes_per_day", "num", 1),
    ("HoursSaved", "business.value_to_clinic.hours_saved_month", "num", 1),
    ("TimeValue", "business.value_to_clinic.time_value_vnd_month", "mvnd", 2),
    ("CapitalFreed", "business.value_to_clinic.inventory_capital_freed_vnd", "mvnd", 1),
    ("HoldingValue", "business.value_to_clinic.holding_value_vnd_month", "kvnd", 0),
    ("ExpiryUpperMonth", "business.value_to_clinic.expiry_avoided_upper_vnd_month", "mvnd", 2),
    ("ValueBase", "business.value_to_clinic.value_base_vnd_month", "mvnd", 2),
    ("RoiBasic", "business.value_to_clinic.roi_basic_x", "num", 1),
    ("RoiAdv", "business.value_to_clinic.roi_advanced_base_x", "num", 1),
    ("PriceShare", "business.value_to_clinic.price_share_of_value_pct", "num", 1),
    ("AbN", "business.ab_test.n_per_arm", "num", 0),
    ("AbNTotal", "business.ab_test.n_total", "num", 0),
    ("AbBase", "business.ab_test.baseline_activation", "pct", 0),
    ("AbTarget", "business.ab_test.target_activation", "pct", 0),
    ("Ask", "business.ask.amount_vnd", "bvnd", 1),
    ("AskRunway", "business.ask.runway_months", "num", 0),
    ("AskDeficit", "business.ask.max_cash_deficit_base_vnd", "bvnd", 2),
    ("BreakevenBase", "business.financials.base.breakeven_month", "num", 0),
    ("BreakevenOpt", "business.financials.optimistic.breakeven_month", "num", 0),
    ("DeficitCons", "business.financials.conservative.max_cash_deficit", "bvnd", 2),
    ("DeficitOpt", "business.financials.optimistic.max_cash_deficit", "bvnd", 2),
]
for sc in ("conservative", "base", "optimistic"):
    tag = {"conservative": "Cons", "base": "Base", "optimistic": "Opt"}[sc]
    for y, w in enumerate(["One", "Two", "Three"]):
        SPEC += [(f"Rev{tag}{w}", f"business.financials.{sc}.years.{y}.revenue", "mvnd", 0),
                 (f"Ebitda{tag}{w}", f"business.financials.{sc}.years.{y}.ebitda", "mvnd", 0),
                 (f"Opex{tag}{w}", f"business.financials.{sc}.years.{y}.opex", "mvnd", 0),
                 (f"Clinics{tag}{w}", f"business.financials.{sc}.years.{y}.clinics_end", "num", 0),
                 (f"Gm{tag}{w}", f"business.financials.{sc}.years.{y}.gross_margin_pct", "num", 1)]
for k, v in R.get("business", {}).get("ask", {}).get("use_of_funds", {}).items():
    SPEC.append(("Use" + "".join(p.capitalize() for p in k.split("_")), f"business.ask.use_of_funds.{k}", "pct", 0))
# CV (Phase 3) – nếu chưa có thì macro hiện "[chờ P3]"
CV = [("CvBlurFOne", "cv.blur.f1_test", "num", 2), ("CvBlurThr", "cv.blur.threshold", "num", 1),
      ("CvRegionAcc", "cv.region.accuracy", "pct", 1), ("CvRegionFOne", "cv.region.macro_f1", "num", 2),
      ("CvOtoAcc", "cv.otoscopy5.accuracy", "pct", 1), ("CvOtoFOne", "cv.otoscopy5.macro_f1", "num", 2),
      ("CvDraftRecallFive", "cv.draft.recall_at_5", "pct", 1)]


def fmt(v: float, kind: str, d: int, lang: str) -> str:
    if kind == "pct":
        v = v * 100
    elif kind == "mvnd":
        v = v / 1e6
    elif kind == "bvnd":
        v = v / 1e9
    elif kind == "kvnd":
        v = v / 1e3
    s = f"{v:,.{d}f}"
    if lang == "vi":
        s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    return s.replace("-", "$-$")


def main() -> None:
    out_dir = ROOT / "shared"
    out_dir.mkdir(exist_ok=True)
    missing = []
    for lang in ("vi", "en"):
        lines = ["% TỰ SINH bởi scripts/make_numbers_tex.py – KHÔNG SỬA TAY", ""]
        for name, path, kind, d in SPEC + CV:
            try:
                val = get(path)
                if val is None:
                    raise KeyError
                text = fmt(float(val), kind, d, lang)
            except (KeyError, IndexError, TypeError):
                text = r"\textbf{[chờ P3]}" if (name, path, kind, d) in CV else r"\textbf{[thiếu]}"
                if (name, path, kind, d) not in CV:
                    missing.append(path)
            lines.append(f"\\newcommand{{\\N{name}}}{{{text}}}")
        (out_dir / f"numbers_{lang}.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Đã sinh {len(SPEC) + len(CV)} macro → shared/numbers_vi.tex, numbers_en.tex")
    if missing:
        print("THIẾU:", missing)
        sys.exit(1)


if __name__ == "__main__":
    main()
