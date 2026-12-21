# Kế hoạch thực hiện – Đồ án IT5305E: Trợ lý AI nội soi & Tủ thuốc thông minh cho phòng khám TMH nhỏ

> Tên làm việc: **ENT Copilot** (có thể đổi). Dự án cũ SmartPitch được giữ nguyên, không xóa.
> Mỗi Phase kết thúc bằng một **⏸ Điểm duyệt**: bạn xác nhận xong mới chạy Phase sau.

## 0. Hiện trạng workspace (kiểm tra ngày 21/12/2026)

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| Template LaTeX `latex_mau/` | ✅ Có | report class 13pt, `vietnam` + `times`, subfiles, biblatex (backend bibtex), lề 3.5/2.5 cm. Biên dịch: pdflatex → bibtex → pdflatex ×2 |
| Template slide `.pptx` | ❌ Không có trong `D:\KHDL_2026B\IT5305E` | Chỉ có template bóng đá gửi qua chat trước đây (không hợp chủ đề y tế) |
| Ảnh mẫu màu/font | ❌ Không có trong workspace | |
| Bộ ảnh nội soi tai công khai | ❌ Chưa có | Cần tải tay (xem mục 2) |
| Mạng từ môi trường của Claude | ⚠️ Chỉ vào được kho thư viện (PyPI) | Open-Meteo, figshare, Kaggle, Zenodo đang bị chặn |
| Máy tính | Không có GPU | CV dùng transfer learning mô hình nhỏ, chạy được trên CPU |

## 1. Cấu trúc thư mục sẽ tạo

```
ENT_Copilot/
├─ README.md, requirements.txt, config.yaml, run_all.bat
├─ data/
│  ├─ raw/otoscopy/          # ảnh nội soi tai (tải tay)
│  ├─ raw/weather/  raw/aqi/ # Open-Meteo 2023–2026, Hà Nội
│  ├─ public/                # drug_catalog.csv (25–30 thuốc TMH + giá), clinic_market.csv, sources.csv
│  └─ sim/                   # visits.csv, prescriptions.csv, inventory_lots.csv (MÔ PHỎNG, có hiệu chỉnh)
├─ src/
│  ├─ collect/   fetch_openmeteo.py, build_drug_catalog.py, build_market_table.py
│  ├─ cv/        blur_filter.py, train_classifier.py, gradcam.py, draft_report.py
│  ├─ forecast/  simulate_clinic.py, train_forecast.py, backtest_inventory.py
│  ├─ common/    results.py  →  outputs/experiment_results.json (NGUỒN SỐ LIỆU DUY NHẤT)
│  └─ viz/       make_figures.py  →  outputs/figures/vi/*.png, outputs/figures/en/*.png (300 DPI)
├─ app/streamlit_app.py      # Web demo 4 tab
├─ report_vi/  (từ latex_mau)  ─┐ cùng dùng shared/numbers.tex sinh tự động từ JSON
├─ report_en/  (từ latex_mau)  ─┘ → số liệu 2 bản luôn khớp
├─ shared/numbers.tex, scripts/check_consistency.py
└─ slides/build_deck.py → ENT_Copilot_PitchDeck.pptx, speaker_notes.md, QA_10_cau.md
```

## 2. Các Phase

### Phase 1 – Nghiên cứu thị trường & dữ liệu công khai
- Tìm số liệu có nguồn: số phòng khám TMH tư nhân tại Hà Nội, giá khám/nội soi, quy mô 1–3 ghế, giá máy nội soi phổ thông, đối thủ (TDClinic, Nanosoft, Medisoft, phần mềm kèm máy nội soi, Excel).
- Danh mục 25–30 thuốc TMH phổ biến (hoạt chất, dạng bào chế, giá tham khảo từ nhà thuốc trực tuyến công khai, có link nguồn).
- Thời tiết + PM2.5 Hà Nội từ Open-Meteo (archive + air-quality API), 2023–2026.
- Chuẩn hóa địa giới theo Nghị quyết 1656/NQ-UBTVQH15 (126 đơn vị cấp xã); nguồn cũ ghi "khu vực" kèm chú thích.
- Pháp lý: Luật 91/2025/QH15, Nghị định 356/2025/NĐ-CP; **kiểm tra thêm** quy định phần mềm hỗ trợ chẩn đoán có thể bị xếp là trang thiết bị y tế, quy định hồ sơ bệnh án điện tử.
- File: `data/public/*.csv`, `data/public/sources.csv`, `docs/market_research.md`.
- **⏸ Điểm duyệt 1:** bảng số liệu thị trường + danh mục thuốc + nguồn.

### Phase 2 – Thiết kế dữ liệu mô phỏng (có hiệu chỉnh)
- Mô phỏng lượt khám/ngày của 1 phòng khám 1–3 ghế (2023–2026) theo mùa, ngày trong tuần, PM2.5 trễ 0–7 ngày, nhiệt độ/độ ẩm, Tết; hiệu chỉnh mức trung bình theo số liệu Phase 1.
- Mô phỏng đơn thuốc theo phác đồ mẫu, lô thuốc có hạn dùng, nhập kho.
- Mọi tham số ghi trong `config.yaml` + bảng giả định trong báo cáo, gắn nhãn **MÔ PHỎNG**.
- **⏸ Điểm duyệt 2:** bảng giả định + biểu đồ kiểm tra dữ liệu mô phỏng.

### Phase 3 – Thực nghiệm (a): Computer Vision nội soi
- Lọc ảnh mờ: phương sai Laplacian + đặc trưng tần số; tạo tập mờ nhân tạo (motion/Gaussian blur) để đánh giá Precision/Recall, chọn ngưỡng.
- Phân loại ảnh nội soi tai: transfer learning (MobileNetV3/EfficientNet-B0), chia train/val/test cố định, báo Accuracy, Macro-F1, ma trận nhầm lẫn, so với baseline.
- Grad-CAM: bản đồ nhiệt tham khảo trên ảnh test.
- Bản nháp phiếu: **sinh theo mẫu thuật ngữ TMH** từ nhãn + độ tin cậy, có trường "Bác sĩ xác nhận/sửa"; không tự chẩn đoán.
- **⏸ Điểm duyệt 3:** bảng chỉ số + hình Grad-CAM + mẫu phiếu nháp.

### Phase 4 – Thực nghiệm (b): Dự báo & tủ thuốc
- Dự báo lượt khám và nhu cầu thuốc trước 5–7 ngày: Seasonal Naive → Ridge/SARIMAX → LightGBM với PM2.5/thời tiết; walk-forward backtest; MAE, MAPE, so sánh có/không biến môi trường.
- Backtest tủ thuốc 12 tháng: **Thủ công** (định mức cố định, xuất không theo hạn) vs **FEFO + dự báo**: số đơn vị hủy do hết hạn, số ngày thiếu thuốc, giá trị tồn kho bình quân, chi phí.
- **⏸ Điểm duyệt 4:** bảng kết quả backtest + biểu đồ.

### Phase 5 – Nguồn số liệu duy nhất, biểu đồ & Web demo
- `experiment_results.json` ← mọi chỉ số; `make_figures.py` xuất bản VI + EN, 300 DPI.
- Streamlit 4 tab: (1) Nội soi & phiếu 1 chạm (lọc mờ, Grad-CAM, nháp mô tả, so sánh tái khám); (2) Kê đơn & tủ thuốc FEFO (cảnh báo trùng hoạt chất, cận date 60–90 ngày); (3) Dự báo cao điểm theo PM2.5; (4) Dashboard phòng khám. OCR hóa đơn: bản demo đơn giản hoặc mô phỏng (ghi rõ).
- **⏸ Điểm duyệt 5:** ảnh chụp màn hình app + bộ biểu đồ.

### Phase 6 – Báo cáo tiếng Việt (~30 trang thân)
Đề cương (mỗi mục gắn lý thuyết môn học):
1. Tổng quan: bối cảnh, 5W1H, tầm nhìn, phương pháp (Lean Startup, Design Thinking, Data-informed).
2. Khách hàng & thị trường: 2 Persona (Bác sĩ chủ phòng khám nhỏ; Phụ huynh bệnh nhi), Customer Journey 6 giai đoạn, TAM/SAM/SOM bottom-up, bảng đối thủ, SWOT.
3. Giải pháp: 3 phân hệ, kiến trúc hardware-agnostic (Watch Folder / UVC capture card / tải tay), Human-in-the-loop, kiến trúc tách PII khỏi ảnh.
4. Thực nghiệm & MVP: CV, dự báo, backtest tủ thuốc; What / So what / Now what; hạn chế.
5. Mô hình kinh doanh: Lean Canvas 9 ô, gói giá, Unit Economics (LTV, CAC, payback).
6. Tăng trưởng & đo lường: PLG (Activation, Friction, Metric Tree, A/B test có tính cỡ mẫu, Guardrail), OMTM, Actionable vs Vanity, 2 Test Card (Concierge, Wizard of Oz).
7. Tài chính 3 năm × 3 kịch bản, điểm hòa vốn, The Ask (Pre-seed), sử dụng vốn.
8. Đội ngũ & quản trị: Team Agreement (chữ T, Cố vấn chuyên môn bác sĩ TMH), ma trận rủi ro, đạo đức dữ liệu 5C (Luật 91/2025, NĐ 356/2025).
9. Kết luận; Tài liệu tham khảo; Phụ lục (câu hỏi phỏng vấn, mẫu phiếu, bảng giả định).
- **⏸ Điểm duyệt 6:** PDF bản Việt.

### Phase 7 – Báo cáo tiếng Anh + kiểm tra khớp số liệu
- Dịch đầy đủ, dùng chung `shared/numbers.tex`; `check_consistency.py` so sánh mọi con số giữa 2 PDF và với JSON; kiểm tra số trang (25–35), overfull box = 0.
- **⏸ Điểm duyệt 7:** PDF bản Anh + báo cáo đối chiếu.

### Phase 8 – Pitch Deck & kịch bản 4 người
- 13–15 slide theo 11 phần: Title, Problem, Solution (2 slide), Market, Business Model, Traction & Metrics (gồm slide "Bằng chứng đến hôm nay": đã kiểm chứng / giả định / sẽ kiểm chứng), Competition, Go-to-market, Financials, Team, The Ask (+ Demo, Q&A).
- Nhúng biểu đồ thực nghiệm; Speaker Notes chia đều 4 người, có câu chuyển tiếp; `QA_10_cau.md` (trách nhiệm pháp lý y khoa, bảo mật dữ liệu bệnh nhân, độ chính xác AI, tích hợp máy nội soi…).
- **⏸ Điểm duyệt 8:** file .pptx + ảnh xem trước từng slide.

### Phase 9 – Rà soát cuối & đóng gói
- Biên dịch sạch 2 bản, đối chiếu số liệu, chạy lại app, gom file nộp.

## 3. Cần bạn quyết định trước khi chạy
1. **Hạn nộp/thuyết trình** chính xác (để cắt giảm phạm vi nếu cần).
2. **Template slide + ảnh màu/font**: chép vào `ENT_Copilot/assets/` (hoặc cho phép Claude tự thiết kế bảng màu y tế).
3. **Mạng**: (a) nhờ admin mở các domain open-meteo.com, figshare.com/kaggle.com, hoặc (b) Claude viết script, bạn chạy trong VS Code trên Windows (có internet), hoặc (c) Claude lấy dữ liệu Open-Meteo qua trình duyệt tích hợp.
4. **Bộ ảnh nội soi tai**: bạn tải tay và giải nén vào `data/raw/otoscopy/` (Claude sẽ gửi link và cấu trúc thư mục cần có).
5. **Tên sản phẩm** và **thông tin bìa** (Khoa Toán – Tin hay Trường CNTT&TT; tên giảng viên hướng dẫn).

## 4. Quyết định đã chốt (21/12/2026) & lịch đến hạn 30/12/2026
- Slide: template `slide.pptx` (màu #84A9C9 / #3D3832 / nền #F8F6EE; font Public Sans, TAN Nimbus).
- Dữ liệu mạng: script chạy trên máy thật (phương án 2). Ảnh: dùng 2 bộ đã có trong `data/ear_images` (không cần tải thêm).
- Bìa: ĐHBK Hà Nội – Trường CNTT&TT – IT5305E. Pháp lý: chiến lược SaMD 2 giai đoạn (docs/legal_regulatory.md).

| Ngày | Phase | Điểm duyệt |
|---|---|---|
| 21–22/12 | 1. Nghiên cứu + dữ liệu công khai (Sơn chạy Open-Meteo) | ⏸1 |
| 22/12 | 2. Mô phỏng phòng khám | ⏸2 |
| 22–24/12 | 3. CV (chạy trên máy thật) | ⏸3 |
| 24/12 | 4. Dự báo + backtest | ⏸4 |
| 25/12 | 5. JSON + biểu đồ + Streamlit | ⏸5 |
| 26–27/12 | 6. Báo cáo VI | ⏸6 |
| 28/12 | 7. Báo cáo EN + đối chiếu số | ⏸7 |
| 28–29/12 | 8. Slide + speaker notes + Q&A | ⏸8 |
| 29–30/12 | 9. Rà soát, tập thuyết trình | – |
