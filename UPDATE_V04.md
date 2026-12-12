# GuideGo Social v0.4 — Hồ sơ Guide giao diện tối

Phiên bản này sửa trang `/profile/{user_id}` theo phong cách ảnh mẫu: nền đen, ảnh đại diện tròn, thống kê, nút Đặt Guide/Theo dõi, lưới ảnh 3 cột, tab Bài viết/Reels/Dịch vụ/Đánh giá.

Nội dung hồ sơ hiển thị dữ liệu thật của tài khoản, không dùng nhân vật/số liệu minh họa. Tab Reels hiển thị thông báo chưa hỗ trợ; Dịch vụ lấy từ API `/api/guides/{id}`; Đánh giá chỉ lấy booking hoàn thành.

## Cập nhật trên Windows

1. Nhấn Ctrl+C trong CMD để dừng server.
2. Sao lưu `guidego.db`, thư mục `uploads` (nếu có), và toàn bộ thư mục dự án trước khi nâng cấp.
3. Giải nén ZIP này, sao chép **thư mục `static` và `src`** từ thư mục `guidego` trong ZIP vào thư mục dự án cũ, chọn ghi đè. Không xóa database.
4. Tại thư mục dự án chạy:

```cmd
python -m pip install -r requirements.txt
python -m uvicorn src.main:app --reload
```

5. Mở `http://127.0.0.1:8000/profile/1` (thay `1` bằng ID người dùng thật), nhấn Ctrl+F5 để tải CSS/JS mới.

Để có ảnh đại diện, cần cập nhật `avatar_url` trong hồ sơ Guide; nếu chưa có ảnh, website hiển thị chữ cái đầu. Bài đăng thực tế xuất hiện trong lưới; tài khoản chưa đăng ảnh sẽ hiển thị trạng thái trống. Reels chưa hoạt động.
