# ScopericFlo – Trợ lý AI nội soi & Tủ thuốc thông minh cho phòng khám TMH nhỏ

Đồ án IT5305E – Đại học Bách Khoa Hà Nội. Xem `KE_HOACH_THUC_HIEN.md` (kế hoạch 9 phase).

**Nhóm:** Đào Mai Sơn (trưởng nhóm), Nguyễn Thị Nhã Linh, Nguyễn Minh Dương, Nguyễn Đức Anh, Ngô Minh Tiến.

**Thành viên mới clone repo:** đọc [`CONTRIBUTING.md`](CONTRIBUTING.md) trước. Cần thêm gói file gửi riêng thì app mới chạy đủ.

## Cài đặt (Windows, VS Code)
```powershell
cd D:\KHDL_2026B\IT5305E\ENT_Copilot
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # nếu bị chặn: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
python -m pip install -U pip
pip install -r requirements.txt
pip install -e .                       # để chạy được "python -m ent_copilot..."
```
Hoặc trong VS Code: `Ctrl+Shift+P` → *Tasks: Run Task* → chọn task theo số thứ tự.

## Chạy theo bước
| Bước | Lệnh | Đầu ra |
|---|---|---|
| 0. Kiểm tra máy | `python scripts/check_env.py` | in ra thư viện thiếu + kiểm tra mạng Open-Meteo |
| 1. Thời tiết + PM2.5 Hà Nội | `python -m ent_copilot.collect.openmeteo` | `data/public/hanoi_env_daily.csv` |
| 2. Kiểm kê ảnh nội soi | `python -m ent_copilot.data.build_manifest` | `data/interim/manifest_*.csv`, `data_audit.json` |
| 4a. Dự báo 7 ngày | `python -m ent_copilot.forecast.train_forecast` | `data/interim/forecast_*.csv`, JSON `forecast.*` |
| 4b. Backtest tủ thuốc | `python -m ent_copilot.inventory.backtest` | JSON `inventory.*` |
| 4c. Biểu đồ Phase 4 | `python -m ent_copilot.viz.phase4_figures` | `outputs/figures/{vi,en}/forecast_backtest.png`, `inventory_*.png` |
| 5. Web demo | `streamlit run app/streamlit_app.py` (hoặc `run_demo.bat`) | 4 tab, mở http://localhost:8501 |
| 3. Thị giác máy tính | theo `docs/giao_thuc_cv.md` (chưa chạy) | JSON `cv.*` |
| 6–7. Báo cáo VI, EN | `build_reports.bat` | PDF trong `report_vi/`, `report_en/`; `outputs/consistency_report.md` |
| 8. Pitch deck | `python slides/build_deck.py` (cần `slide.pptx` ở thư mục cha) | `slides/ScopericFlo_PitchDeck.pptx`, lời nói, Q&A |
| Kiểm tra | `pytest`; trước khi nộp: `pytest -m nop_bai` | danh sách lỗi còn lại |

## Cấu trúc
```
config.yaml        tham số trung tâm
src/ent_copilot/   mã nguồn (collect, data, cv, forecast, inventory, viz, common)
data/              raw/ (tải về), public/ (đã chuẩn hóa, có nguồn), interim/, sim/ (MÔ PHỎNG), ear_images/
outputs/           experiment_results.json (nguồn số liệu duy nhất), figures/vi|en (300 DPI)
docs/              nghiên cứu thị trường, pháp lý, giả định mô phỏng
report_vi/ report_en/ slides/
```
