# Mô hình dự đoán giá rao TP.HCM

Cấu hình chọn theo validation: **Boosting · tiền thuê và TF-IDF**.

MAE CV chính ở tầng ≤36 tỷ: **2,473 tỷ đồng**. MAE CV toàn fold: 5,973 tỷ đồng. Mốc trung vị CV: 12,878 tỷ đồng. Ngưỡng một sai số chuẩn: 2,501 tỷ. CV được dùng để chọn biến thể trên các cấu hình cố định.

| Mô hình | CV MAE (tỷ đồng) | CV MAE ≤36 (tỷ đồng) | Sai số chuẩn MAE ≤36 | CV RMSE (tỷ đồng) | Số vòng |
| --- | --- | --- | --- | --- | --- |
| Boosting · tiền thuê và TF-IDF | 5,973 | 2,473 | 0,028 | 27,921 | 220,000 |
| Ridge · có tiền thuê | 7,989 | 3,225 | 0,035 | 35,373 | — |
| Lasso · có tiền thuê | 8,075 | 3,295 | 0,043 | 35,547 | — |
| Mốc trung vị | 12,878 | 5,470 | 0,031 | 44,350 | — |

| Họ mô hình | Bỏ thuê · MAE | Có thuê · MAE | Bỏ thuê · MAE ≤36 | Có thuê · MAE ≤36 | Biến thể đối chiếu prior | Có prior · MAE | Bỏ prior · MAE |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Ridge | 8,158 | 7,989 | 3,285 | 3,225 | Ridge · có tiền thuê | 7,989 | 8,001 |
| Lasso | 8,240 | 8,075 | 3,356 | 3,295 | Lasso · có tiền thuê | 8,075 | 8,052 |
| Boosting | 7,011 | 6,834 | 2,962 | 2,931 | Boosting · bỏ tiền thuê | 7,011 | 7,396 |

| Nguồn | Train | Holdout |
| --- | --- | --- |
| CafeLand | 5819 | 1184 |
| Guland | 7441 | 849 |
| NhaDat24h | 6250 | 1540 |

| Mô hình | Số tin | MAE (tỷ đồng) | MedAE (tỷ đồng) | RMSE (tỷ đồng) | R² | MdAPE (%) | WAPE (%) | Trong ±10% (%) | Trong ±20% (%) | Trong ±30% (%) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Boosting · tiền thuê và TF-IDF | 3573 | 5,998 | 1,237 | 23,748 | 0,637 | 17,199 | 34,817 | 31,234 | 55,192 | 69,437 |
| Ridge · có tiền thuê | 3573 | 8,242 | 1,766 | 36,174 | 0,158 | 24,392 | 47,845 | 22,530 | 41,842 | 58,130 |
| Boosting · có tiền thuê | 3573 | 6,892 | 1,491 | 27,410 | 0,516 | 19,553 | 40,012 | 29,751 | 50,910 | 65,127 |
| Mốc trung vị | 3573 | 13,064 | 4,200 | 40,529 | -0,057 | 54,913 | 75,836 | 9,068 | 18,780 | 27,680 |

Cả ba nguồn tham gia một lần fit cuối. Bảng [kết quả holdout](tables/model_holdout_metrics.csv) ghi sai số theo nguồn, loại hình và khoảng giá của mô hình được chọn. Các dòng tổng đối chiếu dùng cùng holdout; mốc trung vị chỉ học từ train. Chỉ số phản ánh khả năng dự đoán giá rao. Holdout của snapshot này đã được xem khi rà giá và địa bàn. Cần snapshot độc lập để kiểm tra độ tổng quát hóa sau sửa dữ liệu.

<details><summary>Chẩn đoán và diễn giải mô hình</summary>

## Đối chiếu tín hiệu từ văn bản

| Mô hình | CV MAE (tỷ đồng) | CV MAE ≤36 (tỷ đồng) | Sai số chuẩn MAE ≤36 | CV RMSE (tỷ đồng) | Số vòng | Được chọn |
| --- | --- | --- | --- | --- | --- | --- |
| Boosting · tiền thuê và TF-IDF | 5,973 | 2,473 | 0,028 | 27,921 | 220,000 | True |
| Boosting · có tiền thuê | 6,834 | 2,931 | 0,050 | 30,274 | 220,000 | False |

Chênh MAE CV khi thêm TF-IDF là -0,861 tỷ trên toàn mẫu và -0,459 tỷ trên nhóm giá rao ≤36 tỷ. Hai biến thể dùng cùng fold, cấu hình cây và đặc trưng cấu trúc. TF-IDF và Ridge được học trong fold train. Điểm đưa vào Boosting cho mỗi tin train lấy từ fold con loại cả cụm của tin đó. Số, đơn vị giá và thông tin liên hệ dạng số được che trước khi học. Cụm từ gián tiếp về giá vẫn có thể xuất hiện. Bảng hệ số mô tả mô hình Ridge văn bản trên thang log(1 + giá tính bằng tỷ). Hệ số phụ thuộc dữ liệu và không xác lập tác động nhân quả hay chiều tác động của từng từ trong Boosting. Chọn mô hình bằng MAE CV nhóm ≤36 tỷ theo quy tắc một sai số chuẩn. Kết quả holdout sau đây phục vụ chẩn đoán.

| Mô hình | Nhóm | Số tin | MAE (tỷ đồng) | MdAPE (%) | Trong ±20% (%) |
| --- | --- | --- | --- | --- | --- |
| Boosting · có tiền thuê | Toàn bộ | 3573 | 6,892 | 19,553 | 50,910 |
| Boosting · có tiền thuê | ≤36 tỷ | 3273 | 2,745 | 18,372 | 52,979 |
| Boosting · có tiền thuê | >36 tỷ | 300 | 52,139 | 37,404 | 28,333 |
| Boosting · có tiền thuê | CafeLand | 1184 | 12,319 | 30,077 | 37,922 |
| Boosting · có tiền thuê | Thiếu cả quận và phường | 177 | 14,377 | 36,180 | 32,768 |
| Boosting · tiền thuê và TF-IDF | Toàn bộ | 3573 | 5,998 | 17,199 | 55,192 |
| Boosting · tiền thuê và TF-IDF | ≤36 tỷ | 3273 | 2,459 | 16,278 | 57,440 |
| Boosting · tiền thuê và TF-IDF | >36 tỷ | 300 | 44,603 | 32,317 | 30,667 |
| Boosting · tiền thuê và TF-IDF | CafeLand | 1184 | 9,881 | 23,058 | 45,439 |
| Boosting · tiền thuê và TF-IDF | Thiếu cả quận và phường | 177 | 8,275 | 27,027 | 43,503 |

## Phạm vi áp dụng và đối chiếu trước–sau

Mốc 36 tỷ lấy từ P90 của tập train ban đầu và được giữ cố định giữa các phương án. P90 train hiện tại trên các tin có tín hiệu bán là 32,000 tỷ. Kết quả tầng trên 36 tỷ chỉ dùng để chẩn đoán. Khi giá rao được biết và vượt ngưỡng, chuyển tin sang định giá riêng.

| Nhóm | Số tin | MAE (tỷ đồng) | MedAE (tỷ đồng) | MdAPE (%) | Trong ±20% (%) |
| --- | --- | --- | --- | --- | --- |
| ≤36 tỷ · trong phạm vi | 3273 | 2,459 | 1,087 | 16,278 | 57,440 |
| >36 tỷ · cần định giá riêng | 300 | 44,603 | 19,924 | 32,317 | 30,667 |

Tất cả phương án dưới đây chấm trên cùng 3,573 tin và cùng nhãn đã rà. 3 tin bị cách ly sau khi rà nhãn trong tập holdout ban đầu. Phương án trước rà nhãn dùng giá gốc và cùng cấu hình Boosting cố định. Hai dòng Boosting sau rà giúp đo riêng thay đổi do nhãn và tiền thuê.

| Phương án | Số tin | MAE (tỷ đồng) | MedAE (tỷ đồng) | MdAPE (%) | Trong ±20% (%) | MAE ≤36 (tỷ đồng) |
| --- | --- | --- | --- | --- | --- | --- |
| Trước rà nhãn · Boosting | 3573 | 7,154 | 1,505 | 20,299 | 49,594 | 2,850 |
| Sau rà nhãn · Boosting bỏ thuê | 3573 | 7,106 | 1,536 | 20,023 | 49,986 | 2,795 |
| Sau rà nhãn · Boosting có thuê | 3573 | 6,892 | 1,491 | 19,553 | 50,910 | 2,745 |
| Phương án chọn · Boosting · tiền thuê và TF-IDF | 3573 | 5,998 | 1,237 | 17,199 | 55,192 | 2,459 |

## Khoảng tin cậy và khoảng dự đoán

Bootstrap 2.000 lượt lấy lại cả cụm và ghép cặp theo cùng tin. Khoảng dưới đây phản ánh biến động mẫu của holdout chẩn đoán với các mô hình đã fit.

| Chỉ số | Ước lượng | Cận dưới 95% | Cận trên 95% |
| --- | --- | --- | --- |
| MAE (tỷ đồng) | 5,998 | 5,253 | 6,832 |
| MedAE (tỷ đồng) | 1,237 | 1,159 | 1,315 |
| Trong ±20% (%) | 55,192 | 53,526 | 57,091 |
| MAE Boosting − Ridge (tỷ đồng) | -2,244 | -3,133 | -1,548 |

Hai phân vị 10% và 90% được fit riêng trên train. Khi cắt nhau, sắp lại hai đầu. 80% là mức danh nghĩa, độ bao phủ đo thực tế nằm trong bảng.

Xem [sheet `model_prediction_interval`](tables/model_details.xlsx).

| Phân nhóm | Nhóm | Số tin | Bao phủ (%) | Bề rộng trung vị (tỷ đồng) | Phân vị cắt nhau (%) |
| --- | --- | --- | --- | --- | --- |
| Chung | Toàn bộ | 3573 | 76,602 | 5,334 | 0,000 |
| Khoảng giá | ≤36 tỷ · trong phạm vi | 3273 | 77,727 | 4,816 | 0,000 |
| Khoảng giá | >36 tỷ · cần định giá riêng | 300 | 64,333 | 61,596 | 0,000 |

## Phạm vi theo giá dự đoán

Quy tắc nhận tin dùng giá dự đoán và mốc cố định. Giá rao thực tế chỉ dùng để chấm. Các mốc bổ sung là phân tích độ nhạy trên cùng dự đoán.

Xem [sheet `model_scope_sensitivity`](tables/model_details.xlsx).

| Mốc (tỷ đồng) | Số tin nhận theo dự đoán | Độ phủ nhận (%) | Tin trên mốc lọt vào phạm vi | Tỷ lệ tin trên mốc lọt (%) | AUC trên mốc | Đúng phạm vi (%) | MAE trong phạm vi dự đoán (tỷ) | MAE nhóm giá thực tế trong mốc (tỷ) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 32 | 3254 | 91,072 | 94 | 26,184 | 0,961 | 95,858 | 2,902 | 2,308 |
| 36 | 3292 | 92,135 | 73 | 24,333 | 0,963 | 96,446 | 3,025 | 2,459 |
| 40 | 3331 | 93,227 | 66 | 25,681 | 0,960 | 96,725 | 3,190 | 2,592 |
| 50 | 3386 | 94,766 | 66 | 31,280 | 0,952 | 96,977 | 3,453 | 2,788 |

## Chiều tác động trong mô hình

| Hệ số log1p diện tích (thang gốc) | Diện tích mốc (m²) | Thay đổi 1 + giá (%) khi diện tích tăng 10% |
| --- | --- | --- |
| 0,584 | 76,000 | 5,653 |

Ridge giữ các đặc trưng còn lại cố định. Hiệu ứng tính trên 1 + giá tính bằng tỷ đồng. PDP của Boosting là trung bình dự đoán khi thay diện tích trên mẫu train. Đường này có thể chứa tổ hợp ít gặp và chỉ mô tả hành vi mô hình.

Khi tăng từ 20% lên 100% cụm, MAE validation đổi từ 6.82 xuống 5,97 tỷ. Ở mức 100%, MAE train là 5,26 tỷ và chênh validation − train là 0,72 tỷ. Khoảng cách ở 20% là 2,15 tỷ. Độ lệch chuẩn MAE validation ở 100% là 0,39 tỷ.  Khoảng cách thu hẹp cùng lúc với sai số validation giảm, phù hợp với mô hình ít nhạy hơn với mẫu nhỏ khi tăng số cụm. Khoảng cách còn lại cho thấy sai số train vẫn lạc quan hơn khi áp dụng sang cụm khác. Đường cong đo chênh lệch train–validation trên snapshot hiện có. MAE còn chịu ảnh hưởng của chất lượng giá rao.

Hoán vị nhóm điểm từ tf-idf làm MAE tăng trung bình 5,39 tỷ. Khi dùng kết quả để sàng lọc tin rao, so sánh với tin tương đồng về diện tích, loại hình và địa bàn. Kiểm tra lại giá và diện tích trước khi dùng dự đoán cho tin có đơn giá bất thường.

Nhóm trên 36 tỷ chiếm 8,4% số tin và 62,4% tổng sai số tuyệt đối. Tầng trên 36 tỷ nằm ngoài phạm vi sử dụng và cần định giá riêng.

</details>

<details><summary>Đối chiếu tin tương đồng và regularization</summary>

## So sánh với tin tương đồng và chẩn đoán sai số

Cả ba phương án dùng cùng 13,291 tin validation có tín hiệu bán và giá rao ≤36 tỷ. Mốc tin tương đồng lấy trung vị đơn giá từ các tin trong train của từng fold. Ưu tiên cùng phường và quận, rồi cùng quận, rồi cùng loại hình.

| Phương án | MAE (tỷ đồng) | MdAPE (%) | Trong ±20% (%) |
| --- | --- | --- | --- |
| Boosting · train toàn bộ | 2,931 | 18,560 | 53,018 |
| Boosting · train ≤36 tỷ | 2,547 | 18,198 | 53,710 |
| Tin tương đồng · train ≤36 tỷ | 3,181 | 22,966 | 45,473 |

Train ≤36 tỷ giảm MAE 13,1% so với train toàn bộ. Tỷ lệ trong ±20% đổi +0,69 điểm phần trăm. Hai chỉ số trả lời hai câu hỏi khác nhau về độ lệch bằng tiền và tỷ lệ dự đoán sát giá.

| Cấp đối chiếu | Số tin | Số tin đối chiếu trung vị | Tỷ lệ (%) |
| --- | --- | --- | --- |
| Loại hình | 3577 | 15,000 | 26,913 |
| Phường + quận | 7088 | 15,000 | 53,329 |
| Quận | 2614 | 15,000 | 19,667 |
| Trung vị chung | 12 | 14348,000 | 0,090 |

| Phân nhóm | Nhóm | Số tin | MAE (tỷ đồng) | MdAPE (%) | Trong ±20% (%) | Sai số có dấu (tỷ đồng) |
| --- | --- | --- | --- | --- | --- | --- |
| Địa chỉ | Chỉ có quận | 255 | 3,760 | 24,403 | 39,608 | -0,536 |
| Địa chỉ | Có phường | 12279 | 2,451 | 17,685 | 54,947 | -0,512 |
| Địa chỉ | Thiếu cả hai | 757 | 3,685 | 28,462 | 38,441 | -1,476 |
| Khoảng giá | ≤5 tỷ | 4257 | 1,458 | 24,060 | 44,844 | 1,160 |
| Khoảng giá | 5–10 tỷ | 4593 | 1,508 | 14,136 | 64,511 | 0,294 |
| Khoảng giá | 10–20 tỷ | 3116 | 3,108 | 17,315 | 56,226 | -1,211 |
| Khoảng giá | 20–36 tỷ | 1325 | 8,322 | 25,922 | 38,868 | -7,593 |

Sai số có dấu bằng giá dự đoán trừ giá rao. Giá trị âm cho thấy xu hướng dự đoán thấp trong nhóm. Bảng nhóm gộp dự đoán ngoài fold và dùng giá rao thật để phân tích sau dự đoán. Khác biệt giữa nhóm địa chỉ còn có thể liên quan đến loại hình, nguồn và giá. Phép thử chưa xác nhận khả năng nhận biết phân khúc cho tin chưa biết giá. Mốc ±20% dùng để mô tả sai số và cần mục tiêu nghiệp vụ riêng để diễn giải mức chấp nhận được.

## Kiểm tra độ nhạy regularization

| Họ mô hình | Alpha | CV MAE ≤36 (tỷ đồng) | Cấu hình tham chiếu | Ưu tiên theo một sai số chuẩn |
| --- | --- | --- | --- | --- |
| Lasso | 0.0001 | 3,209 | False | True |
| Lasso | 0.0003 | 3,295 | True | False |
| Lasso | 0.001 | 3,407 | False | False |
| Ridge | 1 | 3,189 | False | False |
| Ridge | 10 | 3,225 | True | True |
| Ridge | 100 | 3,351 | False | False |

Các phương án alpha được chấm trên cùng 5 fold với bộ đặc trưng có tiền thuê. Khi mức tốt nhất nằm ở biên, phạm vi thử chỉ cho biết kết quả trong các mức đã đo. Quy tắc chọn đã công bố cho thí nghiệm chính vẫn áp dụng trên tập ứng viên ban đầu; thí nghiệm bổ sung chưa được chấm trên snapshot độc lập.

</details>

## Dự đoán giá tổng từ form nhập tay

Boosting được huấn luyện lại bằng diện tích, loại tài sản, vị trí, số phòng, số tầng, pháp lý và nguồn. Quận lấy từ trường địa chỉ có sẵn. Đơn giá tham chiếu theo địa bàn được tính ngoài fold theo cụm cho tập train.

Hai mô hình dùng cùng dữ liệu holdout và cùng đầu vào rút gọn. Boosting train theo form được dùng cho nhập tay dựa trên MAE và tỷ lệ trong ±20%. R² theo phân khúc giúp nhận diện mức độ nhạy với sai số lớn.

| Mô hình | Nhóm | Số tin | MAE (tỷ đồng) | RMSE (tỷ đồng) | R² | Trong ±20% (%) |
| --- | --- | --- | --- | --- | --- | --- |
| Boosting đầy đủ · đầu vào như form | Toàn bộ | 3573 | 11,087 | 38,695 | 0,036 | 34,565 |
| Boosting đầy đủ · đầu vào như form | ≤36 tỷ · trong phạm vi | 3273 | 3,717 | 6,227 | 0,308 | 37,733 |
| Boosting đầy đủ · đầu vào như form | >36 tỷ · cần định giá riêng | 300 | 91,495 | 131,945 | -0,844 | 0,000 |
| Boosting · giá tổng theo form | Toàn bộ | 3573 | 7,843 | 30,213 | 0,412 | 48,335 |
| Boosting · giá tổng theo form | ≤36 tỷ · trong phạm vi | 3273 | 3,108 | 6,792 | 0,176 | 50,687 |
| Boosting · giá tổng theo form | >36 tỷ · cần định giá riêng | 300 | 59,505 | 101,827 | -0,098 | 22,667 |

Xem [chỉ số theo nhóm](tables/model_form_holdout_metrics.csv) và [số mẫu theo nguồn](tables/model_split_counts.csv).
