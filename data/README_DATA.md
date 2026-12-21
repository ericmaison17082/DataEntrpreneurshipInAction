# Dữ liệu

## 1. Ảnh nội soi (đã có trong `data/ear_images/`)
```
data/ear_images/
├─ images/                      # 566 ảnh PNG 640x480 – bộ ENTRep (ACM MM 2025), BV Thống Nhất TP.HCM
├─ data.json                    # nhãn vùng giải phẫu (7 lớp) + mô tả lâm sàng song ngữ Việt/Anh
└─ Oto-Endoscopic_Images/       # ~3.014 ảnh JPG 500x500, 5 lớp tình trạng tai
   ├─ Acute_Otitis_Media/  ├─ Cerumen_Impaction/  ├─ Chronic_Otitis_Media/
   ├─ Myringosclerosis/    └─ Normal/
```
- **ENTRep:** dùng cho phân loại vùng giải phẫu (tính năng vận hành) và truy hồi mô tả song ngữ (bản nháp phiếu).
  Nguồn: https://aichallenge.hcmus.edu.vn/acm-mm-2025/entrep ; bài báo arXiv:2508.04801. Cần đọc "Dataset Usage Guideline" và trích dẫn.
- **Oto-Endoscopic (5 lớp):** có ảnh trùng tuyệt đối và nhiều khả năng ảnh tăng cường (augmented) → bắt buộc chia tập theo `group_id`.
  Nguồn gốc cần xác minh (các bộ tương tự: Viscaino et al. 2020 – figshare "Ear imagery database"; Roboflow "ENT-Ear-classefication", CC BY 4.0).
  Ghi rõ nguồn bạn đã tải về vào `data/public/sources.csv`.

## 2. Môi trường Hà Nội
`python -m ent_copilot.collect.openmeteo` → `data/public/hanoi_env_daily.csv` (ERA5 + CAMS, 2023→nay).

## 3. Dữ liệu mô phỏng (`data/sim/`)
Lượt khám, đơn thuốc, lô thuốc: sinh bởi `ent_copilot.forecast.simulate_clinic`, cột `simulated=True`.
