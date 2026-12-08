# Tái lập kết quả trên dữ liệu đã lưu

## Môi trường và cách chạy

Ngày 30/11/2026, hai bản sao độc lập của ZIP được chạy trên cùng snapshot và môi trường Linux với Python 3.12.14, NumPy 2.5.5, pandas 2.2.3, SciPy 1.18.1, scikit-learn 1.9.1, joblib 1.6.0 và pyarrow 23.0.1. Cả hai lượt chạy `python -m src.preprocessing.standardize`, rồi thực thi theo thứ tự ba notebook. Các cell dùng IPython 9.19.1, lưu output vào notebook và qua kiểm tra cấu trúc nbformat. Môi trường kiểm tra chặn kết nối TCP và IPC khi khởi tạo kernel riêng cho nbconvert.

| Bước | Bản ZIP trước chỉnh sửa | Bản bàn giao |
|---|---|---|
| Chuẩn hóa | Hoàn tất với 29.572 dòng × 31 biến. Bốn định dạng đọc lại khớp. | Hoàn tất. Chạy lại sau khi cập nhật mô tả trong từ điển dữ liệu và báo cáo chất lượng. Đầu vào dạng Parquet của notebook khớp SHA-256. |
| Làm sạch, EDA, Modeling | Hoàn tất 89 cell mã trong ba notebook. | Hoàn tất 89 cell mã. EDA lưu 14 hình Matplotlib và 3 biểu đồ Plotly. |
| Giải phụ thuộc | `requirements.txt` giữ nguyên. `pip install --dry-run -r requirements.txt` hoàn tất trong môi trường kiểm tra. | Cùng yêu cầu phiên bản |
| Kiểm tra khởi động CLI | Trợ giúp crawler, trợ giúp chuẩn hóa, dự đoán mẫu và nhập JSON đều chạy được. | Cả bốn lệnh chạy được. Crawler được kiểm tra ở chế độ trợ giúp. |

## Đối chiếu đầu ra

| Nhóm đầu ra | So sánh hai lượt kiểm tra |
|---|---|
| Bốn Parquet | Khớp SHA-256 và khớp kiểu cột, giá trị, thứ tự dòng. Bản lưu trong ZIP gốc khớp dữ liệu và dùng metadata pandas 2.3.3. Hai lượt kiểm tra dùng pandas 2.2.3. |
| Bảng chỉ số và số mẫu | Các CSV validation, holdout, form và số mẫu theo nguồn khớp SHA-256 với cả ZIP gốc. |
| Kiểm tra chất lượng và EDA | Payload bảng audit gzip, CSV bằng chứng, CSV nhận xét rà và giá trị các bảng EDA khớp giữa hai lượt. Excel benchmark ghi thời gian đo mới. Từ điển và báo cáo chất lượng có cập nhật mô tả nguồn và khóa nghi trùng. |
| Báo cáo mô hình | Các giá trị và bảng khớp giữa hai lượt. Câu mô tả ba tin ở phép rà đơn giá cao được làm rõ để phân biệt với phép đối chiếu nhãn lịch sử. |
| Artifact form | Khớp SHA-256 giữa hai lượt chạy. Tệp trong ZIP gốc khác byte với hai lần tái huấn luyện. Dự đoán của cả ba artifact khớp trên từng tin của 3.528 tin holdout. CLI công bố 25,91 tỷ trên bản trước chỉnh sửa và 25,91 tỷ trên bản cuối với cùng ví dụ. |

Các nhận xét rà thủ công có sẵn được giữ theo ID. Hai lượt dùng cùng quy tắc chuẩn hóa, lọc mẫu, phân cụm, chia train và holdout, đặc trưng và cấu hình mô hình. Benchmark đọc/ghi định dạng ghi nhận thời gian từng lượt trên cùng máy.

## SHA-256 của dữ liệu gốc và chương trình thu thập

Đối chiếu 11 tệp trong `data/raw/`, 11 mô-đun trong `src/scrapers/` và `.gitignore` qua SHA-256. Kết quả có trong [outside_scope_sha256.txt](outside_scope_sha256.txt). Từ thư mục gốc, dùng `sha256sum -c docs/outside_scope_sha256.txt` trên Linux để kiểm tra. Trong PowerShell, dùng `Get-FileHash -Algorithm SHA256 data/raw/cafeland/detail_cafeland.csv` và đối chiếu với dòng tương ứng.

## Lịch sử đối chiếu quy tắc nhãn

Lần đo trên snapshot trước khi bổ sung quy tắc nhãn được lưu trong ZIP gốc ngày 28/11/2026. Bảng dưới giữ mốc lịch sử để phân biệt tác động của dữ liệu với tác động của lần dọn mã hiện tại.

| Phương án lịch sử | Holdout | MAE (tỷ đồng) | RMSE (tỷ đồng) | R² |
|---|---:|---:|---:|---:|
| Train cũ, holdout cũ | 3.573 | 5,998 | 23,748 | 0,637 |
| Train cũ, giữ đúng các tin của holdout mới | 3.528 | 5,708 | 22,000 | 0,679 |
| Train mới, holdout mới | 3.528 | 5,780 | 22,300 | 0,670 |

Trong phép đối chiếu lịch sử, việc cách ly 45 tin làm MAE mô hình cũ giảm 0,290 tỷ. Huấn luyện lại làm MAE tăng 0,072 tỷ trên cùng tập tin. Khoảng bootstrap 95% của lần đo lịch sử từ −0,036 đến 0,176 tỷ đồng chứa 0. Phép so sánh trước–sau trong `model_report.md` dùng nhóm rà đơn giá cao đã lưu ở `model_price_review.parquet` và có phạm vi khác.

## Giới hạn đánh giá

Holdout của đợt thu đã được xem khi rà nhãn giá và địa bàn. Sai số trên holdout là kết quả chẩn đoán. Cần đợt thu độc lập để đánh giá khả năng khái quát. Việc chạy lại từ snapshot xác nhận đường dẫn dữ liệu và mô hình hóa. Khả năng thu dữ liệu từ các website tại thời điểm hiện tại cần được kiểm tra ở một đợt thu mới.

## Danh mục tệp trong bản bàn giao

| Tệp thêm hoặc sửa so với bản trước khi rà soát | Đường dẫn |
|---|---|
| Thêm | `docs/outside_scope_sha256.txt` |
| Sửa hoặc xuất lại | `README.md` |
| Sửa hoặc xuất lại | `artifacts/price_model.joblib` |
| Sửa hoặc xuất lại | `data/cleaned/bat_dong_san_eda_cleaned.parquet` |
| Sửa hoặc xuất lại | `data/cleaned/model_candidates.parquet` |
| Sửa hoặc xuất lại | `data/cleaned/model_price_review.parquet` |
| Sửa hoặc xuất lại | `data/processed/bat_dong_san_processed.parquet` |
| Sửa hoặc xuất lại | `data/processed/bat_dong_san_processed.xlsx` |
| Sửa hoặc xuất lại | `docs/model_report.md` |
| Sửa hoặc xuất lại | `docs/reproducibility.md` |
| Sửa hoặc xuất lại | `docs/tables/cleaning_details.xlsx` |
| Sửa hoặc xuất lại | `docs/tables/data_dictionary.xlsx` |
| Sửa hoặc xuất lại | `docs/tables/data_quality_report.xlsx` |
| Sửa hoặc xuất lại | `docs/tables/eda_audit_flags.csv.gz` |
| Sửa hoặc xuất lại | `docs/tables/eda_details.xlsx` |
| Sửa hoặc xuất lại | `docs/tables/format_comparison.xlsx` |
| Sửa hoặc xuất lại | `docs/tables/model_details.xlsx` |
| Sửa hoặc xuất lại | `notebooks/01_data_cleaning.ipynb` |
| Sửa hoặc xuất lại | `notebooks/02_exploratory_data_analysis.ipynb` |
| Sửa hoặc xuất lại | `notebooks/03_modeling.ipynb` |
| Sửa hoặc xuất lại | `src/preprocessing/data_dictionary.py` |
| Sửa hoặc xuất lại | `src/preprocessing/quality_report.py` |
| Sửa hoặc xuất lại | `src/preprocessing/standardize.py` |
| Sửa | `main.py` |
