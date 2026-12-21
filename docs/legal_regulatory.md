# Pháp lý & chiến lược sản phẩm 2 giai đoạn (SaMD)

## 1. Khung pháp lý áp dụng
| Văn bản | Nội dung liên quan | Trạng thái |
|---|---|---|
| NĐ 98/2021/NĐ-CP (S09), sửa đổi bởi NĐ 07/2023/NĐ-CP (S10) | Phần mềm đáp ứng định nghĩa trang thiết bị y tế (TTBYT) được quản lý như TTBYT; phân loại A–D theo rủi ro; **A, B: công bố tiêu chuẩn áp dụng**; C, D: đăng ký lưu hành | đã xác minh khung; **cần đọc kỹ điều khoản về phần mềm và văn bản sửa đổi mới nhất** |
| Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 (S07), hiệu lực 01/01/2026 | Quyền biết, đồng ý/rút lại, truy cập, xóa; cấm mua bán dữ liệu cá nhân; dữ liệu sức khỏe là dữ liệu nhạy cảm | đã xác minh |
| NĐ 356/2025/NĐ-CP (S08) | Hướng dẫn thi hành Luật 91/2025 | đã xác minh |
| Quy định hồ sơ bệnh án điện tử, Luật KB-CB 2023 | Liên quan khi lưu ảnh/phiếu lâu dài | **cần tra cứu ở Phase 6** |

## 2. Chiến lược 2 giai đoạn (đã chốt)
| | Giai đoạn 1 – Go-to-market | Giai đoạn 2 – Mở rộng |
|---|---|---|
| Tính năng | Lọc ảnh mờ (kỹ thuật), tự điền vùng khám, template phiếu + thư viện thuật ngữ, so sánh ảnh tái khám, tủ thuốc FEFO, dự báo tồn kho theo AQI, nhắc tái khám Zalo OA | Khoanh vùng bất thường (Grad-CAM), gợi ý tình trạng tham khảo |
| Định vị | Phần mềm quản lý vận hành – **không đưa ra thông tin hỗ trợ chẩn đoán** | Phần mềm hỗ trợ tham khảo lâm sàng → **có thể là TTBYT** |
| Thủ tục | Không cần giấy phép TTBYT (cần xác nhận với chuyên gia pháp lý) | Phân loại rủi ro; nếu A/B: công bố tiêu chuẩn áp dụng; đánh giá lâm sàng |
| Kế hoạch tài chính | – | Hạch toán chi phí và thời gian công bố (ước tính sẽ đưa vào Phase 6, ghi là giả định) |

## 3. Kiến trúc tách PII
- Ảnh nội soi lưu với `patient_pseudo_id`; bảng định danh (tên, SĐT) lưu tách, mã hóa, chỉ phòng khám giữ khóa.
- Mô hình AI chỉ nhận ảnh đã bỏ metadata (EXIF, tên file chứa mã bệnh nhân).
- Nhật ký truy cập; xóa theo yêu cầu chủ thể dữ liệu.
