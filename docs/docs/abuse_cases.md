# Các tình huống lạm dụng (Abuse Cases) - SafeSubmit

### AC-01: Xem trộm bài nộp và điểm của sinh viên khác (IDOR)
- **Ai:** Sinh viên có ý đồ gian lận.
- **Mục đích:** Đọc mã nguồn hoặc xem điểm bài làm của bạn cùng lớp.
- **Các bước:** Đăng nhập bằng tài khoản sinh viên của mình, truy cập `/submission/1`, sau đó đổi tham số ID trên URL thành `/submission/2`.
- **Hậu quả:** Lộ bài làm cá nhân, mất công bằng trong đánh giá học phần.
- **Biện pháp dự kiến:** Kiểm tra quyền sở hữu bài nộp hoặc vai trò giảng viên tại mọi endpoint truy xuất bài nộp (SR02, Lab 5).

### AC-02: Chiếm quyền điều khiển bằng SQL Injection khi đăng nhập
- **Ai:** Kẻ tấn công từ Internet hoặc sinh viên có ý đồ xấu.
- **Mục đích:** Đăng nhập trái phép vào tài khoản giảng viên để sửa điểm toàn lớp.
- **Các bước:** Nhập chuỗi `' OR 1=1 --` vào ô tên đăng nhập trên biểu mẫu đăng nhập.
- **Hậu quả:** Bỏ qua bước xác thực mật khẩu, chiếm quyền quản trị và làm sai lệch toàn bộ bảng điểm.
- **Biện pháp dự kiến:** Sử dụng truy vấn tham số hóa (parameterized queries) cho toàn bộ lệnh SQL (SR03, Lab 4).

### AC-03: Tải lên tệp thực thi độc hại (Web Shell / Path Traversal)
- **Ai:** Kẻ tấn công có tài khoản sinh viên.
- **Mục đích:** Thực thi mã từ xa trên máy chủ hoặc ghi đè tệp hệ thống.
- **Các bước:** Đổi tên tệp mã độc thành `../safesubmit_v0.py` hoặc tải lên tệp `.py`/`.html` qua chức năng nộp bài.
- **Hậu quả:** Chiếm quyền kiểm soát máy chủ, đánh cắp cơ sở dữ liệu.
- **Biện pháp dự kiến:** Chỉ cho phép định dạng tệp an toàn (whitelist), giới hạn dung lượng và sinh tên tệp UUID mới trên máy chủ (SR04, Lab 6).

### AC-04: Sửa điểm vượt ngưỡng hoặc điểm âm
- **Ai:** Tài khoản giảng viên bị chiếm đoạt hoặc người dùng gửi request giả mạo.
- **Mục đích:** Gán điểm bất thường (ví dụ 1000 điểm hoặc -50 điểm) gây lỗi hệ thống tính điểm.
- **Các bước:** Chặn gói tin HTTP POST của chức năng chấm điểm và sửa tham số `score=9999`.
- **Hậu quả:** Sai lệch dữ liệu điểm tổng kết, làm hỏng tính toàn vẹn báo cáo.
- **Biện pháp dự kiến:** Kiểm tra ràng buộc miền giá trị `[0, 10]` ở phía máy chủ trước khi lưu vào CSDL (SR05, Lab 3).

### AC-05: Tấn công giả mạo yêu cầu liên trang (CSRF) để đổi điểm
- **Ai:** Sinh viên có ý đồ gian lận.
- **Mục đích:** Lừa giảng viên tự động chấm điểm tối đa cho bài của mình khi giảng viên đang đăng nhập.
- **Các bước:** Gửi một đường link chứa mã HTML tự động gửi form POST tới `/grade` cho giảng viên mở trên cùng trình duyệt đang có phiên đăng nhập.
- **Hậu quả:** Điểm số bị thay đổi trái phép mà giảng viên không hề hay biết.
- **Biện pháp dự kiến:** Tích hợp mã xác thực CSRF token ngẫu nhiên cho mọi biểu mẫu thay đổi dữ liệu (SR06, Lab 5).

### AC-06: Thực thi mã từ xa qua tệp nhập sao lưu (Insecure Deserialization)
- **Ai:** Kẻ tấn công chiếm được quyền quản trị hoặc tải lên tệp backup giả mạo.
- **Mục đích:** Chạy lệnh hệ điều hành trên máy chủ thông qua tính năng khôi phục dữ liệu.
- **Các bước:** Tạo tệp sao lưu chứa payload độc hại (như pickle/YAML không an toàn) và tải lên chức năng nhập sao lưu.
- **Hậu quả:** Máy chủ bị thực thi mã tùy ý, rò rỉ toàn bộ dữ liệu hệ thống.
- **Biện pháp dự kiến:** Chỉ sử dụng định dạng dữ liệu thuần (JSON) có kiểm tra lược đồ nghiêm ngặt khi nhập sao lưu và ghi nhật ký kiểm toán (SR07, Lab 7).