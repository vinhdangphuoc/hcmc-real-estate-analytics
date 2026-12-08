# Rà chất lượng tin đăng

Tập dữ liệu có 24.069 ứng viên, trong đó 6.202 tin chỉ khớp URL với danh sách nguồn. Khớp URL chứng minh tin từng có mặt trong danh sách thu thập. Cần tín hiệu bổ sung để xác định loại giao dịch.

- **Mẫu kiểm tra.** Chọn 120 tin theo nguồn, 60 CafeLand và 60 Guland. Nhà Đất 24h không có ứng viên ở nhóm chỉ khớp listing. Quy tắc tìm thấy dấu hiệu bán trong mô tả của 492/1.398 tin CafeLand và 1.630/4.804 tin Guland. Trên mẫu 120 tin, 38 có dấu hiệu bán theo quy tắc. Đây là tín hiệu rà soát, không phải tỷ lệ tin bán đã xác nhận.
- **Phạm vi.** Một tin có thể nói rõ là bán nhưng mức giá thuộc cả dãy, cả dự án hoặc giao dịch cổ phần. Danh sách rà giữ cờ phạm vi riêng với cờ loại giao dịch. Mốc 36 tỷ dùng để phân tích sai số. Dữ liệu rao giá cao vẫn có thể hợp lệ.
- **Ô trống.** Chỉ đề xuất diện tích khi có nhãn rõ kèm đơn vị và các con số diện tích trong mô tả nhất quán. Chỉ đề xuất giá khi có cụm “giá bán”, một mức giá và không có dấu hiệu đặt cọc, trả trước, giá khoảng hay giá theo đơn vị. Giá và diện tích cần khớp cùng tài sản trước khi chấp nhận.
- **Ưu tiên rà.** Dùng dự đoán ngoài fold trên tập phát triển để lấy 60 tin sai số tuyệt đối lớn, 40 tin sai số tương đối lớn chưa trùng nhóm trước và 20 tin ngẫu nhiên từ phần còn lại. Danh sách cũng có các cụm nghi trùng lệch giá hoặc diện tích. Các ngưỡng ở đây dùng để ưu tiên rà bản ghi gốc.

[Danh sách rà hợp nhất](tables/data_quality_review.csv) có ID, tín hiệu, giá trị gợi ý và các ô ghi kết luận. Mở dữ liệu sạch theo ID để thấy ngữ cảnh đầy đủ. Nhận xét đã điền dựa trên nội dung lưu sẵn trong snapshot.

## Cơ hội bổ sung đặc trưng

Trong tập ứng viên, trường `text_width_m` có dữ liệu ở 3.086/24.069 tin. CafeLand thiếu phường ở 2.216/7.245 tin. Ưu tiên đối chiếu địa chỉ của nguồn này. Khi thử trích từ mô tả, ghi riêng chiều rộng đường hoặc hẻm và chiều ngang lô đất. Tên đường cần ngữ cảnh địa chỉ tài sản để phân biệt với đường lân cận. Với nhà, tách diện tích đất khỏi diện tích sử dụng nếu có căn cứ. Với căn hộ, ưu tiên tên dự án hoặc tòa nhà. Những tín hiệu này cần mẫu xác minh trước khi đưa vào mô hình.

Ở ví dụ lô đất Trường Thạnh, 58,2 m² theo dòng diện tích và 4 × 14,2 m theo kích thước là hai thông tin riêng. Chênh lệch 1,4 m² là lý do để rà, không đủ để tự đổi diện tích. Quy tắc thử nghiệm chỉ nhận diện tích có đơn vị rõ ở cạnh số, nên trường hợp thiếu đơn vị cần người rà xác nhận.

Quét 29.567 tin sạch cho ra 795 đề xuất diện tích còn trống và 24 đề xuất giá còn trống. Ngoài ra, mô tả của 674 tin có diện tích đất gắn nhãn rõ, 313 tin có diện tích sử dụng gắn nhãn rõ và 37 tin có cả hai. Có 3.634 tin mang cụm mô tả tiếp cận đường hoặc hẻm theo quy tắc. Các con số này đo tín hiệu trích từ văn bản. Chưa đo được độ chính xác trên toàn bộ mẫu.

Đối chiếu thủ công các trường hợp tiêu biểu cho thấy có tin chỉ khớp listing nhưng mô tả tách rõ giá bán và giá thuê, tin có diện tích mâu thuẫn và tin chuyển nhượng cổ phần. Mọi đề xuất sửa, bổ sung hoặc cách ly được lưu riêng để có thể rà lại mà không ghi đè dữ liệu huấn luyện đang dùng.

## Kiểm tra nhãn giá và diện tích

Rà phần đuôi đơn giá của tập ứng viên cho thấy một nhóm tin có giá hoặc diện tích lệch theo bậc thập phân so với chính nội dung tin. Ví dụ, `CafeLand-006029` ghi 637 m² trong khi tiêu đề ghi 63,7 m²; `NhaDat24h-006980` ghi 470 tỷ trong khi tiêu đề ghi “giá 4,7 tỷ”; `NhaDat24h-008241` ghi 198 triệu cho 40 m² ở Gò Vấp, tức 4,95 triệu/m², đúng bằng con số “4.95 tỷ” trong tiêu đề. Ô diện tích và ô giá trong CSV nguồn đã mang các giá trị này, nên lỗi phát sinh từ tin đăng, không phải từ bước chuẩn hóa. Nhà Đất 24h còn có 15 tin quảng cáo găng tay, giày bảo hộ đăng ở chuyên mục nhà đất.

`src/preprocessing/label_checks.py` gắn năm loại cờ. Notebook làm sạch cách ly tin có ít nhất một cờ khỏi tập ứng viên, giữ nguyên dữ liệu nguồn và dữ liệu sạch, và ghi cờ vào `audit_flags` của [bảng audit](tables/eda_audit_flags.csv.gz).

| Cờ | Điều kiện | CafeLand | Guland | Nhà Đất 24h |
|---|---|---:|---:|---:|
| `non_property_product` | Tiêu đề là sản phẩm bảo hộ lao động | 0 | 0 | 15 |
| `price_title_decimal_shift` | Giá lệch 10 hoặc 100 lần (±4%) so với một giá tổng duy nhất đứng sau “giá/chỉ/chốt” trong tiêu đề | 1 | 0 | 5 |
| `area_title_decimal_shift` | Diện tích lệch 10 hoặc 100 lần so với một diện tích duy nhất trong tiêu đề (“63,7m2”, “DT: 95,6”) | 24 | 1 | 0 |
| `unit_price_matches_text_total` | Đơn giá dưới 30 triệu/m² và trùng (±1,5%) một giá “X tỷ” trong tiêu đề/mô tả; bỏ diện tích 900–1.100 m² vì khi đó hai con số trùng theo định nghĩa | 1 | 0 | 57 |
| `unit_price_implausible_family` | Căn hộ ngoài 10–1.000 triệu/m²; nhà thấp tầng ở quận nội đô dưới 15 triệu/m² | 33 | 3 | 159 |
| **Ít nhất một cờ** | | **54** | **3** | **180** |

Số liệu tính trên 24.331 tin trong phạm vi trước bước rà giá (sheet `eda_label_checks` của [cleaning_details.xlsx](tables/cleaning_details.xlsx)). Sau các quy tắc rà giá sẵn có, tập ứng viên giảm từ 24.298 xuống 24.069 tin (−229: CafeLand −54, Guland −3, Nhà Đất 24h −172), trong đó 225 tin có tín hiệu bán từ tiêu đề/URL. Khoảng đơn giá là ngưỡng thận trọng cho TP.HCM, không phải mức giá thị trường; tin nhà ở huyện ngoại thành và đất ở không bị áp ngưỡng dưới. Các quy tắc dựa trên bằng chứng trong tin, nên chúng không bắt được tin có giá sai mà nội dung không nêu con số nào để đối chiếu.

Cụm chia tập được tạo trước bước cách ly. Vì vậy tin bị cách ly chỉ rời khỏi phía train hoặc holdout của chính nó, các tin khác giữ nguyên phía. Holdout giảm từ 3.573 xuống 3.528 tin. Bảng đối chiếu mức ảnh hưởng lên chỉ số mô hình nằm trong [kiểm tra tái lập](reproducibility.md).

## So sánh trên cùng năm fold

Cùng cấu hình Boosting có tiền thuê và TF-IDF. Các ô dự đoán ngoài fold được gộp trước khi tính chỉ số. Cả hai phương án được chấm trên cùng các tin có tín hiệu bán trong phần validation.

| Tập huấn luyện | Tin validation | MAE (tỷ) | MedAE (tỷ) | R² |
|---|---:|---:|---:|---:|
| Mở rộng | 14.339 | 5,827 | 1,262 | 0,616 |
| Có tín hiệu bán từ tiêu đề hoặc URL | 14.339 | 5,949 | 1,280 | 0,582 |

MAE thấp hơn với mẫu mở rộng. Phép thử chỉ dùng tập phát triển. Danh sách rà có 1.485 tin duy nhất, gồm 12 tin đã được ghi nhận xét từ nội dung lưu sẵn. Mẫu 120 tin listing được rút lại theo seed mỗi lần chạy, nên khi tập ứng viên đổi, một số tin đã có nhận xét có thể không được rút lại. Notebook 03 giữ các tin này với cột `prior_review = True` (4 tin ở lần chạy này) để nhận xét thủ công không bị mất.
