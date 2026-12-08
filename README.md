# Phân tích và dự đoán giá rao bất động sản TP.HCM

Dự án khảo sát **giá rao nhà thấp tầng, căn hộ và đất ở** từ CafeLand, Guland và Nhà Đất 24h. Mục tiêu là giúp người phân tích thị trường so sánh các tin tương đồng, phát hiện tin cần kiểm tra thêm và ước tính mức giá rao tham chiếu. Biến mục tiêu là `price_vnd` (VND), được quy đổi sang tỷ đồng khi mô hình hóa và báo cáo. Dữ liệu quan sát là tin đăng, nên kết quả chỉ áp dụng cho giá rao trong phạm vi mẫu.

- **29.572 tin × 31 biến** sau chuẩn hóa, còn **29.567 tin** sau lọc phạm vi và URL trùng. Tập ứng viên mô hình gồm **24.069 tin** (17.867 tin có tín hiệu bán từ tiêu đề/URL và 6.202 tin chỉ khớp danh sách listing).
- **19.327 tin train và 3.528 tin holdout**, chia theo cụm nghi trùng. Boosting với đặc trưng tiền thuê và TF-IDF đạt **MAE 5,780 tỷ đồng**, **MedAE 1,252 tỷ**, **RMSE 22,300 tỷ** và **R² 0,670** trên holdout.
- **Giá cao cần chuyển sang rà soát riêng.** MAE là **2,332 tỷ** với 3.232 tin giá rao ≤36 tỷ và **43,429 tỷ** với 296 tin trên ngưỡng. Hai nhóm được phân theo giá rao đã biết khi đánh giá.

## Câu hỏi phân tích

| Câu hỏi | Kết quả và ứng dụng |
|---|---|
| Có thể so sánh giá giữa nguồn và địa bàn như thế nào? | Với nhà thấp tầng, trung vị giá tổng CafeLand cao hơn Guland 12,7%, còn chênh lệch trung vị đơn giá là 4,1%. So sánh trong cùng loại hình, địa bàn và khoảng diện tích, kèm số tin và độ phủ đơn giá. |
| Dấu hiệu nào ảnh hưởng đến cách đọc dữ liệu? | Mẫu có tín hiệu bán gồm 17.867 tin. Thêm 6.202 tin chỉ khớp danh sách URL thu thập làm trung vị giá đất ở CafeLand giảm từ 4,70 xuống 4,20 tỷ. Một số tin có giá hoặc diện tích lệch 10–100 lần so với chính nội dung tin; các tin này được cách ly trước khi mô hình hóa. |
| Mô hình cải thiện bao nhiêu so với mốc tham chiếu? | MAE holdout giảm từ 12,949 xuống 5,780 tỷ đồng so với trung vị train, khoảng 55%. Sai số thay đổi mạnh theo nguồn, khoảng giá và mức đầy đủ địa bàn. Dùng ước tính để sàng lọc và đối chiếu tin tương đồng. |

## Thiết kế phân tích và đánh giá

1. **Chuẩn hóa và kiểm tra chất lượng.** Dùng Pandas để hợp nhất schema, lưu nguồn và URL để truy vết. Các phép chuẩn hóa số và tính đơn giá dùng NumPy. Ghi riêng bằng chứng trích thuộc tính từ mô tả. So sánh tốc độ đọc/ghi và dung lượng CSV, JSON, Parquet và Excel.
2. **Làm sạch và EDA.** Phân biệt thông tin thiếu với thông tin không áp dụng, ví dụ số phòng của đất ở. Phân tích dữ liệu thiếu theo nguồn và loại hình, gắn cờ giá và địa chỉ cần rà, đối chiếu độ nhạy trước ngoại lai và mẫu chỉ khớp listing. Notebook có biểu đồ phân phối, tương quan, so sánh giá theo nhóm và biểu đồ Plotly tương tác.
3. **Kiểm tra nhãn giá và diện tích.** Cách ly tin khi chính tin đăng cho bằng chứng nhãn sai: giá hoặc diện tích lệch 10/100 lần so với con số trong tiêu đề, đơn giá (triệu/m²) trùng giá tổng “X tỷ” trong văn bản (giá bị nhập vào ô đơn giá), căn hộ có đơn giá ngoài 10–1.000 triệu/m², nhà ở quận nội đô dưới 15 triệu/m², và tin quảng cáo đồ bảo hộ lao động. Quy tắc nằm trong `src/preprocessing/label_checks.py`; từng cờ được lưu trong bảng audit và sheet `eda_label_checks` của `cleaning_details.xlsx`.
4. **Mô hình hóa.** Chia theo cụm nghi trùng trước khi học các bước tiền xử lý. Cụm được tạo trước bước cách ly, nên tin bị cách ly không làm đổi phía train/holdout của tin khác. Median điền thiếu, mã hóa địa bàn và TF-IDF/Ridge học trong phần train tương ứng. Điểm văn bản đưa vào Boosting ở tập train được tính ngoài fold con theo cụm. Loại đơn giá suy ra từ target khỏi bộ đặc trưng và che số, đơn vị giá cùng thông tin liên hệ dạng số trong văn bản.
5. **Chọn và kiểm tra mô hình.** So sánh mốc trung vị, Ridge, Lasso và Boosting bằng 5 fold theo cụm. Chọn cấu hình theo MAE CV trên nhóm ≤36 tỷ và quy tắc một sai số chuẩn: trong các cấu hình cách cấu hình tốt nhất không quá một sai số chuẩn, giữ cấu hình ít đặc trưng hơn. Kiểm tra thêm độ nhạy tham số Boosting và regularization, VIF, learning curve, sai số theo nguồn/loại hình/khoảng giá và phương pháp so sánh tin tương đồng. Tập holdout đã được xem trong quá trình rà chất lượng giá và địa bàn, nên chỉ số dưới đây là đánh giá chẩn đoán trên cùng đợt dữ liệu. Cần đợt dữ liệu độc lập để đo khả năng khái quát.

| Cấu hình | MAE CV ≤36 tỷ | MAE holdout | RMSE holdout | R² holdout |
|---|---:|---:|---:|---:|
| Mốc trung vị từ train | 5,465 | 12,949 | 39,924 | −0,058 |
| Ridge có tiền thuê | 3,103 | 7,584 | 27,590 | 0,495 |
| Boosting có tiền thuê | 2,759 | 6,521 | 25,163 | 0,580 |
| Boosting có tiền thuê và TF-IDF | **2,360** | **5,780** | **22,300** | **0,670** |

MAE và RMSE tính bằng tỷ đồng. Cột CV chỉ tính trên nhóm ≤36 tỷ. Các cột holdout tính trên cùng 3.528 tin. Xem đầy đủ các cấu hình (gồm Lasso và bảng độ nhạy Boosting), cỡ mẫu và phân tích sai số trong [báo cáo mô hình](docs/model_report.md). Trong đối chiếu lịch sử về quy tắc nhãn, bỏ 45 tin bị cách ly khỏi holdout làm MAE của mô hình đã fit giảm từ 5,998 xuống 5,708 tỷ. Trên cùng 3.528 tin, huấn luyện lại cho MAE 5,780 tỷ. Khoảng bootstrap 95% của chênh lệch là từ −0,036 đến 0,176 tỷ. Đây là phép đối chiếu về nhãn, riêng với phép rà đơn giá cao trong báo cáo mô hình. Bảng độ nhạy cũng không có biến thể Boosting nào tốt hơn cấu hình chọn quá một sai số chuẩn. Chi tiết trong [kiểm tra tái lập](docs/reproducibility.md).

| Nguồn | Train | Holdout |
|---|---:|---:|
| CafeLand | 5.780 | 1.170 |
| Guland | 7.438 | 849 |
| Nhà Đất 24h | 6.109 | 1.509 |
| **Tổng** | **19.327** | **3.528** |

Tỷ lệ chia 80/20 được áp dụng theo cụm trước bước chọn holdout. Trong 24.069 tin ứng viên, 1.214 tin ở phía holdout chỉ khớp listing và không được dùng để tính sai số holdout.

## Chạy lại từ dữ liệu đã lưu

Dùng **Python 3.12**. Mở terminal ở thư mục gốc có `requirements.txt`. Trên Windows PowerShell, tạo môi trường và cài thư viện lần đầu.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Luồng chạy theo thứ tự **chuẩn hóa → 01 làm sạch → 02 EDA → 03 Modeling**. Mỗi bước đọc đầu ra của bước trước. Chạy lệnh chuẩn hóa ở thư mục gốc.

```powershell
.\.venv\Scripts\python.exe -m src.preprocessing.standardize
```

Sau đó mở từng notebook theo thứ tự trong bảng, chọn kernel của `.venv` và chạy **Run All** (VS Code hoặc `.\.venv\Scripts\python.exe -m jupyterlab`). Có thể dùng nbconvert để chạy cả ba notebook từ terminal.

```powershell
foreach ($nb in "01_data_cleaning", "02_exploratory_data_analysis", "03_modeling") {
  .\.venv\Scripts\python.exe -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 "notebooks\$nb.ipynb"
}
```

Trên Linux hoặc macOS, chạy từ thư mục gốc.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m src.preprocessing.standardize
.venv/bin/python -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 notebooks/01_data_cleaning.ipynb notebooks/02_exploratory_data_analysis.ipynb notebooks/03_modeling.ipynb
```

Notebook 03 chạy nhiều cấu hình qua 5 fold và thường là bước lâu nhất.

| Bước | Đầu vào | Đầu ra tái tạo được | Xem kết quả |
|---|---|---|---|
| Chuẩn hóa (`src.preprocessing.standardize`) | Sáu CSV trong `data/raw/<nguồn>/`: `listing_<nguồn>.csv` và `detail_<nguồn>.csv` của CafeLand, Guland, Nhà Đất 24h | `data/processed/bat_dong_san_processed.{parquet,csv,json,xlsx}`; `docs/tables/data_dictionary.xlsx`, `data_quality_report.xlsx`, `extraction_evidence.csv`, `format_comparison.xlsx` | Log trong terminal; hai workbook chất lượng và từ điển dữ liệu |
| [01 · Data Cleaning](notebooks/01_data_cleaning.ipynb) | `data/processed/bat_dong_san_processed.parquet` và CSV listing để đối chiếu | `data/cleaned/bat_dong_san_eda_cleaned.parquet`, `model_candidates.parquet`, `model_price_review.parquet`; `docs/tables/eda_audit_flags.csv.gz`, `cleaning_details.xlsx`, `eda_text_pairs.csv` | Bảng luồng lọc, rà giá và kiểm tra nhãn trong notebook; sheet `eda_filter_flow`, `eda_price_audit_summary`, `eda_label_checks` |
| [02 · Exploratory Data Analysis](notebooks/02_exploratory_data_analysis.ipynb) | Dữ liệu sạch, bảng audit và `eda_text_pairs.csv` | `docs/eda_report.md`, `docs/tables/eda_details.xlsx` | Biểu đồ trong notebook và [báo cáo EDA](docs/eda_report.md) |
| [03 · Modeling](notebooks/03_modeling.ipynb) | Dữ liệu sạch, tập ứng viên, bảng rà giá và bảng audit | `docs/model_report.md`; `docs/tables/model_validation_metrics.csv`, `model_holdout_metrics.csv`, `model_split_counts.csv`, `model_form_holdout_metrics.csv`, `model_details.xlsx`, `data_quality_review.csv`; `artifacts/price_model.joblib` | [Báo cáo mô hình](docs/model_report.md) và các bảng CSV |

**Tệp đầu vào.** Chỉ sáu CSV listing/detail trong `data/raw/` là đầu vào của luồng phân tích. `*.checkpoint.json` và `failed_urls.csv` là trạng thái của crawler, luồng phân tích không đọc. Nếu chỉ lấy mã nguồn từ Git, cần chép sáu CSV của đúng đợt dữ liệu vào các thư mục nguồn tương ứng trước khi chạy chuẩn hóa.

**Tệp tái tạo được.** Mọi tệp trong `data/processed/`, `data/cleaned/`, `docs/tables/`, cùng `docs/eda_report.md`, `docs/model_report.md` và `artifacts/price_model.joblib` được ghi lại khi chạy luồng. Ngoại lệ: các cột `review_*` trong `docs/tables/data_quality_review.csv` là nhận xét rà thủ công; notebook 03 giữ lại nhận xét đã điền theo ID khi chạy lại. README, tài liệu rà dữ liệu và tài liệu đối chiếu nằm ngoài đầu ra tự động. Thời gian benchmark và metadata tệp có thể thay đổi giữa các lần chạy.

Môi trường đối chiếu dùng Python 3.12.14, NumPy 2.5.5, pandas 2.2.3, SciPy 1.18.1, scikit-learn 1.9.1, joblib 1.6.0 và pyarrow 23.0.1. [requirements.txt](requirements.txt) khai báo dải phiên bản cài đặt và ghim scikit-learn cho artifact. Xem [kiểm tra tái lập](docs/reproducibility.md) để đối chiếu đầu ra.

## Xem kết quả

| Nội dung | Tệp minh chứng |
|---|---|
| Nguồn, schema và chất lượng dữ liệu | [Benchmark định dạng](docs/tables/format_comparison.xlsx), [từ điển dữ liệu](docs/tables/data_dictionary.xlsx) và [báo cáo chất lượng](docs/tables/data_quality_report.xlsx) |
| Quy tắc làm sạch, kiểm tra nhãn và phân tích | [Báo cáo EDA](docs/eda_report.md), [bảng EDA](docs/tables/eda_details.xlsx), [rà chất lượng tin đăng](docs/data_quality_trial.md) và [chi tiết làm sạch](docs/tables/cleaning_details.xlsx) |
| Mô hình và kiểm tra độ nhạy | [Validation](docs/tables/model_validation_metrics.csv), [holdout](docs/tables/model_holdout_metrics.csv), [số mẫu theo nguồn](docs/tables/model_split_counts.csv), [chẩn đoán](docs/tables/model_details.xlsx) |
| Dự đoán bằng form | [Chỉ số mô hình form](docs/tables/model_form_holdout_metrics.csv) |
| Tái lập | [Đối chiếu lần chạy](docs/reproducibility.md), [SHA-256 cho dữ liệu gốc và crawler](docs/outside_scope_sha256.txt) |

`src/scrapers/` chứa crawler theo nguồn và các tiện ích HTTP, phân trang, lưu CSV dùng chung. `src/preprocessing/` chứa quy tắc chuẩn hóa, kiểm tra chất lượng, kiểm tra nhãn và ghép cụm. `src/modeling/` chứa mã hóa đặc trưng, mô hình, phương pháp so sánh tin tương đồng và dự đoán.

## Demo ước tính giá rao

Demo dùng `artifacts/price_model.joblib` do notebook Modeling tạo.

```bash
python -m src.modeling.predict --demo
python -m src.modeling.predict --input can_nha.json
```

Tự tạo `can_nha.json` ở thư mục gốc với mã hóa UTF-8. Ví dụ sau dùng diện tích tính bằng m² và nhãn loại hình trong từ điển dữ liệu.

```json
{
  "area_m2": 326,
  "property_family": "Nhà thấp tầng",
  "ward_new": "Tân Định",
  "source": "CafeLand",
  "bedrooms": 5,
  "bathrooms": 6,
  "floors": 3,
  "legal_status_group": "Đã có sổ (hồng/đỏ)"
}
```

Cần có `area_m2` và `property_family`. Có thể thêm `district`, `ward_new`, số phòng, số tầng, pháp lý và nguồn. Artifact là Boosting huấn luyện cho đầu vào form, với **MAE 7,561 tỷ** và **R² 0,448** trên cùng holdout. Kết quả in ra là giá rao ước tính bằng tỷ đồng. Chỉ nạp artifact từ nguồn tin cậy và chạy với các phiên bản thư viện đã xác minh, hoặc huấn luyện lại trước khi dự đoán.

## Thu thập dữ liệu mới

```bash
python main.py --site cafeland --stage all --target 100
```

- `--site all` chạy CafeLand, Guland và Nhà Đất 24h. `--target` tính tổng số tin đã lưu. `--stage detail` đọc URL từ CSV listing. `--restart-listing` duyệt lại từ đầu và giữ CSV, còn `--retry-errors` cho phép thử lại các URL đã chạm ngưỡng lỗi.
- Mã thoát **1** báo listing chạy riêng hoặc bước tải chi tiết chưa đạt target, hoặc nguồn gặp điều kiện dừng bất thường. Xem số tin và lý do dừng trong log. Nếu phát hiện `pagination_loop`, crawler giữ dữ liệu đã thu. Khi chạy `all`, crawler tiếp tục xử lý các bước còn khả dụng và tổng hợp trạng thái.
- Crawler đọc `robots.txt`, giới hạn nhịp gửi yêu cầu và lưu tiến độ khi nguồn chặn hoặc yêu cầu xác minh. Với thông báo `Retry-After` của máy chủ, chờ theo thời gian được báo. Khi website đổi mẫu HTML hoặc trang kế tiếp lặp, kiểm tra log và CSV trước khi thu thêm.

Bộ dữ liệu dùng để tái lập có thể chứa thông tin liên hệ. Khi công bố dự án, dùng mã nguồn, báo cáo tổng hợp và biểu đồ tổng hợp đã kiểm tra. Với dữ liệu mẫu, notebook đã chạy hoặc bảng bằng chứng theo tin, cần rà nội dung và loại thông tin nhận dạng trước khi công bố.
