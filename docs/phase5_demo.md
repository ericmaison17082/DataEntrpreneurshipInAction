# Phase 5 – Web demo Streamlit (4 tab)

Chạy: `streamlit run app/streamlit_app.py` (hoặc `run_demo.bat`). Ngày demo cố định 21/12/2026. Ảnh chụp màn hình: `outputs/screenshots/app_tab{1..4}.png`.

| Tab | Chức năng | Nguồn dữ liệu | Trạng thái |
|---|---|---|---|
| ① Nội soi & phiếu 1 chạm | Watch Folder (ảnh mẫu ENTRep theo mã giả danh) / tải ảnh; lọc ảnh mờ (phương sai Laplacian, có nút giả lập trẻ cựa quậy); phiếu nháp: chọn vùng + tick cụm từ (thư viện từ 566 phiếu ENTRep) → bác sĩ sửa → duyệt & tải phiếu; so sánh tái khám cùng vùng | ENTRep (thật, công khai) | Chạy được. Ngưỡng mờ TẠM (chọn trên ảnh mờ nhân tạo) cho đến khi có P3.1 |
| ② Kê đơn & tủ thuốc FEFO | Phác đồ mẫu, sửa số lượng, cảnh báo trùng hoạt chất, kế hoạch xuất FEFO theo lô, trừ kho, cảnh báo cận date ≤60/≤90 ngày, nhập kho từ văn bản hóa đơn (OCR mô phỏng) | Lô thuốc MÔ PHỎNG | Chạy được |
| ③ Dự báo cao điểm | Dự báo lượt khám 21–27/12/2026, PM2.5 28 ngày (thật), gợi ý định mức nhập theo z, kiểm chứng lùi 52 tuần | forecast_next7.csv, experiment_results.json | Chạy được |
| ④ Dashboard | KPI 30 ngày (MÔ PHỎNG), biểu đồ 90 ngày, bằng chứng thực nghiệm đọc từ JSON, số phiếu/đơn trong phiên | daily_visits.csv, JSON | Chạy được; chỉ số CV hiện sau Phase 3 |

## Điểm nối với Phase 3 (tự động, không cần sửa app)
- P3.1 ghi `results["cv"]["blur"]["threshold"]` → app dùng ngưỡng này thay ngưỡng tạm.
- P3.4 cung cấp `ent_copilot.cv.draft_report.draft(img_bgr) -> {"region", "candidates": [{"desc_vi", "desc_en", "similarity"}]}` → app tự điền vùng và xếp cụm từ theo độ tương đồng.
- P3.3 lưu ảnh `outputs/figures/vi/gradcam_*.png` → hiện trong mục Grad-CAM của tab ①.

## Kịch bản demo 3 phút (gợi ý)
1. Tab ①: chọn BN-0009 → ảnh bị làm mờ bị gắn "Mờ – đề nghị bỏ" → chọn ảnh rõ, tick 2 cụm từ → duyệt → xem so sánh tái khám mũi trái 07/2024 vs 10/2024.
2. Tab ②: phác đồ viêm mũi xoang cấp, thêm Augmentin → cảnh báo trùng hoạt chất → bỏ, xác nhận đơn → tồn giảm theo lô hết hạn trước; chỉ ra lô D28 còn 31 ngày.
3. Tab ③: cuối tuần dự báo đông hơn → bảng đề nghị nhập; kéo z để thấy đánh đổi.
4. Tab ④: các con số bằng chứng (nhớ nói "mô phỏng").
