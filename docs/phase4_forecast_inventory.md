# Phase 4 – Dự báo nhu cầu & backtest tủ thuốc (DỮ LIỆU VẬN HÀNH MÔ PHỎNG)

> Chạy lại: `python -m ent_copilot.forecast.train_forecast` → `python -m ent_copilot.inventory.backtest` → `python -m ent_copilot.viz.phase4_figures`
> Số liệu: `outputs/experiment_results.json > forecast.*, inventory.*`. Hình: `outputs/figures/{vi,en}/forecast_backtest.png, inventory_tradeoff.png, inventory_comparison.png`.
> Môi trường (PM2.5, nhiệt độ) là dữ liệu thật Open-Meteo; lượt khám và nhu cầu thuốc là mô phỏng Phase 2.

## 1. Thiết kế thực nghiệm
- **Dự báo lượt khám 1–7 ngày:** mỗi tối Chủ nhật dự báo Thứ Hai–Chủ nhật tuần sau. Walk-forward 52 tuần (21/12/2025–20/12/2026), huấn luyện lại mỗi 4 tuần chỉ bằng dữ liệu đã quan sát.
- **Mô hình:** Seasonal Naive (cùng thứ tuần trước) → Ridge (log) → LightGBM (Poisson), mỗi mô hình với 3 bộ đặc trưng: *lịch* (thứ, tháng, Tết + lượt khám quá khứ), *+ PM2.5 đã quan sát* (triển khai được ngay), *+ PM2.5 thật của ngày đích* (cận trên, tương đương có dự báo AQI hoàn hảo).
- **Mốc tham chiếu:** kỳ vọng thật μ của bộ mô phỏng → sai số không thể giảm thêm (nhiễu Negative Binomial). Chỉ có được vì dữ liệu là mô phỏng.
- **Nhu cầu thuốc:** top-down = dự báo lượt khám × tỉ lệ đơn vị thuốc/lượt khám 56 ngày gần nhất, đo WAPE theo tuần cho 10 mã.
- **Backtest tủ thuốc 52 tuần × 30 lần lặp**, cùng nhu cầu, cùng tồn đầu kỳ, cùng nhà cung cấp (giao 1–3 ngày, lô còn 35–95% hạn dùng):
  - *Thủ công:* kiểm kho Chủ nhật, nhập bù lên định mức cố định = 2 tuần tiêu thụ TB năm trước; lấy lô ngẫu nhiên.
  - *FEFO, định mức cố định:* như trên nhưng xuất lô hết hạn trước (tách riêng lợi ích FEFO).
  - *FEFO + dự báo:* nhập bù = dự báo 10 ngày + tồn an toàn z·σ (σ từ sai số các tuần trước, z = 1,65); lô sắp hết hạn trong chu kỳ không tính vào tồn khả dụng.
  - Chi phí = thuốc hủy (giá nhập) + chi phí giữ tồn 20%/năm + lãi gộp mất khi thiếu thuốc. Giá nhập = 75% giá bán (GIẢ ĐỊNH).
  - *Kịch bản căng thẳng (độ nhạy):* mua theo đợt lớn 8 tuần + lô giao tới chỉ còn 10–50% hạn dùng.

## 2. Kết quả chính
| Chỉ số | Giá trị |
|---|---|
| MAE lượt khám/ngày: Seasonal Naive → Ridge lịch (tốt nhất triển khai được) | 13,7 → 10,1 (−26,4%) |
| Sàn nhiễu (μ thật) / khoảng cách của mô hình tốt nhất | 9,6 / +4,8% |
| Thêm PM2.5 đã quan sát (LightGBM / Ridge) | −1,1% / +0,6% MAE (gần như không đổi) |
| Thêm PM2.5 thật của ngày đích (LightGBM, cận trên) | −5,9% MAE |
| Phát hiện tuần cao điểm (≥ P75 = 277 lượt/tuần, 12/51 tuần): F1 tốt nhất | 0,33; ngay cả μ thật chỉ 0,44 |
| WAPE nhu cầu thuốc theo tuần: top-down vs tuần trước | 16,4% vs 25,9% |
| Tồn kho bình quân: Thủ công → FEFO + dự báo | 51,5 → 40,5 triệu VND (−21,5%) |
| Tỷ lệ đáp ứng đơn thuốc | 99,97% → 99,60% (ngày thiếu ≥1 mã: 2,2 → 5,9) |
| Cùng mức phục vụ (nội suy đường thủ công) | tồn kho thấp hơn 3,5–8,7% |
| Tổng chi phí/năm, kịch bản cơ sở | chênh −0,2 triệu VND (KTC95% gồm 0 → không khác biệt) |
| Thuốc hủy, kịch bản cơ sở | 0 ở cả 3 cách |
| Kịch bản căng thẳng: thuốc hủy Thủ công → FEFO (cùng định mức) | 48,4 → 0 triệu VND/năm |

## 3. What – So what – Now what
**What.** Dự báo theo lịch giảm 26% sai số so với cách "nhìn tuần trước" và chỉ cách giới hạn lý thuyết 5%. PM2.5 *đã quan sát* gần như không thêm thông tin; PM2.5 *của chính ngày đích* giúp 6%. Tuần cao điểm phần lớn do ngẫu nhiên nên khó báo trước. Với 10 mã thuốc bán nhanh và định mức 2 tuần, không có thuốc hết hạn; dự báo giúp giảm 21% vốn nằm trong tủ nhưng đổi lại thiếu thuốc nhiều hơn một chút. FEFO chỉ phát huy khi phòng khám mua theo đợt lớn và nhận lô ngắn hạn.

**So what.**
1. Giá trị chính của phân hệ 3 không nằm ở "AI phức tạp": mô hình đơn giản (Ridge theo lịch) đã gần trần. Trong pitch nên nói "dự báo đủ tốt để đặt hàng", không hứa "dự báo chính xác tuần dịch".
2. Lợi ích PM2.5 phụ thuộc vào việc có **dự báo** AQI 5–7 ngày (CAMS/Open-Meteo cung cấp sẵn), không phải số đo hôm nay → kiến trúc cần lấy dự báo AQI. Hạn chế: hiệu ứng PM2.5 trong mô phỏng (+4%/10 µg/m³) là giả định, và kết quả này một phần là hệ quả của giả định đó.
3. Nỗi đau "thuốc hết hạn" không tự xuất hiện với danh mục 10 thuốc bán chạy; nó phụ thuộc vào **cách mua (đợt lớn)** và **hạn còn lại khi nhận hàng**. Đó chính là các câu hỏi cần kiểm chứng.
4. Kịch bản căng thẳng cho tổng chi phí giảm 91 triệu VND/năm, nhưng con số này **chưa trừ chiết khấu mua số lượng lớn** mà phòng khám được hưởng → chỉ dùng 48,4 triệu VND/năm (phần FEFO) làm cận trên lợi ích khi trình bày, kèm chữ "kịch bản giả định".

**Now what.**
- Test Card tủ thuốc: thu 6–12 tháng hóa đơn nhập + sổ xuất của 2–3 phòng khám → đo (a) chu kỳ/khối lượng mua, (b) % hạn còn lại khi nhận, (c) giá trị thuốc hủy/năm, (d) số lần thiếu thuốc. Chỉ số quyết định: giá trị hủy/năm > giá thuê bao năm của gói nâng cao.
- Bổ sung danh mục thuốc bán chậm (đuôi dài) khi có dữ liệu thật; đây là nơi FEFO + cảnh báo cận date có ích nhất.
- Thêm đặc trưng dự báo AQI (Open-Meteo forecast) khi triển khai; đo lại mức giảm MAE so với cận trên 5,9%.
- Cho phép chủ phòng khám chọn mức z (đánh đổi tồn kho – thiếu thuốc) thay vì cố định.

## 4. Hạn chế
Dữ liệu vận hành mô phỏng; hiệu ứng PM2.5 và cơ cấu bệnh là giả định; 10 mã thuốc (5 giá giả định); chưa mô hình hóa chiết khấu nhà phân phối, đổi trả hàng cận date, sai lệch sổ sách thủ công; một phòng khám 2 ghế.
