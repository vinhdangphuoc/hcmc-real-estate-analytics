# Tái lập kết quả phân tích giá rao

Đợt đối chiếu ngày 23/11/2026 sử dụng cùng ảnh chụp CafeLand, Guland và Nhà Đất 24h. Bản nguồn có SHA-256 `c896c64e816ebf71a39b93cb7be4dc4f9afd11a566c5883d13e61f2fde03075f`. Mười một tệp dưới `data/raw/` gồm sáu CSV đầu vào và năm tệp trạng thái thu thập.

## Các bước kiểm tra

1. Chạy chuẩn hóa trên bản sao và thực thi các cell mã của ba notebook bằng IPython, theo thứ tự làm sạch, EDA và mô hình hóa. Môi trường dùng Python 3.12.14 và scikit-learn 1.9.1.
2. Xóa riêng CSV holdout trước lượt kiểm tra. So sánh bảng tạo mới với bảng mốc theo khóa mô hình, phân nhóm và nhóm. Đối chiếu SHA-256 cho dữ liệu gốc và Parquet, cùng payload sau giải nén đối với bảng cờ gzip.
3. Chạy demo và JSON nhập tay để kiểm tra đường dẫn dự đoán từ artifact.
4. Kiểm tra các đường dẫn tương đối từ README và khả năng khởi động CLI từ bản Git cục bộ. Sáu CSV đầu vào cần lấy từ bản bàn giao để tái lập toàn bộ dữ liệu.

## Kết quả trên bộ dữ liệu đã lưu

| Kiểm tra | Kết quả |
|---|---|
| Thực thi | Chuẩn hóa hoàn tất, 88 cell mã chạy thành công (21 làm sạch, 38 EDA, 29 modeling). |
| Dữ liệu và đầu ra nhị phân | 11 tệp raw, 4 Parquet và artifact form khớp SHA-256. Payload của bảng cờ gzip cũng khớp. |
| CSV mô hình | Holdout được tạo mới và khớp từng byte với mốc. Ba bảng CV, chia tập và form khớp nội dung. Danh sách rà 1.480 dòng khớp nội dung. |
| Excel | Nội dung 5 workbook phân tích khớp. Hai sheet đo thời gian/hiệu năng của workbook benchmark biến động khi đo lại. |
| Mô hình chính | Holdout 3.573 tin, MAE 5,998 tỷ đồng, MedAE 1,237 tỷ, RMSE 23,748 tỷ và R² 0,637. |
| CLI | 5 kiểm thử ngoại tuyến đã đạt trước khi đóng gói. Chạy demo và JSON tương ứng đều trả 26,77 tỷ đồng. |

| Nguồn | Train | Holdout |
|---|---:|---:|
| CafeLand | 5.819 | 1.184 |
| Guland | 7.441 | 849 |
| Nhà Đất 24h | 6.250 | 1.540 |
| **Tổng** | **19.510** | **3.573** |

Đây là lần đối chiếu kết quả trên cùng đợt dữ liệu. Cần dữ liệu thu ở một đợt độc lập để đo khả năng khái quát. Trạng thái crawler được kiểm tra ngoại tuyến, gồm tình huống CafeLand dừng do lặp phân trang ở 78/100. Các notebook được kiểm tra ở cấp thực thi IPython.

## Kiểm soát chất lượng mã nguồn và tài liệu

Các lựa chọn dưới đây được duy trì để thuận tiện cho việc chạy lại và đối chiếu kết quả. Chúng mô tả **cấu trúc và cách sử dụng phiên bản bàn giao**, không thay thế cho việc kiểm thử trên dữ liệu độc lập.

| Thành phần | Quy tắc và lý do kỹ thuật |
|---|---|
| Chuẩn hóa và thu thập | Giữ các nhánh xử lý khi đọc Parquet, giới hạn giá trị số, và cơ chế dự phòng HTTP. Các nguồn có parser riêng và cùng sử dụng quy trình lưu, kiểm tra trạng thái, và xử lý lỗi. |
| Làm sạch và EDA | Duy trì các bảng chứng cứ, cờ chất lượng và thống kê theo nhóm để truy vết từng quyết định. Những phép tính trung gian không cần thiết không phải là đầu ra công bố. |
| Đánh giá mô hình | Bảng validation, holdout, phân chia mẫu và phân tích sai số được lưu trong `docs/tables/`. Biểu đồ học, VIF và phân tích theo nhóm hỗ trợ giải thích giới hạn của chỉ số tổng hợp. |
| Kết quả tái lập | Có thể tạo lại bảng holdout từ notebook; CSV được ghi theo mã hóa UTF-8 BOM để dễ mở bằng Excel. Dữ liệu và phiên bản thư viện phải phù hợp với bộ dữ liệu đã lưu. |
| Tài liệu và giao diện | README chỉ rõ đầu vào, đầu ra và lệnh chạy. Các nhãn, đơn vị giá và tham số demo phải thống nhất với mã nguồn; thông tin về giá và ngưỡng sàng lọc là quy tắc thực nghiệm của dự án. |
| Tệp phát sinh | Bỏ qua bytecode `.pyc`, `__pycache__` và môi trường `.venv` khi quản lý phiên bản; các tệp này không phải dữ liệu hoặc kết quả nghiên cứu. |

### Giới hạn của phép đối chiếu

Việc khớp đầu ra trên cùng ảnh chụp dữ liệu không chứng minh mô hình có độ chính xác tương tự trên tin đăng ở thời điểm khác. Bảng thời gian đọc/ghi phụ thuộc phần cứng, hệ điều hành và bộ nhớ đệm; vì vậy cần so sánh về phương pháp và kiểm tra nội dung dữ liệu đọc lại, không đòi hỏi thời gian đo phải giống hệt. Các tệp dữ liệu thô có thể chứa thông tin liên hệ; cần rà soát trước khi đưa lên repository công khai.
