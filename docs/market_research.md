# Phase 1 – Nghiên cứu thị trường & dữ liệu công khai (bản nháp chờ duyệt)

> Cập nhật 21/12/2026. Mọi số có mã nguồn `Sxx` trong `data/public/sources.csv`. Cột "Trạng thái": **đã xác minh** / **cần đối chiếu** / **giả định – cần kiểm chứng**.

## 1. Quy mô phòng khám TMH Hà Nội

| Chỉ tiêu | Giá trị | Nguồn | Trạng thái |
|---|---|---|---|
| Cơ sở TMH đang hoạt động tại Hà Nội | 275 | S01 | cần đối chiếu cổng Sở Y tế |
| Hồ sơ giấy phép TMH (kể cả đã ngưng) | 476 | S01 | cần đối chiếu |
| Tỷ lệ phòng khám nhỏ 1–3 ghế | ~70% | – | giả định – cần kiểm chứng |
| Lượt khám/ngày phòng khám nhỏ (mùa thường) | 25–45 | – | giả định – kiểm chứng bằng phỏng vấn |

Địa giới: Hà Nội có **126 đơn vị hành chính cấp xã (51 phường, 75 xã)** theo NQ 1656/NQ-UBTVQH15, áp dụng từ 01/7/2025 (S06). Dữ liệu cũ ghi "quận/huyện" sẽ chuẩn hóa thành "khu vực (cũ)".

## 2. Mặt bằng giá dịch vụ

| Dịch vụ | Mức giá | Nguồn |
|---|---|---|
| Nội soi TMH phổ biến | 200.000–300.000 đ/lần | S02 |
| Khám TMH (bệnh viện) | 150.000–300.000 đ | S05 |
| Nội soi TMH (bệnh viện) | 200.000–350.000 đ | S05 |
| Khám TMH kèm nội soi (Vinmec) | 405.000–1.040.000 đ | S03, S04 |

→ Doanh thu nội soi của phòng khám nhỏ (ước tính sơ bộ, chờ kiểm chứng): 25–45 lượt/ngày × 200–300 nghìn đ.

## 3. Đối thủ & phương án thay thế

| Nhóm | Ví dụ | Điểm mạnh | Khoảng trống cho dự án |
|---|---|---|---|
| Phần mềm quản lý phòng khám | FPT.eClinic (S17), Nanosoft (S18), Medisoft, MISA AMIS; TDClinic (cần xác minh) | HIS/EMR, thu ngân, BHYT | Không chuyên nội soi TMH, không dự báo tồn kho theo môi trường |
| Phần mềm đi kèm máy nội soi | Phần mềm chụp/in phiếu của hãng máy | Kết nối máy sẵn | Gắn chặt 1 hãng, không quản lý kho, không AI |
| Sổ sách / Excel / Zalo | – | Miễn phí, quen dùng | Sai lệch tồn kho, mất dữ liệu tái khám |

## 4. Cơ sở khoa học cho dự báo theo PM2.5

- PM2.5 Hà Nội năm 2022 vượt khuyến nghị WHO hơn 3,12 lần (S15).
- Nghiên cứu chuỗi thời gian: PM2.5 tăng 10 µg/m³ liên quan +0,84% nhập viện do nhiễm khuẩn hô hấp trên ở độ trễ 0–3 ngày (S16) → căn cứ chọn biến trễ 0–7 ngày trong mô hình.
- Dữ liệu PM2.5 dùng trong dự án là **dữ liệu mô hình CAMS (~40 km)** qua Open-Meteo, không phải số đo trạm → ghi rõ trong báo cáo.

## 5. Danh mục thuốc TMH (`data/public/drug_catalog.csv`)

30 dòng theo hoạt chất, 11 dòng đã có giá tham khảo + link (Long Châu), 19 dòng **cần tra cứu**. Hạn dùng lô thuốc trong mô phỏng sẽ là giả định (18–36 tháng) và ghi rõ.

## 6. Bộ ảnh nội soi (kiểm kê bằng `build_manifest`)

| Bộ | Số ảnh | Lớp | Phát hiện quan trọng | Dùng cho |
|---|---|---|---|---|
| ENTRep (BV Thống Nhất, ACM MM 2025) – S11 | 566 | 7 vùng giải phẫu + mô tả song ngữ | 286 bệnh nhân (≤ 11 ảnh/người) → chia tập theo bệnh nhân | **Giai đoạn 1**: tự điền vùng khám + gợi ý mô tả từ thư viện thuật ngữ |
| Oto-Endoscopic 5 lớp – nguồn khả dĩ S13 | 3.014 | Normal, AOM, Cerumen, Chronic OM, Myringosclerosis | Chỉ ~**354 ảnh gốc** (băm bất biến xoay/lật) → bộ đã tăng cường ~8,5 lần; 92 ảnh trùng tuyệt đối | **Giai đoạn 2**: phân loại tham khảo + Grad-CAM, chia tập theo nhóm |

→ Nếu chia ngẫu nhiên trên bộ 5 lớp, độ chính xác sẽ bị **thổi phồng** vì ảnh xoay/lật của cùng 1 ảnh gốc nằm ở cả train và test. Dự án chia theo nhóm và sẽ báo cáo rõ.

## 7. Việc còn mở (giao cho nhóm)
1. Tra 19 giá thuốc còn thiếu (ưu tiên nhà thuốc chuỗi có giá niêm yết) – 30 phút.
2. Phỏng vấn 2–3 bác sĩ TMH: lượt khám/ngày, thời gian làm phiếu/ca, cách quản lý tủ thuốc, số thuốc hủy do hết hạn.
3. Xác nhận nguồn tải bộ Oto-Endoscopic và đọc Dataset Usage Guideline của ENTRep.
