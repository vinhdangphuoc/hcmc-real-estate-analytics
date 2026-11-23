# Phân tích và dự đoán giá rao bất động sản TP.HCM

Dự án khảo sát **giá rao nhà thấp tầng, căn hộ và đất ở** từ CafeLand, Guland và Nhà Đất 24h. Mục tiêu là giúp người phân tích thị trường so sánh các tin tương đồng, phát hiện tin cần kiểm tra thêm và ước tính mức giá rao tham chiếu. Biến mục tiêu là `price_vnd` (VND), được quy đổi sang tỷ đồng khi mô hình hóa và báo cáo. Dữ liệu quan sát là tin đăng, nên kết quả chỉ áp dụng cho giá rao trong phạm vi mẫu.

- **29.572 tin × 31 biến** sau chuẩn hóa, còn **29.567 tin** sau lọc phạm vi và URL trùng. Tập ứng viên mở rộng gồm **24.298 tin**.
- **19.510 tin train và 3.573 tin holdout**, chia theo cụm nghi trùng. Boosting với đặc trưng tiền thuê và TF-IDF đạt **MAE 5,998 tỷ đồng**, **MedAE 1,237 tỷ**, **RMSE 23,748 tỷ** và **R² 0,637**.
- **Giá cao cần chuyển sang rà soát riêng.** MAE là **2,459 tỷ** với 3.273 tin giá rao ≤36 tỷ và **44,603 tỷ** với 300 tin trên ngưỡng. Hai nhóm được phân theo giá rao đã biết khi đánh giá.

## Câu hỏi phân tích

| Câu hỏi | Kết quả và ứng dụng |
|---|---|
| Có thể so sánh giá giữa nguồn và địa bàn như thế nào? | Với nhà thấp tầng, trung vị giá tổng CafeLand cao hơn Guland 11,6%, còn chênh lệch trung vị đơn giá là 3,9%. So sánh trong cùng loại hình, địa bàn và khoảng diện tích, kèm số tin và độ phủ đơn giá. |
| Dấu hiệu nào ảnh hưởng đến cách đọc dữ liệu? | Mẫu có tín hiệu bán gồm 18.092 tin. Thêm 6.206 tin chỉ khớp vào danh sách URL thu thập làm trung vị giá đất ở CafeLand giảm từ 4,70 xuống 4,20 tỷ. Dùng mẫu có tín hiệu bán để đối chiếu kết luận từ mẫu mở rộng. |
| Mô hình cải thiện bao nhiêu so với mốc tham chiếu? | MAE holdout giảm từ 13,064 xuống 5,998 tỷ đồng so với trung vị train, khoảng 54%. Sai số thay đổi mạnh theo nguồn, khoảng giá và mức đầy đủ địa bàn. Dùng ước tính để sàng lọc và đối chiếu tin tương đồng. |

## Thiết kế phân tích và đánh giá

1. **Chuẩn hóa và kiểm tra chất lượng.** Dùng Pandas để hợp nhất schema, lưu nguồn và URL để truy vết. Các phép chuẩn hóa số và tính đơn giá dùng NumPy. Ghi riêng bằng chứng trích thuộc tính từ mô tả. So sánh tốc độ đọc/ghi và dung lượng CSV, JSON, Parquet và Excel.
2. **Làm sạch và EDA.** Phân biệt thông tin thiếu với thông tin không áp dụng, ví dụ số phòng của đất ở. Phân tích dữ liệu thiếu theo nguồn và loại hình, gắn cờ giá và địa chỉ cần rà, đối chiếu độ nhạy trước ngoại lai và mẫu chỉ khớp listing. Notebook có biểu đồ phân phối, tương quan, so sánh giá theo nhóm và biểu đồ Plotly tương tác.
3. **Mô hình hóa.** Chia theo cụm nghi trùng trước khi học các bước tiền xử lý. Median điền thiếu, mã hóa địa bàn và TF-IDF/Ridge học trong phần train tương ứng. Điểm văn bản đưa vào Boosting ở tập train được tính ngoài fold con theo cụm. Loại đơn giá suy ra từ target khỏi bộ đặc trưng và che số, đơn vị giá cùng thông tin liên hệ dạng số trong văn bản.
4. **Chọn và kiểm tra mô hình.** So sánh mốc trung vị, Ridge, Lasso và Boosting bằng 5 fold theo cụm. Chọn cấu hình theo MAE CV trên nhóm ≤36 tỷ và quy tắc một sai số chuẩn. Kiểm tra thêm VIF, learning curve, sai số theo nguồn/loại hình/khoảng giá và phương pháp so sánh tin tương đồng. Tập holdout đã được xem trong quá trình rà chất lượng giá và địa bàn, nên chỉ số dưới đây là đánh giá chẩn đoán trên cùng đợt dữ liệu. Cần đợt dữ liệu độc lập để đo khả năng khái quát.

| Cấu hình | MAE CV ≤36 tỷ | MAE holdout | RMSE holdout | R² holdout |
|---|---:|---:|---:|---:|
| Mốc trung vị từ train | 5,470 | 13,064 | 40,529 | −0,057 |
| Ridge có tiền thuê | 3,225 | 8,242 | 36,174 | 0,158 |
| Boosting có tiền thuê | 2,931 | 6,892 | 27,410 | 0,516 |
| Boosting có tiền thuê và TF-IDF | **2,473** | **5,998** | **23,748** | **0,637** |

MAE và RMSE tính bằng tỷ đồng. Cột CV chỉ tính trên nhóm ≤36 tỷ. Các cột holdout tính trên cùng 3.573 tin. Xem đầy đủ các cấu hình (gồm Lasso), cỡ mẫu và phân tích sai số trong [báo cáo mô hình](docs/model_report.md).

## Chạy lại từ dữ liệu đã lưu

Dùng **Python 3.12**. Mở terminal ở thư mục gốc có `requirements.txt`. Trên Windows PowerShell, tạo môi trường và cài thư viện lần đầu.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Với dữ liệu CSV đã lưu trong `data/raw/`, bắt đầu từ bước chuẩn hóa.

```powershell
.\.venv\Scripts\python.exe -m src.preprocessing.standardize
```

Sau khi chuẩn hóa xong, mở từng notebook theo thứ tự dưới đây, chọn kernel của `.venv` và chạy **Run All**. Có thể dùng VS Code hoặc mở JupyterLab bằng lệnh `.\.venv\Scripts\python.exe -m jupyterlab`.

| Bước | Đầu vào | Đầu ra tái tạo |
|---|---|---|
| Chuẩn hóa | Cặp CSV listing/detail từ ba nguồn trong `data/raw/` | `data/processed/bat_dong_san_processed.parquet` và các bản CSV, JSON, Excel. Sinh thêm `data_dictionary.xlsx`, `data_quality_report.xlsx`, `extraction_evidence.csv` và `format_comparison.xlsx` trong `docs/tables/`. |
| [01 · Data Cleaning](notebooks/01_data_cleaning.ipynb) | Dữ liệu đã chuẩn hóa và CSV listing để đối chiếu | `data/cleaned/bat_dong_san_eda_cleaned.parquet`, `model_candidates.parquet`, `model_price_review.parquet` và các bảng kiểm tra trong `docs/tables/`. |
| [02 · Exploratory Data Analysis](notebooks/02_exploratory_data_analysis.ipynb) | Dữ liệu sạch, tập ứng viên và bảng cờ | Biểu đồ trong notebook, `docs/eda_report.md`, `docs/tables/eda_details.xlsx` và `eda_text_pairs.csv` trong cùng thư mục bảng. |
| [03 · Modeling](notebooks/03_modeling.ipynb) | Dữ liệu sạch, ứng viên, bảng rà giá và cờ EDA | `docs/model_report.md`, bốn CSV đánh giá trong `docs/tables/`, `model_details.xlsx`, danh sách rà chất lượng và `artifacts/price_model.joblib`. |

Dùng bộ dữ liệu trong bản bàn giao để chạy lại toàn bộ. Nếu chỉ lấy mã nguồn từ Git, cần chép sáu CSV listing/detail của đúng đợt dữ liệu vào các thư mục nguồn tương ứng trước khi chạy chuẩn hóa. Checkpoint và sổ URL lỗi là trạng thái của crawler. Khi chạy lại trên cùng dữ liệu, giữ `docs/tables/data_quality_review.csv` nếu cần bảo toàn các ô nhận xét đã điền. Thời gian benchmark và metadata Excel có thể thay đổi theo môi trường chạy.

Môi trường đối chiếu dùng Python 3.12.14, NumPy 2.5.5, pandas 2.3.3, SciPy 1.18.1, scikit-learn 1.9.1 và joblib 1.6.0. [requirements.txt](requirements.txt) khai báo dải phiên bản cài đặt và ghim scikit-learn cho artifact. Xem [kiểm tra tái lập](docs/reproducibility.md) để đối chiếu đầu ra.

## Xem kết quả

| Nội dung | Tệp minh chứng |
|---|---|
| Nguồn, schema và chất lượng dữ liệu | [Benchmark định dạng](docs/tables/format_comparison.xlsx), `data_dictionary.xlsx` và `data_quality_report.xlsx` |
| Quy tắc làm sạch và phân tích | [Báo cáo EDA](docs/eda_report.md), [bảng EDA](docs/tables/eda_details.xlsx), [thử nghiệm chất lượng mẫu](docs/data_quality_trial.md) và `cleaning_details.xlsx` |
| Mô hình và kiểm tra độ nhạy | [Validation](docs/tables/model_validation_metrics.csv), [holdout](docs/tables/model_holdout_metrics.csv), [số mẫu theo nguồn](docs/tables/model_split_counts.csv), [chẩn đoán](docs/tables/model_details.xlsx) |
| Demo nhập tay | [Chỉ số mô hình form](docs/tables/model_form_holdout_metrics.csv) |

Các bảng rà chi tiết theo tin có trong `docs/tables/` của bản bàn giao hoặc được tạo lại khi chạy pipeline.

`src/scrapers/` chứa crawler theo nguồn và các tiện ích HTTP, phân trang, lưu CSV dùng chung. `src/preprocessing/` chứa quy tắc chuẩn hóa, kiểm tra chất lượng và ghép cụm. `src/modeling/` chứa mã hóa đặc trưng, mô hình, phương pháp so sánh tin tương đồng và dự đoán.

## Demo ước tính giá rao

Demo dùng `artifacts/price_model.joblib` từ bản bàn giao hoặc do notebook Modeling tạo.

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

Cần có `area_m2` và `property_family`. Có thể thêm `district`, `ward_new`, số phòng, số tầng, pháp lý và nguồn. Demo đóng gói Boosting huấn luyện cho đầu vào form, với **MAE 7,843 tỷ** và **R² 0,412** trên cùng holdout. Kết quả in ra là giá rao ước tính bằng tỷ đồng. Dùng artifact của dự án từ nguồn tin cậy và chạy với các phiên bản thư viện đã xác minh hoặc huấn luyện lại trước khi dự đoán.

## Thu thập dữ liệu mới

```bash
python main.py --site cafeland --stage all --target 100
python main.py --site batdongsan --stage listing --target 10
```

- `--site all` chạy cả bốn nguồn. `--target` tính tổng số tin đã lưu. `--stage detail` đọc URL từ CSV listing. `--restart-listing` duyệt lại từ đầu và giữ CSV, còn `--retry-errors` cho phép thử lại các URL đã chạm ngưỡng lỗi.
- Mã thoát **1** báo listing chạy riêng hoặc bước tải chi tiết chưa đạt target, hoặc nguồn gặp điều kiện dừng bất thường. Xem số tin và lý do dừng trong log. Ví dụ CafeLand dừng ở `78/100` vì `pagination_loop` sẽ trả mã **1** và giữ dữ liệu đã thu. Khi chạy `all`, crawler tiếp tục xử lý các bước còn khả dụng và tổng hợp trạng thái.
- Crawler đọc `robots.txt`, giới hạn nhịp gửi yêu cầu và lưu tiến độ khi nguồn chặn hoặc yêu cầu xác minh. Với thông báo `Retry-After` của máy chủ, chờ theo thời gian được báo. Khi website đổi mẫu HTML hoặc trang kế tiếp lặp, kiểm tra log và CSV trước khi thu thêm.
- Batdongsan.vn là nguồn mở rộng. Khi có kết quả, listing và detail được ghi riêng vào `data/raw/batdongsan/listing_batdongsan_vn.csv` và `data/raw/batdongsan/detail_batdongsan_vn.csv`. Các bảng và chỉ số trên README dùng bộ ba nguồn CafeLand, Guland và Nhà Đất 24h.

Bản dữ liệu dùng để tái lập có thể chứa thông tin liên hệ. Khi chia sẻ portfolio, dùng mã nguồn, báo cáo tổng hợp và biểu đồ tổng hợp đã kiểm tra. Với dữ liệu mẫu, notebook đã chạy hoặc bảng bằng chứng theo tin, cần rà nội dung và loại thông tin nhận dạng trước khi công bố.
