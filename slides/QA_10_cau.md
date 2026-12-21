# 10 câu hỏi Q&A dự kiến

## 1. [Pháp lý y khoa] Nếu bản nháp AI sai và bác sĩ duyệt nhầm thì ai chịu trách nhiệm?
**Trả lời (Sơn):** Bác sĩ là người duyệt và chịu trách nhiệm chuyên môn như với mọi công cụ hỗ trợ; AI chỉ đưa bản nháp, không đưa kết luận. Thiết kế giảm rủi ro: bắt buộc duyệt, chỉ số bảo vệ theo dõi tỷ lệ sửa (giảm bất thường = duyệt cho xong), hợp đồng ghi rõ phạm vi, mua bảo hiểm trách nhiệm. Giai đoạn 1 không đưa thông tin hỗ trợ chẩn đoán.

## 2. [Pháp lý y khoa] Phần mềm của nhóm có phải trang thiết bị y tế không? Có cần giấy phép?
**Trả lời (Sơn):** Theo NĐ 98/2021 sửa đổi bởi NĐ 07/2023, phần mềm đáp ứng định nghĩa TTBYT thì quản lý như TTBYT. Giai đoạn 1 là phần mềm vận hành (lọc ảnh, nhận vùng, tủ thuốc, dự báo) nên nhóm đánh giá không cần giấy phép – sẽ xin ý kiến chuyên gia pháp lý. Grad-CAM và gợi ý tình trạng ở giai đoạn 2 sẽ phân loại rủi ro và công bố tiêu chuẩn nếu là loại A/B; đã dự trù 150 triệu năm 2.

## 3. [Bảo mật dữ liệu] Ảnh nội soi là dữ liệu sức khỏe nhạy cảm. Nhóm tuân thủ Luật 91/2025 thế nào?
**Trả lời (Dương):** Tách thông tin định danh khỏi ảnh: ảnh gắn mã giả danh, bảng tên–SĐT mã hóa và phòng khám giữ khóa; mô hình chỉ nhận ảnh đã xóa siêu dữ liệu. Đồng ý riêng cho lưu ảnh, gửi Zalo, dùng ảnh ẩn danh cải thiện mô hình; có thể rút lại, yêu cầu xóa. Đánh giá tác động trước khi xử lý theo NĐ 356/2025; nhật ký truy cập; không bán, không chia sẻ dữ liệu.

## 4. [Bảo mật dữ liệu] Gửi ảnh nội soi qua Zalo có an toàn không?
**Trả lời (Dương):** Chỉ gửi khi bệnh nhân/phụ huynh đồng ý; gửi qua Zalo OA của chính phòng khám tới đúng tài khoản đã xác nhận; ảnh không kèm tên bệnh. A/B test có chỉ số bảo vệ về khiếu nại quyền riêng tư; bệnh nhân không đồng ý vẫn nhận tin nhắc dạng chữ.

## 5. [Độ chính xác AI] Độ chính xác mô hình AI là bao nhiêu? Sao còn ô 'chờ P3'?
**Trả lời (Đức Anh):** Kết quả thị giác máy tính đang chạy trên máy có mạng để tải trọng số; báo cáo tự điền khi xong. Điều nhóm nhấn mạnh là cách đo đúng: bộ ảnh tai 5 lớp có 3.014 ảnh nhưng chỉ khoảng 354 ảnh gốc, chia ngẫu nhiên sẽ thổi phồng độ chính xác; nhóm chia theo nhóm ảnh gốc và theo bệnh nhân. Giai đoạn 1 dùng AI cho việc ít rủi ro: lọc ảnh mờ, nhận vùng, gợi ý cụm từ.

## 6. [Độ chính xác AI] Dữ liệu huấn luyện từ nước ngoài, một thiết bị – có dùng được ở Việt Nam?
**Trả lời (Đức Anh):** Đó là hạn chế đã ghi trong báo cáo. Giai đoạn 1 dựa trên ENTRep (bệnh viện Việt Nam, mô tả tiếng Việt). Bộ 5 lớp chỉ dùng cho giai đoạn 2 và phải kiểm định lại trên ảnh của phòng khám pilot, có bác sĩ gán nhãn, trước khi công bố TTBYT.

## 7. [Tích hợp máy nội soi] Phòng khám dùng máy nội soi nhiều hãng khác nhau, kết nối thế nào?
**Trả lời (Đức Anh):** Ba cơ chế không phụ thuộc hãng: theo dõi thư mục phần mềm của máy lưu ảnh; capture card HDMI/AV chuẩn UVC bắt luồng video từ cổng màn hình (máy tính nhận như webcam); tải ảnh thủ công. Capture card giá thấp, nằm trong phí cài đặt 2 triệu.

## 8. [Thị trường] Thị trường Hà Nội chỉ khoảng 192 phòng khám nhỏ – có đủ lớn để khởi nghiệp?
**Trả lời (Linh):** Không đủ nếu chỉ ở Hà Nội – nhóm nói thẳng điều này. Hà Nội là nơi chứng minh; năm 2 mở TP.HCM (SAM 375 phòng khám nhỏ ở hai thành phố); kiến trúc không phụ thuộc chuyên khoa để mở sang nội soi tiêu hóa, sản, răng hàm mặt.

## 9. [Kinh doanh] Số liệu dự báo và tủ thuốc đều là mô phỏng – sao tin được?
**Trả lời (Linh):** Môi trường là dữ liệu thật; vận hành là mô phỏng có hiệu chỉnh và được gắn nhãn rõ. Mô phỏng dùng để thiết kế thí nghiệm và biết giả định nào quan trọng nhất – nhờ đó nhóm phát hiện PM2.5 đã quan sát ít giá trị và thuốc hủy phụ thuộc cách mua. Hai Test Card sẽ đo đúng hai giả định đó trên dữ liệu thật trước khi chi tiền lớn.

## 10. [Kinh doanh] LTV/CAC 15,7 lần có quá lạc quan không? Nếu đối thủ lớn làm tương tự?
**Trả lời (Sơn):** Đúng là giả thuyết: churn 2%/tháng và CAC 3 triệu chưa đo. Nếu churn gấp đôi LTV/CAC vẫn >3; nếu CAC gấp ba vẫn hoàn vốn dưới 1 năm. Với đối thủ lớn: nhóm tập trung ngách TMH, thư viện thuật ngữ tiếng Việt, mô hình dự báo và quan hệ bác sĩ; cũng có thể hợp tác tích hợp thay vì cạnh tranh.
