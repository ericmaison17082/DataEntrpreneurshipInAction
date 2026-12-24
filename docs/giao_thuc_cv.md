# Giao thức thực nghiệm thị giác máy tính (Phase 3)

File này ghi **mọi lựa chọn trước khi chạy**. Đức Anh và Sơn đọc, sửa nếu cần, rồi commit **trước** khi chạy P3.1. Sau đó không sửa nữa. Phân tích làm thêm khi đã xem kết quả thì ghi là "phân tích bổ sung".

**Trạng thái:** bản đề xuất, chưa khóa. Người khóa: ____ · Ngày: ____ · Commit: ____

## 1. Quy tắc chung

| Mục | Giá trị |
| --- | --- |
| Đơn vị chia dữ liệu | cột `group_id` trong manifest: ENTRep theo bệnh nhân, bộ 5 lớp theo nhóm ảnh gốc |
| Seed | 42 |
| Mô hình | MobileNetV3-Small, ảnh 224, 8 epoch, batch 32 (`config.yaml > cv`) |
| Chọn epoch, tham số theo test | Không. Số epoch cố định, không dò thêm |
| Khoảng tin cậy | bootstrap 1.000 lần, lấy mẫu lại theo `group_id`, mức 95% |
| Ghi kết quả | `save_result(..., simulated=False)`; accuracy và recall ghi dạng 0–1 |
| Kết quả thấp hơn kỳ vọng | vẫn báo cáo, không chạy lại với seed khác để lấy số đẹp |

## 2. Từng thí nghiệm

### P3.1. Lọc ảnh mờ
- **Dữ liệu:** ảnh ENTRep và bản làm mờ nhân tạo của chúng, tỷ lệ 1:1. Mờ Gauss sigma 1,5–4; mờ chuyển động 9–25 px.
- **Chia:** 80% bệnh nhân để chọn ngưỡng, 20% để kiểm tra.
- **Chọn ngưỡng:** F1 cao nhất trên phần 80%.
- **Báo cáo:** `cv.blur`: `threshold`, `f1_test`, precision, recall.
- **Giới hạn phải ghi:** ảnh mờ là nhân tạo, chưa phải ảnh mờ thật khi trẻ cựa.

### P3.2. Nhận vùng giải phẫu (7 lớp)
- **Dữ liệu:** 566 ảnh, 286 bệnh nhân. Lớp ít nhất là họng, 27 ảnh, nên một lần chia 80/20 chỉ còn khoảng 5 ảnh họng để kiểm tra.
- **Chia:** `StratifiedGroupKFold` 5 phần theo bệnh nhân. Gộp dự đoán của 5 phần, mỗi ảnh được kiểm tra đúng một lần.
- **Không lật ngang ảnh**, vì nhãn có trái và phải.
- **So với:** đoán lớp nhiều nhất; hồi quy logistic trên đặc trưng màu.
- **Báo cáo:** `cv.region`: `accuracy`, `macro_f1`, khoảng tin cậy, ma trận nhầm lẫn.

### P3.3. Tình trạng tai 5 lớp và Grad-CAM (làm nếu còn thời gian)
- **Dữ liệu:** 3.014 ảnh, khoảng 354 nhóm ảnh gốc. Bỏ 4 nhóm có nhiều nhãn khác nhau.
- **Chia:** một lần 80/20 theo nhóm.
- **Báo cáo:** `cv.otoscopy5`: `accuracy`, `macro_f1`, khoảng tin cậy. Ghi kèm độ chính xác khi mỗi nhóm chỉ tính một ảnh, vì nhiều ảnh là bản xoay của nhau.
- **Grad-CAM:** 3 ảnh đúng và 3 ảnh sai, chọn ngẫu nhiên theo seed, không chọn ảnh đẹp.
- **Cách gọi:** "gợi ý tham khảo", thuộc giai đoạn 2.

### P3.4. Bản nháp mô tả bằng truy hồi
- **Cách làm:** lấy 5 ảnh gần nhất cùng vùng, **của bệnh nhân khác**, trong ENTRep.
- **Tính đúng:** ít nhất 1 trong 5 ảnh có chung ít nhất một cụm mô tả với ảnh đang xét. Tách cụm theo dấu `;`, viết thường.
- **So với:** 5 ảnh ngẫu nhiên cùng vùng. Cụm phổ biến rất dễ trùng, nên thiếu mốc này thì con số không có nghĩa.
- **Báo cáo:** `cv.draft`: `recall_at_1`, `recall_at_5`, `recall_at_5_random`.

## 3. Mốc dừng

18h ngày 27/12 mục nào chưa có số thì bỏ khỏi phần kết quả, chuyển sang mục thiết kế thí nghiệm và nói rõ là chưa chạy.

## 4. Để sau dự án

Hai bác sĩ chấm độc lập khoảng 60 bản nháp (đúng, sửa nhẹ, sai), tính tỷ lệ dùng được và hệ số Kappa.
