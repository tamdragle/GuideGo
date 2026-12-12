# GuideGo v0.5 — sửa nhầm lẫn giữa giao diện minh họa và hồ sơ thật

- `/demo/profile`: xem ngay giao diện Linh Travel giống ảnh minh họa, không yêu cầu đăng nhập. Ảnh minh họa được cắt từ ảnh bạn gửi và lưu trực tiếp trong thư mục `static`, không phụ thuộc internet.
- `/profile/1`: hồ sơ thật của user ID 1, hiển thị đúng bài viết, follower, ảnh và review từ database. Vì database mặc định không có Linh Travel hoặc bài đăng minh họa, không thể tự hiển thị 86 bài và 2.4K follower.
- Không sửa database và không xóa bài đăng có sẵn.

## Windows
1. Ctrl+C để dừng server.
2. Giải nén ZIP, chép thư mục `src` và `static` vào GuideGo, ghi đè.
3. Chạy `python -m uvicorn src.main:app --reload`.
4. Mở `http://127.0.0.1:8000/demo/profile` để xem thiết kế.

Đây là trang demo giao diện, không tạo tài khoản Linh Travel hay booking giả.
