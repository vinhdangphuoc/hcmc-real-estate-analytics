# Rà chất lượng tin đăng

Tập dữ liệu có 24.298 ứng viên, trong đó 6.206 tin chỉ khớp URL với danh sách nguồn. Khớp URL chứng minh tin từng có mặt trong danh sách thu thập. Cần tín hiệu bổ sung để xác định loại giao dịch.

- **Mẫu kiểm tra.** Chọn 120 tin theo nguồn, 60 CafeLand và 60 Guland. Nhà Đất 24h không có ứng viên ở nhóm chỉ khớp listing. Quy tắc tìm thấy dấu hiệu bán trong mô tả của 494/1.401 tin CafeLand và 1.630/4.805 tin Guland. Trên mẫu 120 tin, 36 có dấu hiệu bán theo quy tắc. Đây là tín hiệu rà soát, không phải tỷ lệ tin bán đã xác nhận.
- **Phạm vi.** Một tin có thể nói rõ là bán nhưng mức giá thuộc cả dãy, cả dự án hoặc giao dịch cổ phần. Danh sách rà giữ cờ phạm vi riêng với cờ loại giao dịch. Mốc 36 tỷ dùng để phân tích sai số. Dữ liệu rao giá cao vẫn có thể hợp lệ.
- **Ô trống.** Chỉ đề xuất diện tích khi có nhãn rõ kèm đơn vị và các con số diện tích trong mô tả nhất quán. Chỉ đề xuất giá khi có cụm “giá bán”, một mức giá và không có dấu hiệu đặt cọc, trả trước, giá khoảng hay giá theo đơn vị. Giá và diện tích cần khớp cùng tài sản trước khi chấp nhận.
- **Ưu tiên rà.** Dùng dự đoán ngoài fold trên tập phát triển để lấy 60 tin sai số tuyệt đối lớn, 40 tin sai số tương đối lớn chưa trùng nhóm trước và 20 tin ngẫu nhiên từ phần còn lại. Danh sách cũng có các cụm nghi trùng lệch giá hoặc diện tích. Các ngưỡng ở đây dùng để ưu tiên rà bản ghi gốc.

[Danh sách rà hợp nhất](tables/data_quality_review.csv) có ID, tín hiệu, giá trị gợi ý và các ô ghi kết luận. Mở dữ liệu sạch theo ID để thấy ngữ cảnh đầy đủ. Nhận xét đã điền dựa trên nội dung lưu sẵn trong snapshot.

## Cơ hội bổ sung đặc trưng

Trong tập ứng viên, trường `text_width_m` có dữ liệu ở 3.124/24.298 tin. CafeLand thiếu phường ở 2.220/7.299 tin. Ưu tiên đối chiếu địa chỉ của nguồn này. Khi thử trích từ mô tả, ghi riêng chiều rộng đường hoặc hẻm và chiều ngang lô đất. Tên đường cần ngữ cảnh địa chỉ tài sản để phân biệt với đường lân cận. Với nhà, tách diện tích đất khỏi diện tích sử dụng nếu có căn cứ. Với căn hộ, ưu tiên tên dự án hoặc tòa nhà. Những tín hiệu này cần mẫu xác minh trước khi đưa vào mô hình.

Với ví dụ lô đất Trường Thạnh được cung cấp, 58,2 m² theo dòng diện tích và 4 × 14,2 m theo kích thước là hai thông tin riêng. Chênh lệch 1,4 m² là lý do để rà, không đủ để tự đổi diện tích. Quy tắc thử nghiệm chỉ nhận diện tích có đơn vị rõ ở cạnh số, nên trường hợp thiếu đơn vị cần người rà xác nhận.

Quét 29.567 tin sạch cho ra 795 đề xuất diện tích còn trống và 24 đề xuất giá còn trống. Ngoài ra, mô tả của 674 tin có diện tích đất gắn nhãn rõ, 313 tin có diện tích sử dụng gắn nhãn rõ và 37 tin có cả hai. Có 3.634 tin mang cụm mô tả tiếp cận đường hoặc hẻm theo quy tắc. Các con số này đo tín hiệu trích từ văn bản. Chưa đo được độ chính xác trên toàn bộ mẫu.

Đối chiếu thủ công các trường hợp tiêu biểu cho thấy có tin chỉ khớp listing nhưng mô tả tách rõ giá bán và giá thuê, tin có diện tích mâu thuẫn và tin chuyển nhượng cổ phần. Mọi đề xuất sửa, bổ sung hoặc cách ly được lưu riêng để có thể rà lại mà không ghi đè dữ liệu huấn luyện đang dùng.

## So sánh trên cùng năm fold

Cùng cấu hình Boosting có tiền thuê và TF-IDF. Các ô dự đoán ngoài fold được gộp trước khi tính chỉ số. Cả hai phương án được chấm trên cùng các tin có tín hiệu bán trong phần validation.

| Tập huấn luyện | Tin validation | MAE (tỷ) | MedAE (tỷ) | R² |
|---|---:|---:|---:|---:|
| Mở rộng | 14.519 | 5,973 | 1,300 | 0,583 |
| Có tín hiệu bán từ tiêu đề hoặc URL | 14.519 | 6,089 | 1,338 | 0,568 |

MAE thấp hơn với mẫu mở rộng. Phép thử chỉ dùng tập phát triển. Danh sách rà có 1.480 tin duy nhất, gồm 12 tin đã được ghi nhận xét từ nội dung lưu sẵn.
