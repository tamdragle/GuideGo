# GuideGo — Marketplace du lịch địa phương (MVP)

Website kết hợp **đặt trước kiểu Airbnb** và **tìm Guide theo khoảng cách kiểu Grab**.

## Chạy thử

Yêu cầu: Python 3.11+.

```bash
cd guidego
python -m venv .venv
# macOS / Linux
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn src.main:app --reload --host 127.0.0.1 --port 8000
```

Mở **http://127.0.0.1:8000** và tài liệu API tại **http://127.0.0.1:8000/docs**.

Khi chạy lần đầu, `guidego.db` tự tạo và có 6 hồ sơ **minh họa** tại Huế, Đà Nẵng, Hội An, Quy Nhơn, Đà Lạt, Hà Nội. Hồ sơ minh họa không thể nhận booking và không phải người thật.

### Kiểm tra đầy đủ quy trình

1. Đăng ký tài khoản với vai trò **Guide**.
2. Vào **Trở thành Guide**, tạo hồ sơ bằng tọa độ khu vực hoạt động, thêm trải nghiệm.
3. Đăng xuất, đăng ký tài khoản **Khách du lịch** ở email khác.
4. Tìm hồ sơ Guide vừa tạo, chọn trải nghiệm và đặt ngày giờ.
5. Đăng nhập lại tài khoản Guide, mở **Lịch của tôi**, chấp nhận booking.
6. Đến sau thời gian kết thúc tour, Guide đánh dấu **Hoàn thành**; khách có thể đánh giá.

## Chức năng đã có

- Trang chủ responsive cho mobile/desktop, tìm theo điểm đến, ngôn ngữ và sẵn sàng ngay.
- Chỉ xin quyền GPS khi khách nhấn “Tìm Guide gần tôi”, tính khoảng cách Haversine, lọc bán kính.
- Đăng ký, đăng nhập, đăng xuất; lưu mật khẩu PBKDF2-SHA256 có salt riêng, session token được băm ở database.
- Guide tự tạo hồ sơ, dịch vụ/trải nghiệm, thiết lập giá, bật/tắt “sẵn sàng”.
- Traveler đặt trước theo ngày giờ và trải nghiệm; tính giá server-side, kiểm tra trùng lịch.
- Guide chấp nhận/từ chối, khách/Guide hủy, Guide hoàn thành, khách đánh giá.
- API REST có OpenAPI ở `/docs`.

## Chưa có và KHÔNG giả định đã hoàn thiện

- Không có cổng thanh toán, hoàn tiền, hóa đơn, webhook, hoặc ví ký quỹ.
- Không có xác minh CCCD, bằng cấp/thẻ hướng dẫn viên, vai trò Admin và duyệt hồ sơ.
- “Sẵn sàng ngay” là cờ Guide tự bật; không có GPS cập nhật liên tục, push notification hoặc dispatch tự động.
- Chưa có chat realtime, email, lịch rảnh định kỳ, mức giá động, khóa giao dịch chống race condition, hoặc cơ chế chống spam.
- Bản demo sử dụng SQLite và bộ lọc khoảng cách Haversine trong ứng dụng. Sản xuất nên dùng PostgreSQL + PostGIS với chỉ mục địa lý.
- Chưa có bảo mật hạ tầng/cơ chế chống lạm dụng đầy đủ: CSRF/CSP (nếu chuyển sang cookie), rate limiting, audit logs, refresh token, quản lý khóa, backup, kiểm tra pháp lý, kiểm thử xâm nhập.
- Trang frontend hiện dùng HTML/CSS/JS thuần để chạy ngay, sau này có thể chuyển sang Next.js mà giữ REST API.

## Cấu trúc

```
guidego/
  src/
    __init__.py
    database.py      Kết nối CSDL
    models.py        ORM: users, sessions, guides, experiences, bookings, reviews
    main.py          API, xác thực, nghiệp vụ
  static/
    index.html       Website
    style.css        Giao diện responsive
    app.js           Gọi API, booking, dashboard
  docs/
    DATABASE.md      Kiến trúc CSDL và nâng cấp production
  requirements.txt
  README.md
```

## API chính

| Method | Endpoint | Ý nghĩa |
|---|---|---|
| POST | `/api/auth/register` | Đăng ký |
| POST | `/api/auth/login` | Đăng nhập |
| POST | `/api/auth/logout` | Đăng xuất |
| GET | `/api/me` | Hồ sơ tài khoản |
| GET | `/api/guides?city=Huế` | Tìm Guide |
| GET | `/api/guides?lat=16.46&lng=107.59&radius_km=30` | Guide gần vị trí |
| GET | `/api/guides/{id}` | Chi tiết Guide và dịch vụ |
| PUT | `/api/guide/profile` | Guide cập nhật hồ sơ |
| POST | `/api/guide/experiences` | Tạo trải nghiệm |
| GET | `/api/guide/dashboard` | Guide dashboard |
| POST | `/api/bookings` | Khách đặt tour |
| GET | `/api/bookings/mine` | Lịch của tôi |
| PATCH | `/api/bookings/{id}/status` | Đổi trạng thái booking |
| POST | `/api/reviews` | Đánh giá sau tour |

## Triển khai thật

Đưa web/API lên hosting HTTPS; thay SQLite bằng PostgreSQL; dùng Alembic migrations, PostGIS, transaction khóa booking chống đặt trùng đồng thời; xác minh danh tính/thẻ hướng dẫn viên; tích hợp dịch vụ bản đồ, chat, thông báo, thanh toán; kiểm tra quy định về du lịch, thuế, thương mại điện tử, dữ liệu cá nhân.

## GuideGo Community (mạng xã hội du lịch)

Mở `http://127.0.0.1:8000/community` sau khi chạy server.

- Bảng tin ảnh và bài viết theo thời gian mới nhất; tìm theo địa điểm.
- Người dùng có tài khoản Traveler hoặc Guide đều được đăng ảnh và nội dung, thích, bình luận, theo dõi.
- Tối đa 6 ảnh/bài; JPG/PNG/WebP, 6MB/ảnh; ảnh được kiểm tra và tái mã hóa thành WebP.
- Upload cần cài `python-multipart` và `Pillow` (đã có trong `requirements.txt`).
- Bảng mới được tự tạo bởi SQLAlchemy trong database hiện tại. Chỉ dùng cho demo/dev: trước production cần PostgreSQL, Alembic migrations, object storage, kiểm duyệt ảnh và nội dung, hạn mức tải lên, quản lý quyền riêng tư, báo cáo vi phạm, chống spam, bảo vệ ảnh và chính sách dữ liệu cá nhân.
- Stories 24h, reels/video, chat, thông báo, feed cá nhân hóa chưa được triển khai.
- Nếu bạn đã đăng nhập ở trang chính trong cùng tab, trang Community dùng chung phiên đăng nhập qua `sessionStorage`.
