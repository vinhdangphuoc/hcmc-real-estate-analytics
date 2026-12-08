# Phân tích khám phá dữ liệu bất động sản TP.HCM

## Dữ liệu và phạm vi phân tích

Dữ liệu đầu vào gồm 29,572 tin từ CafeLand, Guland, NhaDat24h, 31 biến. Sau lọc phạm vi và URL trùng, cleaned giữ 29,567 tin; mẫu mở rộng gồm 24,069 tin. Giá sử dụng là giá rao.

Mẫu có tín hiệu bán từ tiêu đề/URL gồm 17,867 tin. Mẫu mở rộng bổ sung 6,202 tin chưa rõ giao dịch nhưng khớp URL trong tệp listing cùng nguồn. Tệp listing thiếu trang danh mục của từng tin. Hai tầng bằng chứng được lưu trong `sale_sample_tier` ở tập ứng viên và trong bảng audit.

Có 816 tin thiếu giá (2,76%); không điền giá để tạo target huấn luyện.

<details><summary>Chọn mẫu và độ phủ thông tin theo nguồn</summary>

## Độ nhạy theo cách chọn mẫu

Giá tính bằng tỷ đồng và đơn giá tính bằng triệu đồng/m².

| Nguồn | Loại hình | n tín hiệu bán | n mở rộng | Giá tín hiệu bán | Giá mở rộng | Đơn giá tín hiệu bán | Đơn giá mở rộng |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| CafeLand | Căn hộ | 679 | 978 | 3,55 | 3,37 | 53,09 | 52,90 |
| CafeLand | Nhà thấp tầng | 4,156 | 5,041 | 9,53 | 9,69 | 127,50 | 130,18 |
| CafeLand | Đất ở | 1,012 | 1,226 | 4,70 | 4,20 | 23,58 | 18,54 |
| Guland | Căn hộ | 63 | 95 | 4,00 | 3,65 | 54,89 | 54,89 |
| Guland | Nhà thấp tầng | 3,223 | 7,445 | 9,29 | 8,60 | 121,82 | 125,00 |
| Guland | Đất ở | 1,116 | 1,666 | 3,60 | 3,30 | 17,37 | 16,26 |
| NhaDat24h | Căn hộ | 838 | 838 | 2,30 | 2,30 | 44,85 | 44,85 |
| NhaDat24h | Nhà thấp tầng | 6,518 | 6,518 | 8,80 | 8,80 | 145,83 | 145,83 |
| NhaDat24h | Đất ở | 262 | 262 | 5,50 | 5,50 | 46,88 | 46,88 |

## Chất lượng thông tin và đặc trưng thiếu

Cleaned giữ giá trị phòng ngủ/phòng tắm còn thiếu. Hai cờ bedrooms_missing và bathrooms_missing được tạo trước khi điền: True = thiếu thông tin, False = có giá trị, NA = ngoài phạm vi đánh giá số phòng theo loại hình. Pipeline chỉ học median từ train sau khi chia cụm. EDA lưu số ô thiếu trước khi mô hình hóa.

| Nguồn | Loại hình | Biến | Số tin áp dụng | Thiếu trước điền | Thiếu (%) |
| --- | --- | --- | ---: | ---: | ---: |
| CafeLand | Căn hộ | bedrooms | 978 | 242 | 24,74 |
| CafeLand | Căn hộ | bathrooms | 978 | 390 | 39,88 |
| CafeLand | Nhà thấp tầng | bedrooms | 5,041 | 2,299 | 45,61 |
| CafeLand | Nhà thấp tầng | bathrooms | 5,041 | 2,709 | 53,74 |
| CafeLand | Đất ở | bedrooms | 0 | 0 | Không áp dụng |
| CafeLand | Đất ở | bathrooms | 0 | 0 | Không áp dụng |
| Guland | Căn hộ | bedrooms | 95 | 5 | 5,26 |
| Guland | Căn hộ | bathrooms | 95 | 10 | 10,53 |
| Guland | Nhà thấp tầng | bedrooms | 7,445 | 3,395 | 45,60 |
| Guland | Nhà thấp tầng | bathrooms | 7,445 | 4,718 | 63,37 |
| Guland | Đất ở | bedrooms | 0 | 0 | Không áp dụng |
| Guland | Đất ở | bathrooms | 0 | 0 | Không áp dụng |
| NhaDat24h | Căn hộ | bedrooms | 838 | 19 | 2,27 |
| NhaDat24h | Căn hộ | bathrooms | 838 | 54 | 6,44 |
| NhaDat24h | Nhà thấp tầng | bedrooms | 6,518 | 975 | 14,96 |
| NhaDat24h | Nhà thấp tầng | bathrooms | 6,518 | 1,493 | 22,91 |
| NhaDat24h | Đất ở | bedrooms | 0 | 0 | Không áp dụng |
| NhaDat24h | Đất ở | bathrooms | 0 | 0 | Không áp dụng |

Bảng mô tả độ phủ theo nguồn và loại hình. Thiếu thông tin không tự chứng minh MCAR/MAR/MNAR.

</details>

## Biểu đồ tương tác và độ phủ địa bàn

Trong mẫu phân tích giá, 968/1,911 tin căn hộ có địa bàn dùng so sánh (thiếu 49,3%); 9 địa bàn đạt tối thiểu 30 tin và được vẽ. Kết quả chỉ đại diện các tin có địa bàn đủ mẫu.

Ngưỡng tối thiểu 30 tin/địa bàn được giữ nhất quán giữa các loại hình; kết quả chỉ đại diện các tin đủ điều kiện. Không điền quận/huyện từ tên phường.

## Các kết quả chính và giới hạn

**Chọn mẫu làm thay đổi cơ cấu giá.** Mẫu tín hiệu bán có 17,867 tin. Mẫu mở rộng có 24,069 tin, gồm 6,202 tin chỉ khớp listing (25,8%). Trong các nhóm đủ mẫu ở cả hai cách chọn, CafeLand · Đất ở có dịch chuyển trung vị giá tổng lớn nhất theo trị tuyệt đối (-10,6%, từ 4,70 thành 4,20 tỷ đồng). Đối chiếu độ nhạy của giá tổng và đơn giá theo nguồn và loại hình. Khớp listing xác nhận dấu vết thu thập.

**Vị trí có phân tầng giá.** Quận 1: 22,40 tỷ (n=464); Quận 10: 14,80 tỷ (n=475). So giá trong cùng loại hình, địa bàn và khoảng diện tích. Độ phủ địa bàn khác nhau theo nguồn.

**Quan hệ giữa giá và diện tích theo loại hình.** Nhà thấp tầng: Spearman 0,57; Đất ở: Spearman 0,08; Căn hộ: Spearman 0.72. Giữ loại hình cùng log diện tích và đánh giá riêng từng phân khúc.

**Độ nhạy của giá trung bình với phần đuôi.** Trung bình 17,21 tỷ, trung vị 7,80 tỷ. Căn hộ: tạm bỏ IQR làm trung bình giảm 40,5%; Nhà thấp tầng: tạm bỏ IQR làm trung bình giảm 46,5%; Đất ở: tạm bỏ IQR làm trung bình giảm 74,0%. Dùng trung vị để mô tả. Thử log-target và đánh giá MAE/RMSE theo khoảng giá.

**So sánh giá tổng và đơn giá theo nguồn.** Nhà thấp tầng: giá tổng CafeLand so với Guland +12,7%, đơn giá +4,1%. 51,2% căn hộ đến từ CafeLand. So sánh giá trên mẫu tương đồng và đọc trung vị cùng số mẫu, IQR. Đánh giá sai số riêng từng nguồn.

**Vai trò của số phòng và tầng.** Spearman phòng ngủ–phòng tắm 0,84; VIF cao nhất 6,58 trên 8,755 nhà. VIF phòng tắm sau khi tạm bỏ cờ là 5.83. Kiểm tra tương quan, VIF và sai số trước khi quyết định bộ đặc trưng.

**Độ phủ phân khúc giá cao.** CafeLand: 1,003/7,245 tin trên 36 tỷ; Guland: 466/9,206 tin trên 36 tỷ; NhaDat24h: 486/7,618 tin trên 36 tỷ. Đọc sai số theo khoảng giá và số mẫu từng nguồn. Bảng độ phủ đối chiếu tỷ trọng giá rao và độ phủ địa bàn.

## Chuẩn bị mô hình

Phường cần rà được để thiếu trong tập ứng viên. Bảng cleaned giữ giá trị chuẩn hóa để đối chiếu. Bằng chứng rà theo URL nằm trong cột `listing_review_evidence` của bảng audit.

Bốn biến bổ sung vào cleaned gồm property_family, log_area_m2, bedrooms_missing và bathrooms_missing. Nhà mặt tiền thuộc nhóm Nhà thấp tầng trong phân tích, còn nhãn gốc `property_type_group` của bước chuẩn hóa được giữ nguyên. Notebook notebooks/03_modeling.ipynb dùng 24,069 ứng viên từ các nguồn cùng chuẩn hóa. Bảng audit ghi nhận các điều kiện chọn mẫu và khóa cụm. Đơn giá tính từ giá rao nằm ngoài danh sách đặc trưng.


## Rà giá và phạm vi giao dịch

Số tin trước và sau mỗi quy tắc giá được ghi trong [`eda_price_audit_summary`](tables/cleaning_details.xlsx). Các tin từ 1 đến 5 tỷ/m² vẫn theo các điều kiện hiện có. Xem bảng rà đơn giá và độ phủ tiền thuê trong [`eda_unit_price_review`](tables/cleaning_details.xlsx) và [`eda_rent_coverage`](tables/cleaning_details.xlsx). Khôi phục địa bàn cho 1,404 tin có bằng chứng nhất quán. Giá trong nguồn được giữ để đối chiếu. Bảng audit có lý do và số tiền đọc từ tiêu đề khi phát hiện xung đột.

Khôi phục quận/huyện có dấu hiệu địa chỉ nhất quán cho 1,404 tin trong mẫu EDA. Tập ứng viên lưu riêng địa bàn gốc và địa bàn bổ sung, cùng dấu hiệu mặt tiền, hẻm, góc và bề ngang từ văn bản.

## Độ phủ của phân khúc giá cao

Trong mẫu có tín hiệu bán, **1,517/17,867 tin** (8,5%) có giá trên 36 tỷ và chiếm **50,0% tổng giá rao**. Đây là cơ cấu của mẫu EDA ba nguồn. Khi chấm mô hình, báo riêng MAE hai khoảng giá và đọc sai số theo nguồn, loại hình và độ đầy đủ địa bàn.

Bảng chi tiết: [`high_price_coverage`](tables/eda_details.xlsx).

## So sánh ba nguồn trên cùng tầng tín hiệu bán

Xem số mẫu, trung vị và Q1–Q3 theo nguồn và loại hình trong [`eda_source_comparison`](tables/eda_details.xlsx). Xem diễn tiến bộ lọc và các cờ giá trong [`eda_filter_flow`](tables/cleaning_details.xlsx) và [`eda_price_audit_summary`](tables/cleaning_details.xlsx).

## Văn bản gần giống

Có 3,769 cặp qua bộ lọc, 3,315 cặp nằm ở hai cụm cũ khác nhau. Xem bảng [eda_text_pairs.csv](tables/eda_text_pairs.csv). Cặp gần giống là tín hiệu để chia tập theo cụm.
