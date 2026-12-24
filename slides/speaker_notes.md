# Kịch bản thuyết trình – ScopericFlo (4 người, ~10 phút)

| Người | Slide | Thời lượng gợi ý |
|---|---|---|
| Sơn | 1–3, 14–15 | 3 phút |
| Đức Anh | 4–6 (gồm demo) | 3 phút |
| Dương | 7, 12–13 | 2 phút |
| Linh | 8–11 | 2,5 phút |

## Slide 1 – Sơn

Xin chào thầy cô và các bạn. Chúng em là nhóm 4 với dự án ScopericFlo – trợ lý AI nội soi và tủ thuốc thông minh cho phòng khám Tai Mũi Họng nhỏ ở Hà Nội. Em là Sơn, trưởng nhóm; cùng trình bày hôm nay có Linh, Dương và Đức Anh. Trong 10 phút, nhóm sẽ đi qua vấn đề, giải pháp, bằng chứng dữ liệu, mô hình kinh doanh và đề nghị gọi vốn.
→ Chuyển: Hãy bắt đầu từ một buổi tối ở phòng khám của bác sĩ Minh.

## Slide 2 – Sơn

Bác sĩ Minh khám 30–45 lượt mỗi tối, khoảng 2/3 có nội soi. Sau mỗi ca, anh mất 3–5 phút chọn ảnh, gõ mô tả và in phiếu. Bệnh nhân tái khám thường làm mất phiếu cũ nên khó so sánh. Tủ thuốc ghi bằng sổ, Excel nên sai tồn kho, phát hiện thuốc cận hạn quá muộn, và đúng tuần ô nhiễm thì lại hết kháng sinh nhi. Đây là bốn nỗi đau nhóm rút ra từ nghiên cứu thị trường; con số 3–5 phút sẽ được kiểm chứng bằng Test Card.
→ Chuyển: Vì sao giải quyết bài toán này ngay bây giờ?

## Slide 3 – Sơn

Có hai lý do để làm ngay. Thứ nhất, Thông tư 26 năm 2025 yêu cầu các cơ sở khám chữa bệnh không phải bệnh viện kê đơn điện tử trước 1/1/2026 – phòng khám nhỏ buộc phải số hóa. Thứ hai, PM2.5 ở Hà Nội cao hơn 3 lần khuyến nghị WHO, khiến nhu cầu khám TMH biến động mạnh. Riêng Hà Nội và TP.HCM có 536 cơ sở TMH.
→ Chuyển: Em xin mời Đức Anh giới thiệu giải pháp.

## Slide 4 – Đức Anh

ScopericFlo có ba phân hệ khép kín quanh một lượt khám. Một: nhận ảnh từ máy nội soi của bất kỳ hãng nào qua thư mục theo dõi hoặc capture card, lọc ảnh mờ và gợi ý bản nháp mô tả theo thuật ngữ TMH; bác sĩ bấm duyệt một lần. Hai: kê đơn trừ kho theo lô hết hạn trước, cảnh báo trùng hoạt chất và cận hạn. Ba: dự báo lượt khám và nhu cầu thuốc 7 ngày tới. Nguyên tắc xuyên suốt: AI chỉ là bản nháp, bác sĩ là người quyết định – vì vậy giai đoạn 1 không phải xin giấy phép trang thiết bị y tế.
→ Chuyển: Xin mời xem demo.

## Slide 5 – Đức Anh

[Chuyển sang web demo: run_demo.bat] Tab 1: chọn bệnh nhân BN-0009 – ảnh bị làm mờ giả lập được gắn 'đề nghị bỏ'; chọn ảnh rõ, tick hai cụm từ, bác sĩ duyệt. Kéo xuống: so sánh mũi trái tháng 7 và tháng 10/2024. Tab 2: thêm Augmentin vào đơn có Klamentin → cảnh báo trùng hoạt chất; xác nhận đơn → kho trừ theo lô gần hạn nhất. Tab 3: cuối tuần dự báo đông hơn, bảng gợi ý nhập thuốc. Nếu mất mạng, dùng ảnh trên slide.
→ Chuyển: Những con số đằng sau demo này đến từ đâu?

## Slide 6 – Đức Anh

Vì chưa có dữ liệu vận hành thật, nhóm mô phỏng một phòng khám 2 ghế trên 4 năm dữ liệu PM2.5 thật. Dự báo theo lịch giảm 26,4% sai số so với cách lấy số tuần trước và chỉ cách giới hạn lý thuyết 4,8%. Phát hiện quan trọng: PM2.5 đã quan sát gần như không giúp thêm, nên nhóm không hứa 'AI dự báo dịch'. Ở tủ thuốc, FEFO + dự báo giảm 21,5% vốn nằm trong tủ. Mặt trái, nhóm nói thẳng: số ngày thiếu ít nhất một mã thuốc tăng từ 2,2 lên 5,9 ngày mỗi năm, nên tổng chi phí không khác biệt. So công bằng ở cùng mức phục vụ thì tồn kho thấp hơn 3,5–8,7%. Tất cả là số mô phỏng, sẽ thay bằng dữ liệu pilot.
→ Chuyển: Dương sẽ trình bày cách nhóm đo lường và kiểm chứng.

## Slide 7 – Dương

OMTM của nhóm là số phiếu nội soi được bác sĩ duyệt mỗi tuần trên mỗi phòng khám – nó đo việc dùng thật, dẫn tới thời gian tiết kiệm và giữ chân. Một phòng khám được coi là kích hoạt khi có ít nhất 10 phiếu duyệt trong 7 ngày đầu. Vì có ít phòng khám, A/B test được làm ở cấp bệnh nhân: tin nhắc tái khám qua Zalo kèm ảnh trước–sau, cần 392 bệnh nhân mỗi nhóm, khoảng 5–7 tuần với 2–3 phòng khám. Hai giả định rủi ro nhất – thời gian tiết kiệm và thuốc hủy – được kiểm chứng bằng Test Card Concierge và Wizard of Oz trước khi xây thêm tính năng.
→ Chuyển: Linh sẽ nói về thị trường.

## Slide 8 – Linh

Nhóm tính thị trường từ dưới lên. TAM là toàn bộ cơ sở TMH ở Hà Nội và TP.HCM nhân giá gói Nâng cao. SAM là các phòng khám nhỏ 1–3 ghế: 375 cơ sở, khoảng 4,91 tỷ đồng mỗi năm. Mục tiêu năm 3 là 100 phòng khám. Điều nhóm muốn nói thẳng: riêng Hà Nội chỉ khoảng 192 phòng khám nhỏ – quá nhỏ để nuôi một đội sản phẩm, nên Hà Nội là nơi chứng minh, còn tăng trưởng đến từ TP.HCM và các chuyên khoa có nội soi khác.
→ Chuyển: Ai đang giải bài toán này?

## Slide 9 – Linh

Đối thủ lớn nhất không phải một công ty mà là thói quen: sổ sách, Excel và Zalo – gần như miễn phí. Phần mềm phòng khám như FPT.eClinic, Nanosoft, VNPT Home&Clinic mạnh về quản lý tổng thể nhưng không chuyên nội soi TMH và không dự báo tồn kho theo môi trường. Phần mềm kèm máy nội soi chỉ chụp, in và gắn với một hãng. ScopericFlo là lớp chuyên biệt cho nội soi và tủ thuốc, chạy được độc lập hoặc bên cạnh phần mềm sẵn có. Lợi thế phòng thủ: thư viện thuật ngữ TMH tiếng Việt, mô hình dự báo và quan hệ trực tiếp với bác sĩ.
→ Chuyển: Vậy nhóm kiếm tiền thế nào?

## Slide 10 – Linh

ScopericFlo bán thuê bao tháng theo phòng khám: gói Cơ bản cho phân hệ nội soi, gói Nâng cao thêm tủ thuốc, dự báo và nhắc tái khám. Nhóm định giá theo giá trị: thời gian bác sĩ tiết kiệm – khoảng 2,5 phút mỗi ca nội soi – cộng vốn tồn kho giải phóng tương đương khoảng 7,6 triệu đồng mỗi tháng; giá gói Nâng cao chỉ bằng 19,7% giá trị đó. Unit economics: LTV/CAC 15,7 lần, hoàn vốn CAC 3,2 tháng – đây là giả thuyết, sẽ đo trong pilot.
→ Chuyển: Nhóm sẽ đưa sản phẩm ra thị trường theo từng bước.

## Slide 11 – Linh

Nhóm triển khai theo giai đoạn, mỗi giai đoạn có tiêu chí nghiệm thu. Hai tháng đầu là khám phá: phỏng vấn 10–15 bác sĩ và chạy hai Test Card. Tháng 3–6 pilot miễn phí với 2–3 phòng khám, đạt khi ≥70% phòng khám kích hoạt. Nửa sau năm 1 ra mắt Hà Nội với mục tiêu 15 phòng khám trả phí, năm 2–3 mở rộng TP.HCM. Kênh chính là bán trực tiếp vào buổi tối khi bác sĩ có mặt, hợp tác với đại lý máy nội soi và giới thiệu giữa các bác sĩ.
→ Chuyển: Xin mời Dương trình bày kế hoạch tài chính.

## Slide 12 – Dương

Mô hình tài chính tính theo tháng với ba kịch bản. Kịch bản cơ sở: 15 – 50 – 100 phòng khám cuối năm 1, 2, 3; doanh thu năm 3 khoảng 1.145 triệu đồng; biên gộp trên 80%. Nhóm nói thẳng: EBITDA âm cả ba năm ở kịch bản cơ sở, hòa vốn dòng tiền hằng tháng ở tháng 35; năm 2 lỗ nhiều nhất vì tuyển toàn thời gian và chi phí công bố trang thiết bị y tế. Kịch bản lạc quan có lãi năm 3. Đây là lý do khoản vốn được giải ngân theo cột mốc.
→ Chuyển: Ai sẽ làm những việc này?

## Slide 13 – Dương

Đội ngũ gồm bốn người theo mô hình chữ T: Sơn phụ trách sản phẩm, dữ liệu và tài chính; Linh phụ trách thị trường và vận hành; em phụ trách sản phẩm và trải nghiệm; Đức Anh phụ trách AI. Nhóm đang mời một bác sĩ TMH làm cố vấn chuyên môn để duyệt phác đồ và thư viện thuật ngữ. Nhóm làm việc theo Team Agreement với định nghĩa hoàn thành rõ ràng.
→ Chuyển: Xin mời Sơn trình bày đề nghị gọi vốn.

## Slide 14 – Sơn

Nhóm đề nghị 1,5 tỷ đồng vốn pre-seed cho 18 tháng – bằng thâm hụt tiền mặt lớn nhất của kịch bản cơ sở (1,17 tỷ) cộng 20% dự phòng. Vốn dùng 40% cho sản phẩm và AI, 25% cho pilot và bán hàng, phần còn lại cho tuân thủ, vận hành và dự phòng, giải ngân theo cột mốc pilot. Sau 18 tháng nhà đầu tư có số liệu thật thay mô phỏng, những phòng khám trả phí đầu tiên và hồ sơ pháp lý cho giai đoạn 2.
→ Chuyển: Cảm ơn và mời câu hỏi.

## Slide 15 – Sơn (điều phối Q&A)

Cảm ơn thầy cô và các bạn đã lắng nghe. Nhóm xin nhận câu hỏi. Phân công trả lời: pháp lý & tài chính – Sơn; thị trường, giá, đối thủ – Linh; sản phẩm, đo lường, dữ liệu bệnh nhân – Dương; AI, độ chính xác, kết nối máy – Đức Anh. Bộ 10 câu hỏi chuẩn bị sẵn ở QA_10_cau.md.
