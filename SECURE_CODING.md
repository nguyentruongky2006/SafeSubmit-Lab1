# Chuẩn lập trình an toàn - Dự án SafeSubmit

## 1. Tài liệu tham chiếu
- **OWASP ASVS (Mức 1):** Tiêu chuẩn kiểm chứng bảo mật ứng dụng web cơ bản.
- **CWE Top 25:** Danh sách các điểm yếu phần mềm phổ biến nhất.
- **Quy tắc CERT (chuyển đổi sang thực hành Python/Flask):**

## 2. Bảng quy tắc áp dụng trong SafeSubmit

| Quy tắc gốc | Ý nghĩa | Thực hành bắt buộc trong SafeSubmit (Python/Flask) |
| :--- | :--- | :--- |
| **STR31-C** | Đủ chỗ cho dữ liệu chuỗi | Giới hạn kích thước tải lên (`MAX_CONTENT_LENGTH`) và kiểm tra độ dài tối đa của mọi trường biểu mẫu. |
| **FIO30-C** | Không đưa dữ liệu người dùng vào chuỗi định dạng | Tuyệt đối không truyền chuỗi do người dùng nhập vào `str.format()`, f-string hoặc `%` làm mẫu định dạng. |
| **MEM30/31-C** | Không dùng sau giải phóng, không rò rỉ tài nguyên | Luôn dùng câu lệnh `with` để tự động đóng kết nối CSDL và tệp tin; xóa tệp tạm ngay sau khi xử lý. |
| **POS35-C, CON43-C** | Tránh tranh chấp (Race Condition) | Thực hiện thao tác ghi tệp nguyên tử; bọc các thao tác cập nhật điểm/nộp bài trong transaction CSDL. |
| **INT30-33-C** | Phép toán số nguyên an toàn | Kiểm tra miền giá trị đầu vào, dùng kiểu `Decimal` cho điểm số và chặn tham số phân trang âm. |
| **SQL Injection** | Chống chèn mã SQL | Mọi truy vấn SQLite bắt buộc dùng tham số hóa (`?`), cấm nối chuỗi trực tiếp. |