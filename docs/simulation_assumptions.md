# Phase 2 – Giả định mô phỏng phòng khám (DỮ LIỆU MÔ PHỎNG)

> Nguồn chạy: `python -m ent_copilot.forecast.simulate_clinic` → `data/sim/*.csv`; tham số ở `config.yaml > simulation`.
> Dữ liệu **môi trường là thật** (Open-Meteo, 1.450 ngày, 01/2023–12/2026). Dữ liệu **vận hành là mô phỏng**.

## 1. Cơ chế sinh dữ liệu
Lượt khám/ngày ~ Negative Binomial(μ, k=12), với
log μ = hằng số + hệ số tháng + cuối tuần (×1,30) + log(1,04)·(PM2.5 trễ 1–3 ngày − 45)/10 + log(1,02)·|Δ nhiệt độ 3 ngày| + Tết.
Hằng số được hiệu chỉnh để trung bình ngày mở cửa = 35 lượt.

## 2. Bảng giả định (cần kiểm chứng)
| Tham số | Giá trị | Căn cứ | Cách kiểm chứng |
|---|---|---|---|
| Lượt khám TB/ngày mở cửa | 35 | Khoảng 25–45 (giả định Phase 1) | Phỏng vấn 2–3 bác sĩ, Test Card |
| Hiệu ứng PM2.5 | +4% / +10 µg/m³ (trễ 1–3 ngày) | Tài liệu: +0,84% đến ~+10% (S16, nghiên cứu nhi khoa) | Dữ liệu pilot 3 tháng |
| Hiệu ứng giao mùa | +2% / 1°C chênh nhiệt độ | Giả định | Pilot |
| Hệ số tháng | cao T11–T4, thấp T6–T8 | Giả định theo mùa dị ứng/giao mùa | Sổ khám 12 tháng của phòng khám pilot |
| Tết | nghỉ 30 Tết – mùng 5; tuần sau ×1,2 | Giả định | Phỏng vấn |
| Tỷ lệ trẻ em / nội soi / tái khám | 40% / 65% / 25% | Giả định | Phỏng vấn |
| Cơ cấu bệnh & độ nhạy PM2.5 | 8 nhóm (viêm mũi dị ứng nhạy nhất +6%/10 µg) | Giả định | Pilot |
| Phác đồ mẫu | 7 phác đồ, 10 mã thuốc | Mẫu minh họa, **cần bác sĩ cố vấn duyệt** | Cố vấn chuyên môn |
| Giá thuốc | 5 mã giá thật (Long Châu), 5 mã giá giả định (`price_assumed=True`) | drug_catalog.csv | Linh tra giá (P1.3) |
| Hạn dùng | 18–36 tháng; lô giao tới còn 35–95% hạn | Giả định | Hóa đơn nhập của phòng khám |

## 3. Kết quả kiểm tra (outputs/experiment_results.json > simulation.clinic)
- 1.422 ngày mở cửa, 49.658 lượt khám, TB 34,9 lượt/ngày (p95 = 60).
- Tương quan lượt khám – PM2.5 trễ 1–3 ngày: r = 0,20 (do mô hình CAMS ít chênh lệch theo mùa, xem docs/market_research.md).
- 99.306 dòng thuốc; 10 mã thuốc trong tủ.
- Hình: `outputs/figures/{vi,en}/sim_check.png`.

## 4. Lưu ý khi trình bày
- Luôn ghi "MÔ PHỎNG" trên biểu đồ/bảng dùng dữ liệu này.
- Kết quả Phase 4 (dự báo, backtest tủ thuốc) chỉ chứng minh **quy trình** và **độ lớn tương đối** của lợi ích, không phải số đo thực tế.
