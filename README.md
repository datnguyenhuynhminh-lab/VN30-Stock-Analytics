========================================================================
DỰ ÁN: PHÂN TÍCH & QUẢN TRỊ DANH MỤC ĐẦU TƯ CHỨNG KHOÁN VIỆT NAM (VN30)
========================================================================

1. GIỚI THIỆU
-------------
Dự án này là một hệ thống hoàn chỉnh tích hợp các phương pháp định lượng để phân tích thị trường chứng khoán. Các tính năng chính bao gồm:
- Tự động tải và cập nhật dữ liệu lịch sử (VN30 & VNINDEX).
- Tiền xử lý, làm sạch dữ liệu và tính toán lợi suất.
- Phân tích thống kê mô tả (EDA) và trực quan hóa tương quan.
- Dự báo xu hướng lợi suất bằng mô hình ARIMA.
- Định giá tài sản vốn (CAPM) để ước lượng hệ số Beta.
- Xây dựng danh mục đầu tư (Low Beta vs High Beta) và đánh giá hiệu suất.
- Giao diện Web Dashboard (Dash) tương tác trực quan.

2. YÊU CẦU HỆ THỐNG
-------------------
- Ngôn ngữ: Python 3.8 trở lên.
- Kết nối Internet (để tải dữ liệu mới từ API vnstock).

3. CÀI ĐẶT THƯ VIỆN
-------------------
Trước khi chạy chương trình, vui lòng cài đặt các thư viện phụ thuộc. 
Mở Terminal (hoặc Command Prompt) tại thư mục dự án và chạy lệnh:

Cách 1 (Khuyến nghị):
pip install -r requirements.txt

Cách 2 (Cài thủ công):
pip install pandas numpy vnstock matplotlib seaborn plotly statsmodels dash dash-bootstrap-components

4. CẤU TRÚC THƯ MỤC
-------------------
Dự án được tổ chức như sau:

[Thư mục gốc]
 |-- code/                    # Chứa các file mã nguồn (.py)
 |-- data/                    # Thư mục chứa dữ liệu
      |-- raw/                # Dữ liệu thô (Đã có sẵn dữ liệu mẫu)
      |-- processed/          # Dữ liệu sau khi làm sạch
      |-- capm/               # Kết quả ước lượng Beta
      |-- models/             # Các mô hình ARIMA đã huấn luyện
      |-- reports/            # Báo cáo kết quả (CSV & Hình ảnh)
 |-- README.txt               # Hướng dẫn sử dụng

5. HƯỚNG DẪN SỬ DỤNG (QUY TRÌNH CHẠY)
-------------------------------------
QUAN TRỌNG: Vui lòng thực hiện theo đúng thứ tự các bước dưới đây.

BƯỚC 1: Thu thập dữ liệu (CÓ THỂ BỎ QUA)
   > Chạy file: 01_data_collection.py
   - Mục đích: Tải dữ liệu giá lịch sử 5 năm mới nhất từ API.
   - Output: Cập nhật file .csv vào thư mục 'data/raw/'.
   
   *** LƯU Ý ĐẶC BIỆT ***: 
   Nếu script này gặp lỗi (do mạng, lỗi API vnstock) hoặc bạn muốn chạy nhanh, hãy BỎ QUA Bước 1 và chuyển thẳng sang Bước 2.
   -> Dự án đã cung cấp sẵn dữ liệu thô đầy đủ trong thư mục 'data/raw/' để đảm bảo bạn luôn có thể chạy được các bước tiếp theo.

BƯỚC 2: Xử lý dữ liệu (BẮT BUỘC)
   > Chạy file: 02_data_processing.py
   - Mục đích: Đọc dữ liệu từ 'data/raw/', sửa lỗi giá 0, xử lý biên độ trần/sàn và tính toán lợi suất.
   - Output: Tạo các file dữ liệu sạch trong 'data/processed/'.
   - Lưu ý: Bước này là nền tảng cho tất cả các bước sau.

BƯỚC 3: Phân tích Khám phá - EDA (Tùy chọn)
   > Chạy file: 02b_eda_report.py
   - Mục đích: Xem thống kê mô tả và Heatmap tương quan giữa các cổ phiếu.
   - Output: Lưu báo cáo vào 'data/reports/'.

BƯỚC 4: Dự báo chuỗi thời gian - ARIMA
   > Chạy file: 03_arima_forecasting.py
   - Mục đích: Huấn luyện mô hình và dự báo lợi suất tháng kế tiếp.
   - Output: Lưu model vào 'data/models/' và kết quả dự báo vào 'data/reports/forecasts/'.
   - Thời gian chạy: Có thể mất vài phút để tối ưu tham số cho 30 mã.

BƯỚC 5: Tính toán CAPM & Beta
   > Chạy file: 04_capm_beta_estimation.py
   - Mục đích: Chạy hồi quy OLS để tính Beta và Alpha.
   - Output: Lưu file kết quả vào 'data/capm/'.

BƯỚC 6: Xây dựng & Đánh giá Danh mục
   > Chạy file: 05_portfolio_evaluation.py
   - Mục đích: Phân loại danh mục Ổn định/Mạo hiểm và so sánh hiệu suất với VNINDEX.
   - Output: Lưu báo cáo và biểu đồ tăng trưởng vào 'data/reports/portfolio/'.

BƯỚC 7: Khởi chạy Dashboard
   > Chạy file: app.py
   - Mục đích: Hiển thị toàn bộ kết quả trên giao diện Web.
   - Cách dùng: 
     1. Chạy file xong, Terminal sẽ hiện địa chỉ (thường là http://127.0.0.1:8050/).
     2. Mở trình duyệt web và truy cập địa chỉ trên.
     3. Để tắt Dashboard, quay lại Terminal và nhấn tổ hợp phím Ctrl + C.

6. GHI CHÚ & KHẮC PHỤC LỖI
--------------------------
- Lỗi thư viện: Nếu báo "ModuleNotFoundError", hãy chạy lại phần cài đặt thư viện (Mục 3).
- Dữ liệu có sẵn: Thư mục 'data/raw/' mặc định đã chứa dữ liệu của VN30 và VNINDEX. Bạn không bắt buộc phải chạy Bước 1 nếu chỉ muốn kiểm tra thuật toán phân tích.
