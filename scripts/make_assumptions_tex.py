"""Sinh bảng giả định (Phụ lục B) từ config.yaml → shared/assumptions_vi.tex, shared/assumptions_en.tex.
Chạy: python scripts/make_assumptions_tex.py
"""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
C = yaml.safe_load(open(ROOT / "config.yaml", encoding="utf-8"))
S, B, I = C["simulation"], C["business"], C["inventory"]


def n(x, lang, d=0):
    s = f"{x:,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") if lang == "vi" else s


def rows(lang):
    vi = lang == "vi"
    pct = lambda v: n(v * 100, lang) + r"\%"
    return [
        # (nhóm, tham số VI, tham số EN, giá trị, căn cứ VI, căn cứ EN)
        ("Mô phỏng", "Lượt khám TB/ngày mở cửa", "Mean visits per open day", n(S["mean_visits_open_day"], lang), "Khoảng 25–45, phỏng vấn", "Range 25–45, interviews"),
        ("Mô phỏng", "Độ phân tán nhị thức âm $k$", "Negative binomial dispersion $k$", n(S["nb_dispersion"], lang), "Giả định", "Assumption"),
        ("Mô phỏng", "Hệ số cuối tuần", "Weekend factor", n(S["weekend_factor"], lang, 2), "Phòng khám ngoài giờ", "After-hours clinic"),
        ("Mô phỏng", "Hiệu ứng PM2.5 (mỗi +10 µg/m³, trễ 1–3 ngày)", "PM2.5 effect (per +10 µg/m³, lag 1–3 d)", "+" + pct(S["pm25_effect_per_10ug"]), "Tài liệu 0,84\\%–10\\% [S16]" if vi else "Literature 0.84\\%–10\\% [S16]", ""),
        ("Mô phỏng", "Hiệu ứng giao mùa (mỗi 1°C)", "Season-change effect (per 1°C)", "+" + pct(S["temp_shock_effect_per_c"]), "Giả định", "Assumption"),
        ("Mô phỏng", "Tỷ lệ trẻ em / nội soi / tái khám", "Child / endoscopy / revisit share", " / ".join(pct(S[k]) for k in ["child_share", "endoscopy_share", "revisit_share"]), "Giả định, phỏng vấn", "Assumption, interviews"),
        ("Mô phỏng", "Số phác đồ mẫu / mã thuốc", "Template protocols / SKUs", f"{len(S['protocols'])} / 10", "Cần bác sĩ cố vấn duyệt", "To be approved by ENT advisor"),
        ("Tủ thuốc", "Hạn dùng lô thuốc", "Shelf life", "18–36 " + ("tháng" if vi else "months"), "Giả định", "Assumption"),
        ("Tủ thuốc", "Hạn còn lại khi nhận lô", "Remaining life at delivery", "–".join(pct(v) for v in S["supplier_remaining_life_share"]), "Hóa đơn nhập (Test Card 2)", "Purchase invoices (Test Card 2)"),
        ("Tủ thuốc", "Thời gian giao hàng", "Lead time", "–".join(str(v) for v in S["lead_time_days"]) + (" ngày" if vi else " days"), "Giả định", "Assumption"),
        ("Tủ thuốc", "Định mức thủ công", "Manual par level", n(I["manual_cover_weeks"], lang) + (" tuần" if vi else " weeks"), "Phỏng vấn", "Interviews"),
        ("Tủ thuốc", "Giá nhập / giá bán", "Cost / retail price", pct(I["purchase_cost_share"]), "Giả định", "Assumption"),
        ("Tủ thuốc", "Chi phí giữ tồn", "Holding cost", pct(I["holding_cost_rate_year"]) + ("/năm" if vi else "/year"), "Giả định", "Assumption"),
        ("Kinh doanh", "Tỷ lệ phòng khám 1–3 ghế", "Share of 1–3 chair clinics", pct(B["market"]["small_clinic_share"]), "Khảo sát", "Survey"),
        ("Kinh doanh", "Giá Cơ bản / Nâng cao (nghìn đồng/tháng)" if vi else "", "Basic / Advanced price (k VND/month)", n(B["pricing_vnd_month"]["basic"] / 1000, lang) + " / " + n(B["pricing_vnd_month"]["advanced"] / 1000, lang), "Tham chiếu SaaS SME [S23]" if vi else "SME SaaS benchmark [S23]", ""),
        ("Kinh doanh", "Tỷ lệ chọn gói Nâng cao", "Advanced plan mix", pct(B["advanced_mix"]), "Giả định", "Assumption"),
        ("Kinh doanh", "Phí cài đặt / giá vốn capture card (nghìn đồng)" if vi else "", "Setup fee / capture card cost (k VND)", n(B["setup_fee_vnd"] / 1000, lang) + " / " + n(B["capture_card_cost_vnd"] / 1000, lang), "Giả định", "Assumption"),
        ("Kinh doanh", "Chi phí phục vụ (nghìn đồng/phòng khám/tháng)" if vi else "", "Cost to serve (k VND/clinic/month)", n(B["cogs_vnd_clinic_month"] / 1000, lang), "Giả định", "Assumption"),
        ("Kinh doanh", "Tỷ lệ rời bỏ", "Churn", pct(B["churn_month"]) + ("/tháng" if vi else "/month"), "Đo theo cohort", "Cohort tracking"),
        ("Kinh doanh", "CAC (triệu đồng)" if vi else "", "CAC (million VND)", n(B["cac_vnd"] / 1e6, lang), "Đo trong pilot", "Measured in pilot"),
        ("Kinh doanh", "Phút tiết kiệm/ca nội soi", "Minutes saved per scope", n(B["value_to_clinic"]["minutes_saved_per_scope"], lang, 1), "Test Card 1", "Test Card 1"),
        ("Kinh doanh", "Giá trị 1 giờ bác sĩ (nghìn đồng)" if vi else "", "Value of 1 doctor-hour (k VND)", n(B["value_to_clinic"]["doctor_hour_value_vnd"] / 1000, lang), "Giả định", "Assumption"),
    ]


def main():
    for lang in ("vi", "en"):
        vi = lang == "vi"
        head = (r"\textbf{Nhóm} & \textbf{Tham số} & \textbf{Giá trị} & \textbf{Căn cứ / kiểm chứng}" if vi
                else r"\textbf{Group} & \textbf{Parameter} & \textbf{Value} & \textbf{Basis / validation}")
        grp = {"Mô phỏng": "Simulation", "Tủ thuốc": "Drug cabinet", "Kinh doanh": "Business"}
        out = ["% TỰ SINH bởi scripts/make_assumptions_tex.py từ config.yaml", r"\begin{longtable}{@{}>{\raggedright\arraybackslash}p{2.1cm}>{\raggedright\arraybackslash}p{5.6cm}>{\raggedright\arraybackslash}p{2.6cm}>{\raggedright\arraybackslash}p{3.3cm}@{}}",
               r"\toprule", head + r"\\\midrule\endhead"]
        for g, pvi, pen, val, bvi, ben in rows(lang):
            out.append(f"{g if vi else grp[g]} & {pvi if vi else pen} & {val} & {bvi if vi else (ben or bvi)}\\\\")
        out += [r"\bottomrule", r"\end{longtable}"]
        txt = "\n".join(out).replace("[S16]", r"\cite{S16}").replace("[S23]", r"\cite{S23}")
        (ROOT / "shared" / f"assumptions_{lang}.tex").write_text(txt + "\n", encoding="utf-8")
    print("Đã sinh shared/assumptions_{vi,en}.tex")


if __name__ == "__main__":
    main()
