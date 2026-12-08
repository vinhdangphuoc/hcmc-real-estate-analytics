# Mô hình dự đoán giá rao TP.HCM

Cấu hình chọn theo validation: **Boosting · tiền thuê và TF-IDF**.

MAE CV chính ở tầng ≤36 tỷ: **2,360 tỷ đồng**. MAE CV toàn fold: 5,828 tỷ đồng. Mốc trung vị CV: 12,929 tỷ đồng. Ngưỡng một sai số chuẩn: 2,392 tỷ. CV được dùng để chọn biến thể trên các cấu hình cố định.

| Mô hình | CV MAE (tỷ đồng) | CV MAE ≤36 (tỷ đồng) | Sai số chuẩn MAE ≤36 | CV RMSE (tỷ đồng) | Số vòng |
| --- | --- | --- | --- | --- | --- |
| Boosting · tiền thuê và TF-IDF | 5,828 | 2,360 | 0,033 | 26,321 | 220,000 |
| Ridge · có tiền thuê | 7,836 | 3,103 | 0,018 | 34,717 | — |
| Lasso · có tiền thuê | 7,922 | 3,169 | 0,022 | 35,075 | — |
| Mốc trung vị | 12,929 | 5,465 | 0,040 | 43,846 | — |

| Họ mô hình | Bỏ thuê · MAE | Có thuê · MAE | Bỏ thuê · MAE ≤36 | Có thuê · MAE ≤36 | Biến thể đối chiếu prior | Có prior · MAE | Bỏ prior · MAE |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Ridge | 7,998 | 7,836 | 3,162 | 3,103 | Ridge · có tiền thuê | 7,836 | 7,854 |
| Lasso | 8,082 | 7,922 | 3,231 | 3,169 | Lasso · có tiền thuê | 7,922 | 7,914 |
| Boosting | 6,814 | 6,656 | 2,805 | 2,759 | Boosting · có tiền thuê | 6,656 | 7,126 |

| Nguồn | Train | Holdout |
| --- | --- | --- |
| CafeLand | 5780 | 1170 |
| Guland | 7438 | 849 |
| NhaDat24h | 6109 | 1509 |

| Mô hình | Số tin | MAE (tỷ đồng) | MedAE (tỷ đồng) | RMSE (tỷ đồng) | R² | MdAPE (%) | WAPE (%) | Trong ±10% (%) | Trong ±20% (%) | Trong ±30% (%) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Boosting · tiền thuê và TF-IDF | 3528 | 5,780 | 1,252 | 22,300 | 0,670 | 17,238 | 33,598 | 31,973 | 55,442 | 70,181 |
| Ridge · có tiền thuê | 3528 | 7,584 | 1,692 | 27,590 | 0,495 | 23,838 | 44,084 | 22,732 | 43,566 | 58,588 |
| Boosting · có tiền thuê | 3528 | 6,521 | 1,446 | 25,163 | 0,580 | 19,417 | 37,903 | 30,329 | 50,992 | 65,618 |
| Mốc trung vị | 3528 | 12,949 | 4,150 | 39,924 | -0,058 | 53,922 | 75,271 | 9,354 | 18,254 | 27,664 |

Cả ba nguồn tham gia một lần fit cuối. Bảng [kết quả holdout](tables/model_holdout_metrics.csv) ghi sai số theo nguồn, loại hình và khoảng giá của mô hình được chọn. Các dòng tổng đối chiếu dùng cùng holdout; mốc trung vị chỉ học từ train. Chỉ số phản ánh khả năng dự đoán giá rao. Holdout của snapshot này đã được xem khi rà giá và địa bàn. Cần snapshot độc lập để kiểm tra độ tổng quát hóa sau sửa dữ liệu.

<details><summary>Chẩn đoán và diễn giải mô hình</summary>

## Đối chiếu tín hiệu từ văn bản

| Mô hình | CV MAE (tỷ đồng) | CV MAE ≤36 (tỷ đồng) | Sai số chuẩn MAE ≤36 | CV RMSE (tỷ đồng) | Số vòng | Được chọn |
| --- | --- | --- | --- | --- | --- | --- |
| Boosting · tiền thuê và TF-IDF | 5,828 | 2,360 | 0,033 | 26,321 | 220,000 | True |
| Boosting · có tiền thuê | 6,656 | 2,759 | 0,033 | 29,391 | 220,000 | False |

Chênh MAE CV khi thêm TF-IDF là -0,828 tỷ trên toàn mẫu và -0,399 tỷ trên nhóm giá rao ≤36 tỷ. Hai biến thể dùng cùng fold, cấu hình cây và đặc trưng cấu trúc. TF-IDF và Ridge được học trong fold train. Điểm đưa vào Boosting cho mỗi tin train lấy từ fold con loại cả cụm của tin đó. Số, đơn vị giá và thông tin liên hệ dạng số được che trước khi học. Cụm từ gián tiếp về giá vẫn có thể xuất hiện. Bảng hệ số mô tả mô hình Ridge văn bản trên thang log(1 + giá tính bằng tỷ). Hệ số phụ thuộc dữ liệu và không xác lập tác động nhân quả hay chiều tác động của từng từ trong Boosting. Chọn mô hình bằng MAE CV nhóm ≤36 tỷ theo quy tắc một sai số chuẩn. Kết quả holdout sau đây phục vụ chẩn đoán.

| Mô hình | Nhóm | Số tin | MAE (tỷ đồng) | MdAPE (%) | Trong ±20% (%) |
| --- | --- | --- | --- | --- | --- |
| Boosting · có tiền thuê | Toàn bộ | 3528 | 6,521 | 19,417 | 50,992 |
| Boosting · có tiền thuê | ≤36 tỷ | 3232 | 2,573 | 18,389 | 52,877 |
| Boosting · có tiền thuê | >36 tỷ | 296 | 49,628 | 37,477 | 30,405 |
| Boosting · có tiền thuê | CafeLand | 1170 | 11,858 | 29,696 | 37,607 |
| Boosting · có tiền thuê | Thiếu cả quận và phường | 177 | 14,385 | 35,762 | 31,638 |
| Boosting · tiền thuê và TF-IDF | Toàn bộ | 3528 | 5,780 | 17,238 | 55,442 |
| Boosting · tiền thuê và TF-IDF | ≤36 tỷ | 3232 | 2,332 | 16,436 | 57,580 |
| Boosting · tiền thuê và TF-IDF | >36 tỷ | 296 | 43,429 | 32,465 | 32,095 |
| Boosting · tiền thuê và TF-IDF | CafeLand | 1170 | 9,820 | 23,237 | 44,103 |
| Boosting · tiền thuê và TF-IDF | Thiếu cả quận và phường | 177 | 8,427 | 27,047 | 40,113 |

## Phạm vi áp dụng và đối chiếu trước–sau

Mốc 36 tỷ lấy từ P90 của tập train ban đầu và được giữ cố định giữa các phương án. P90 train hiện tại trên các tin có tín hiệu bán là 32,000 tỷ. Kết quả tầng trên 36 tỷ chỉ dùng để chẩn đoán. Khi giá rao được biết và vượt ngưỡng, chuyển tin sang định giá riêng.

| Nhóm | Số tin | MAE (tỷ đồng) | MedAE (tỷ đồng) | MdAPE (%) | Trong ±20% (%) |
| --- | --- | --- | --- | --- | --- |
| ≤36 tỷ · trong phạm vi | 3232 | 2,332 | 1,080 | 16,436 | 57,580 |
| >36 tỷ · cần định giá riêng | 296 | 43,429 | 21,541 | 32,465 | 32,095 |

Tất cả phương án dưới đây chấm trên cùng 3,528 tin và cùng nhãn đã rà. Rà giá và phạm vi giao dịch loại 3 tin khỏi holdout của phép đối chiếu này. Phương án trước rà nhãn dùng giá gốc và cùng cấu hình Boosting cố định. Hai dòng Boosting sau rà giúp đo riêng thay đổi do nhãn và tiền thuê.

| Phương án | Số tin | MAE (tỷ đồng) | MedAE (tỷ đồng) | MdAPE (%) | Trong ±20% (%) | MAE ≤36 (tỷ đồng) |
| --- | --- | --- | --- | --- | --- | --- |
| Trước rà nhãn · Boosting | 3528 | 6,580 | 1,495 | 19,336 | 51,417 | 2,602 |
| Sau rà nhãn · Boosting bỏ thuê | 3528 | 6,582 | 1,470 | 19,379 | 51,134 | 2,621 |
| Sau rà nhãn · Boosting có thuê | 3528 | 6,521 | 1,446 | 19,417 | 50,992 | 2,573 |
| Phương án chọn · Boosting · tiền thuê và TF-IDF | 3528 | 5,780 | 1,252 | 17,238 | 55,442 | 2,332 |

## Khoảng tin cậy và khoảng dự đoán

Bootstrap 2.000 lượt lấy lại cả cụm và ghép cặp theo cùng tin. Khoảng dưới đây phản ánh biến động mẫu của holdout chẩn đoán với các mô hình đã fit.

| Chỉ số | Ước lượng | Cận dưới 95% | Cận trên 95% |
| --- | --- | --- | --- |
| MAE (tỷ đồng) | 5,780 | 5,037 | 6,560 |
| MedAE (tỷ đồng) | 1,252 | 1,179 | 1,330 |
| Trong ±20% (%) | 55,442 | 53,725 | 57,330 |
| MAE Boosting − Ridge (tỷ đồng) | -1,804 | -2,287 | -1,350 |

Hai phân vị 10% và 90% được fit riêng trên train. Khi cắt nhau, sắp lại hai đầu. 80% là mức danh nghĩa, độ bao phủ đo thực tế nằm trong bảng.

Xem [sheet `model_prediction_interval`](tables/model_details.xlsx).

| Phân nhóm | Nhóm | Số tin | Bao phủ (%) | Bề rộng trung vị (tỷ đồng) | Phân vị cắt nhau (%) |
| --- | --- | --- | --- | --- | --- |
| Chung | Toàn bộ | 3528 | 76,446 | 5,033 | 0,000 |
| Khoảng giá | ≤36 tỷ · trong phạm vi | 3232 | 77,444 | 4,556 | 0,000 |
| Khoảng giá | >36 tỷ · cần định giá riêng | 296 | 65,541 | 57,647 | 0,000 |

## Phạm vi theo giá dự đoán

Quy tắc nhận tin dùng giá dự đoán và mốc cố định. Giá rao thực tế chỉ dùng để chấm. Các mốc bổ sung là phân tích độ nhạy trên cùng dự đoán.

Xem [sheet `model_scope_sensitivity`](tables/model_details.xlsx).

| Mốc (tỷ đồng) | Số tin nhận theo dự đoán | Độ phủ nhận (%) | Tin trên mốc lọt vào phạm vi | Tỷ lệ tin trên mốc lọt (%) | AUC trên mốc | Đúng phạm vi (%) | MAE trong phạm vi dự đoán (tỷ) | MAE nhóm giá thực tế trong mốc (tỷ) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 32 | 3198 | 90,646 | 90 | 25,424 | 0,964 | 95,578 | 2,697 | 2,187 |
| 36 | 3244 | 91,950 | 71 | 23,986 | 0,966 | 96,315 | 2,855 | 2,332 |
| 40 | 3282 | 93,027 | 63 | 24,901 | 0,963 | 96,627 | 2,991 | 2,465 |
| 50 | 3341 | 94,700 | 61 | 29,469 | 0,957 | 97,109 | 3,203 | 2,642 |

## Chiều tác động trong mô hình

| Hệ số log1p diện tích (thang gốc) | Diện tích mốc (m²) | Thay đổi 1 + giá (%) khi diện tích tăng 10% |
| --- | --- | --- |
| 0,607 | 76,000 | 5,881 |

Ridge giữ các đặc trưng còn lại cố định. Hiệu ứng tính trên 1 + giá tính bằng tỷ đồng. PDP của Boosting là trung bình dự đoán khi thay diện tích trên mẫu train. Đường này có thể chứa tổ hợp ít gặp và chỉ mô tả hành vi mô hình.

Khi tăng từ 20% lên 100% cụm, MAE validation đổi từ 6.77 xuống 5,83 tỷ. Ở mức 100%, MAE train là 5,12 tỷ và chênh validation − train là 0,71 tỷ. Khoảng cách ở 20% là 1,79 tỷ. Độ lệch chuẩn MAE validation ở 100% là 0,69 tỷ.  Khoảng cách thu hẹp cùng lúc với sai số validation giảm, phù hợp với mô hình ít nhạy hơn với mẫu nhỏ khi tăng số cụm. Khoảng cách còn lại cho thấy sai số train vẫn lạc quan hơn khi áp dụng sang cụm khác. Đường cong đo chênh lệch train–validation trên snapshot hiện có. MAE còn chịu ảnh hưởng của chất lượng giá rao.

Hoán vị nhóm điểm từ tf-idf làm MAE tăng trung bình 5,22 tỷ. Khi dùng kết quả để sàng lọc tin rao, so sánh với tin tương đồng về diện tích, loại hình và địa bàn. Kiểm tra lại giá và diện tích trước khi dùng dự đoán cho tin có đơn giá bất thường.

Nhóm trên 36 tỷ chiếm 8,4% số tin và 63,0% tổng sai số tuyệt đối. Tầng trên 36 tỷ nằm ngoài phạm vi sử dụng và cần định giá riêng.

</details>

<details><summary>Đối chiếu tin tương đồng và regularization</summary>

## So sánh với tin tương đồng và chẩn đoán sai số

Cả ba phương án dùng cùng 13,118 tin validation có tín hiệu bán và giá rao ≤36 tỷ. Mốc tin tương đồng lấy trung vị đơn giá từ các tin trong train của từng fold. Ưu tiên cùng phường và quận, rồi cùng quận, rồi cùng loại hình.

| Phương án | MAE (tỷ đồng) | MdAPE (%) | Trong ±20% (%) |
| --- | --- | --- | --- |
| Boosting · train toàn bộ | 2,759 | 17,931 | 53,954 |
| Boosting · train ≤36 tỷ | 2,452 | 17,648 | 54,832 |
| Tin tương đồng · train ≤36 tỷ | 3,139 | 22,737 | 45,517 |

Train ≤36 tỷ giảm MAE 11,1% so với train toàn bộ. Tỷ lệ trong ±20% đổi +0,88 điểm phần trăm. Hai chỉ số trả lời hai câu hỏi khác nhau về độ lệch bằng tiền và tỷ lệ dự đoán sát giá.

| Cấp đối chiếu | Số tin | Số tin đối chiếu trung vị | Tỷ lệ (%) |
| --- | --- | --- | --- |
| Loại hình | 3545 | 15,000 | 27,024 |
| Phường + quận | 6965 | 15,000 | 53,095 |
| Quận | 2596 | 15,000 | 19,790 |
| Trung vị chung | 12 | 14202,000 | 0,091 |

| Phân nhóm | Nhóm | Số tin | MAE (tỷ đồng) | MdAPE (%) | Trong ±20% (%) | Sai số có dấu (tỷ đồng) |
| --- | --- | --- | --- | --- | --- | --- |
| Địa chỉ | Chỉ có quận | 253 | 3,552 | 22,996 | 43,083 | -0,614 |
| Địa chỉ | Có phường | 12108 | 2,349 | 17,016 | 56,128 | -0,539 |
| Địa chỉ | Thiếu cả hai | 757 | 3,721 | 29,217 | 38,045 | -1,416 |
| Khoảng giá | ≤5 tỷ | 4101 | 1,259 | 22,907 | 46,476 | 0,952 |
| Khoảng giá | 5–10 tỷ | 4579 | 1,496 | 14,216 | 64,534 | 0,292 |
| Khoảng giá | 10–20 tỷ | 3113 | 3,063 | 16,648 | 57,629 | -1,085 |
| Khoảng giá | 20–36 tỷ | 1325 | 8,008 | 25,099 | 40,604 | -7,261 |

Sai số có dấu bằng giá dự đoán trừ giá rao. Giá trị âm cho thấy xu hướng dự đoán thấp trong nhóm. Bảng nhóm gộp dự đoán ngoài fold và dùng giá rao thật để phân tích sau dự đoán. Khác biệt giữa nhóm địa chỉ còn có thể liên quan đến loại hình, nguồn và giá. Phép thử chưa xác nhận khả năng nhận biết phân khúc cho tin chưa biết giá. Mốc ±20% dùng để mô tả sai số và cần mục tiêu nghiệp vụ riêng để diễn giải mức chấp nhận được.

## Độ nhạy cấu hình Boosting

| Cấu hình | CV MAE (tỷ đồng) | CV MAE ≤36 (tỷ đồng) | Sai số chuẩn MAE ≤36 | Chênh MAE ≤36 so với cấu hình chọn | Thấp hơn cấu hình chọn quá một sai số chuẩn |
| --- | --- | --- | --- | --- | --- |
| Cấu hình chọn | 5,828 | 2,360 | 0,033 | 0,000 | False |
| Tốc độ học 0,05 · 400 vòng | 5,734 | 2,358 | 0,037 | -0,002 | False |
| 63 lá · tối thiểu 20 tin/lá | 5,725 | 2,340 | 0,042 | -0,020 | False |
| Phạt L2 = 1 | 5,807 | 2,362 | 0,035 | 0,002 | False |
| Thêm giá tham chiếu phường × diện tích | 5,803 | 2,380 | 0,036 | 0,020 | False |

Mỗi biến thể đổi một nhóm tham số của cấu hình chọn và dùng cùng 5 fold. Một biến thể chỉ được xem là tốt hơn khi MAE ≤36 thấp hơn cấu hình chọn quá một sai số chuẩn.

## Kiểm tra độ nhạy regularization

| Họ mô hình | Alpha | CV MAE ≤36 (tỷ đồng) | Cấu hình tham chiếu | Ưu tiên theo một sai số chuẩn |
| --- | --- | --- | --- | --- |
| Lasso | 0.0001 | 3,091 | False | True |
| Lasso | 0.0003 | 3,169 | True | False |
| Lasso | 0.001 | 3,274 | False | False |
| Ridge | 1 | 3,066 | False | True |
| Ridge | 10 | 3,103 | True | False |
| Ridge | 100 | 3,230 | False | False |

Các phương án alpha được chấm trên cùng 5 fold với bộ đặc trưng có tiền thuê. Khi mức tốt nhất nằm ở biên, phạm vi thử chỉ cho biết kết quả trong các mức đã đo. Quy tắc chọn đã công bố cho thí nghiệm chính vẫn áp dụng trên tập ứng viên ban đầu; thí nghiệm bổ sung chưa được chấm trên snapshot độc lập.

</details>

## Dự đoán giá tổng từ form nhập tay

Boosting được huấn luyện lại bằng diện tích, loại tài sản, vị trí, số phòng, số tầng, pháp lý và nguồn. Quận lấy từ trường địa chỉ có sẵn. Đơn giá tham chiếu theo địa bàn được tính ngoài fold theo cụm cho tập train.

Hai mô hình dùng cùng dữ liệu holdout và cùng đầu vào rút gọn. Boosting train theo form được dùng cho nhập tay dựa trên MAE và tỷ lệ trong ±20%. R² theo phân khúc giúp nhận diện mức độ nhạy với sai số lớn.

| Mô hình | Nhóm | Số tin | MAE (tỷ đồng) | RMSE (tỷ đồng) | R² | Trong ±20% (%) |
| --- | --- | --- | --- | --- | --- | --- |
| Boosting đầy đủ · đầu vào như form | Toàn bộ | 3528 | 10,715 | 37,650 | 0,059 | 35,799 |
| Boosting đầy đủ · đầu vào như form | ≤36 tỷ · trong phạm vi | 3232 | 3,553 | 5,987 | 0,357 | 39,078 |
| Boosting đầy đủ · đầu vào như form | >36 tỷ · cần định giá riêng | 296 | 88,912 | 128,468 | -0,813 | 0,000 |
| Boosting · giá tổng theo form | Toàn bộ | 3528 | 7,561 | 28,844 | 0,448 | 48,668 |
| Boosting · giá tổng theo form | ≤36 tỷ · trong phạm vi | 3232 | 2,952 | 5,544 | 0,449 | 50,804 |
| Boosting · giá tổng theo form | >36 tỷ · cần định giá riêng | 296 | 57,884 | 97,880 | -0,052 | 25,338 |

Xem [chỉ số theo nhóm](tables/model_form_holdout_metrics.csv) và [số mẫu theo nguồn](tables/model_split_counts.csv).
