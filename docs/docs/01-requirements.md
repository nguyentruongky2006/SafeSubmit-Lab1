# Đặc tả Tài sản và Yêu cầu Bảo mật - SafeSubmit

## 1. Bảng Tài sản và Mục tiêu CIA

| Tài sản | Bảo mật (C) | Toàn vẹn (I) | Sẵn sàng (A) | Ghi chú |
| :--- | :---: | :---: | :---: | :--- |
| **Bài nộp (tệp)** | Cao | Cao | Trung bình | Không để sinh viên khác đọc trộm hoặc ghi đè bài nộp. |
| **Điểm, nhận xét** | Cao | Rất cao | Trung bình | Sửa điểm trái phép gây tác động nghiêm trọng nhất đến tính công bằng. |
| **Mật khẩu người dùng** | Rất cao | Cao | Thấp | Bắt buộc lưu bằng hàm băm chậm có muối (salt), không lưu rõ. |
| **Nhật ký kiểm toán** | Trung bình | Rất cao | Thấp | Ghi nhận mọi thao tác nhạy cảm, cấm chỉnh sửa hoặc xóa. |
| **Khóa bí mật (SECRET_KEY)** | Rất cao | Rất cao | Trung bình | Dùng ký session cookie; lộ khóa dẫn đến giả mạo phiên đăng nhập. |
| **Dữ liệu sao lưu (Backup)** | Cao | Rất cao | Cao | Phải kiểm tra tính toàn vẹn và an toàn trước khi khôi phục. |

## 2. Tác nhân đe dọa và Bề mặt tiếp xúc
- **Tác nhân đe dọa:** Sinh viên tò mò, sinh viên có ý đồ gian lận điểm/bài, tài khoản giảng viên/sinh viên bị chiếm đoạt, kẻ tấn công từ Internet.
- **Bề mặt tiếp xúc:** Biểu mẫu đăng ký/đăng nhập/nộp bài, tham số đường dẫn URL (`/submission/<id>`), tệp tải lên, chức năng nhập/xuất sao lưu, thư viện phụ thuộc bên thứ ba.

## 3. Yêu cầu bảo mật (Kiểm chứng được)
- **SR01:** Hệ thống PHẢI lưu mật khẩu bằng hàm băm chậm có muối (kiểm chứng bằng test đọc cột mật khẩu trong DB và rà soát mã nguồn).
- **SR02:** Mỗi bài nộp CHỈ được xem bởi chủ sở hữu bài nộp đó và giảng viên phụ trách (kiểm chứng bằng test phân quyền theo ma trận).
- **SR03:** Mọi truy vấn cơ sở dữ liệu PHẢI sử dụng tham số hóa (kiểm chứng bằng công cụ SAST Bandit và rà soát mã).
- **SR04:** Tệp tải lên PHẢI giới hạn phần mở rộng cho phép, giới hạn kích thước và lưu bằng tên ngẫu nhiên do máy chủ sinh ra (kiểm chứng bằng test biên và test tải lên tệp độc hại).
- **SR05:** Điểm số nhập vào PHẢI nằm trong khoảng hợp lệ `[0, điểm tối đa]` (kiểm chứng bằng test giá trị biên và fuzzing).
- **SR06:** Mọi thao tác làm thay đổi trạng thái hệ thống PHẢI có cơ chế bảo vệ chống CSRF (kiểm chứng bằng test gửi request thiếu token bị từ chối).
- **SR07:** Các sự kiện đăng nhập, chấm điểm và nhập dữ liệu sao lưu PHẢI được ghi vào nhật ký kiểm toán không thể sửa xóa (kiểm chứng bằng test kiểm tra bản ghi log xuất hiện).
- **SR08:** Hệ thống PHẢI thoát ký tự đặc biệt (escape) cho mọi dữ liệu người dùng hiển thị ra giao diện web để chống XSS (kiểm chứng bằng test chèn thẻ `<script>`).