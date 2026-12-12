# GuideGo Social v0.3 – Nâng cấp từ v0.2

## Các chức năng mới
- Profile công khai tại `/profile/{user_id}`: ảnh theo lưới, giới thiệu, số bài đăng, follower, following.
- Mở profile người đăng từ bảng tin.
- Feed có 3 tab: Khám phá, Đang theo dõi, Local Guides.
- Bài đăng của tài khoản Guide đã tạo hồ sơ có nút **Xem & đặt Guide**.
- Nút đặt Guide dẫn đến `/ ?guide=ID` (không có khoảng trắng) và mở trực tiếp màn hình chi tiết, đặt lịch của Guide trên trang chủ.
- Giữ API đăng ký, đăng nhập, booking, upload, like, comment, follow hiện tại.

## Chạy trên Windows
1. Sao lưu `guidego.db` và thư mục `uploads` nếu tồn tại.
2. Giải nén và chép `src/`, `static/`, `requirements.txt` vào thư mục `guidego` hiện tại. Không cần xóa `guidego.db` hay `uploads`.
3. `python -m pip install -r requirements.txt`
4. `python -m uvicorn src.main:app --reload`
5. Mở `http://127.0.0.1:8000/community` hoặc `http://127.0.0.1:8000/profile/1`.

## Cách thử
- Đăng ký user Guide tại `/` và lưu hồ sơ Guide trong dashboard (thành phố, tọa độ, giá).
- Tới `/community`, đăng ảnh, nhập chú thích và địa điểm.
- Trên bài đăng có **Xem & đặt Guide**; nhấp để xem hồ sơ dịch vụ.
- Với tài khoản khách du lịch khác, có thể theo dõi Guide, bình luận, hoặc đặt trước.

## Giới hạn MVP
- Chưa có video, Story, DM, thanh toán, moderation, quản trị, đăng ký hành nghề, GPS liên tục, chống spam/rate-limit, antivirus, lưu trữ cloud, CDN.
- `sessionStorage` và sqlite phù hợp thử nghiệm local, chưa cấu hình production.
- API bài đăng ảnh công khai; không dùng ảnh nhạy cảm.
- Guide mẫu không được phép nhận booking.
