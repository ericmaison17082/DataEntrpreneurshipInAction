# Quy trình làm việc nhóm ScopericFlo

Mục tiêu: `main` luôn chạy được, demo mở được và mọi con số trong báo cáo, slide khớp với `outputs/experiment_results.json`.

**Nhóm:** Đào Mai Sơn (trưởng nhóm), Nguyễn Thị Nhã Linh, Nguyễn Minh Dương, Nguyễn Đức Anh, Ngô Minh Tiến.

## Cài đặt lần đầu

1. Clone repo, rồi cài theo mục "Cài đặt" trong `README.md`.
2. Nhận `Goi_gui_thanh_vien.zip` từ Sơn, giải nén **đè lên thư mục gốc của repo**. Gói này chứa phần không đưa lên GitHub: quy tắc cho trợ lý AI, bộ prompt và danh mục ảnh. Thiếu gói này thì app báo lỗi ngay khi mở.
3. Ai cần ảnh nội soi (Đức Anh, Dương) thì tải thêm thư mục `ear_images` từ Drive, đặt vào `data/ear_images/`.
4. Kiểm tra: `pip install -r requirements-dev.txt`, `pytest`, rồi `streamlit run app/streamlit_app.py`.

## Một vòng làm việc

1. Nhận việc trong bảng phân công Excel. Mỗi việc có một mã, ví dụ `T31`.
2. Tạo nhánh: `git switch main`, `git pull`, `git switch -c exp/T31-nhan-vung`.
3. Làm, commit, chạy `pytest`.
4. Push nhánh, mở pull request vào `main`, điền đủ mẫu.
5. Người ở cột "Người duyệt" xem và bấm Approve. Người mở PR bấm **Squash and merge**.
6. Đổi trạng thái việc trong bảng thành "Xong".

Không push thẳng lên `main`.

## Đặt tên

Nhánh: `<loại>/<mã việc>-<mô tả không dấu>`. Commit: `<loại>(<phạm vi>): <mô tả tiếng Việt> [<mã việc>]`.

| Loại | Dùng khi | Ví dụ commit |
| --- | --- | --- |
| `feat` | Thêm chức năng cho code, app | `feat(app): nối mô hình nhận vùng [T32]` |
| `fix` | Sửa lỗi | `fix(business): tính CAC vào điểm hòa vốn [T40]` |
| `docs` | Báo cáo, slide, tài liệu | `docs(bao-cao): đổi khung 5C theo bài giảng [T20]` |
| `exp` | Chạy thí nghiệm, có số mới | `exp(cv): chạy lọc ảnh mờ P3.1 [T30]` |
| `data` | Dữ liệu, giá thuốc, nguồn | `data(thuoc): bổ sung 5 giá thuốc [T12]` |
| `chore` | Việc lặt vặt | `chore(repo): thêm quy trình nhóm [T02]` |

Việc chưa có mã thì dùng `misc`. Mỗi commit và mỗi pull request chỉ làm một việc.

## Quy tắc giữ kết quả trung thực

Người duyệt phải kiểm tra các điểm này:

1. **Không gõ tay con số.** Số thí nghiệm và tài chính chỉ đi qua `save_result()` vào `outputs/experiment_results.json`, rồi chạy `python scripts/make_numbers_tex.py`. Số từ bên ngoài phải có dòng trong `data/public/sources.csv`.
2. **Khóa cách làm trước khi xem kết quả.** Thị giác máy tính theo `docs/giao_thuc_cv.md`. Tập test chỉ chạy một lần, không dùng để chọn ngưỡng hay mô hình.
3. **Nêu cả kết quả không đẹp.** Phân tích làm sau khi đã xem test phải ghi "phân tích bổ sung".
4. **Dữ liệu mô phỏng luôn ghi "MÔ PHỎNG"**, giả định luôn ghi "giả định".
5. **AI chỉ đưa bản nháp hoặc gợi ý tham khảo.** Không viết là AI chẩn đoán hay dự đoán bệnh.
6. **Không đưa lên GitHub** ảnh nội soi, danh mục ảnh có mã bệnh nhân, ghi chép phỏng vấn có tên bác sĩ.

## File chỉ một người sửa

Các file này không gộp được khi hai người cùng sửa. Người khác gửi nội dung hoặc góp ý, không sửa thẳng.

| File | Người giữ |
| --- | --- |
| `report_*/main.tex`, PDF cuối `ScopericFlo_*.pdf` | Sơn |
| `slides/build_deck.py` và file `.pptx` sinh ra từ nó | Dương |
| `src/ent_copilot/business/financials.py`, mục `business` trong `config.yaml` | Tiến |
| `src/ent_copilot/cv/` | Đức Anh |
| `data/public/sources.csv`, `drug_catalog.csv` | Linh |

Các chương `.tex` thì người phụ trách mục nào sửa mục đó, cả bản VI và EN.

## Kiểm tra

```bash
pytest                                # trước mỗi pull request, chạy vài giây
python scripts/check_consistency.py   # sau khi build lại hai báo cáo
pytest -m nop_bai                     # trước khi nộp: liệt kê những gì còn phải sửa
```

`pytest -m nop_bai` báo lỗi ở thời điểm này là bình thường. Tất cả phải qua trước trưa 29/12.
