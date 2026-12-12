# Thiết kế cơ sở dữ liệu GuideGo

## ERD MVP

```mermaid
erDiagram
    USERS ||--o| GUIDES : registers
    USERS ||--o{ SESSIONS : signs_in
    GUIDES ||--o{ EXPERIENCES : offers
    USERS ||--o{ BOOKINGS : reserves
    GUIDES ||--o{ BOOKINGS : receives
    EXPERIENCES |o--o{ BOOKINGS : selected_for
    BOOKINGS ||--o| REVIEWS : rated_after
```

### Bảng chính

| Bảng | Trường trọng tâm | Ghi chú |
|---|---|---|
| users | id, name, email unique, password_hash, role, created_at | Tài khoản khách/Guide |
| sessions | id, user_id FK, token_hash unique, expires_at | Chỉ lưu SHA-256 của bearer token |
| guides | id, user_id unique FK, bio, city, country, lat, lng, languages, rate_per_hour, available_now, verified, is_demo | Hồ sơ Guide 1-1 với user |
| experiences | id, guide_id FK, title, category, duration_hours, price_vnd, active | Gói trải nghiệm |
| bookings | id, traveler_id FK, guide_id FK, experience_id nullable FK, start_at, end_at, people, total_vnd, status | Booking được định giá phía backend |
| reviews | id, booking_id unique FK, rating, comment | Chỉ review booking completed |

### Luồng booking

`pending → confirmed → completed`; có thể `pending → declined`, hoặc `pending/confirmed → cancelled`.

Khi tạo booking backend kiểm tra các booking `pending` hoặc `confirmed` giao nhau:

`existing.start_at < new.end_at AND existing.end_at > new.start_at`

**Cảnh báo:** kiểm tra hiện tại chưa khóa transaction ở cấp DB, hai yêu cầu đồng thời vẫn có thể đặt trùng. Bản production dùng PostgreSQL `EXCLUDE USING gist` với `tstzrange` cho booking trạng thái giữ chỗ, hoặc khóa theo Guide trong transaction.

### Nâng cấp database production

- PostgreSQL 16+ + PostGIS, địa điểm Guide dưới kiểu `geography(Point,4326)` và GiST index để truy vấn `ST_DWithin` và `ST_Distance`.
- PostgreSQL constraints, timezone-aware UTC và migrations (Alembic).
- Bảng `guide_availability` cho lịch định kỳ và ngày nghỉ.
- Bảng `guide_locations` cập nhật vị trí có sự đồng ý, TTL và chính sách quyền riêng tư.
- Bảng `payments`, `refunds`, `payouts`, `payment_webhooks` cho nghiệp vụ thanh toán đối soát.
- Bảng `guide_verifications`, `verification_files` kèm kiểm soát dữ liệu nhạy cảm.
- Bảng `conversations`, `messages`, `notifications`, `audit_events`.
- `price_snapshot`, currency, fee snapshots, cancellation_policy snapshots ở bookings.
- `booking_status_history`, disputes, refund policies và trường `payment_status` riêng.
- Phân quyền admin, rate limit, queue jobs, monitoring, backup và DR.

### Kiến trúc kỹ thuật đề xuất

```mermaid
flowchart TD
    W[Web responsive / Next.js sau MVP] --> API[FastAPI REST]
    API --> AUTH[Auth & Profiles]
    API --> DISC[Search & Discovery]
    API --> BOOK[Booking]
    API --> EXP[Experiences & Reviews]
    AUTH --> DB[(PostgreSQL + PostGIS)]
    DISC --> DB
    BOOK --> DB
    EXP --> DB
    BOOK --> Q[Job queue: notification]
    BOOK --> P[Payment provider - future]
```

MVP cung cấp REST API và frontend vanilla JS để giảm phụ thuộc khi demo. Có thể nâng cấp frontend sang Next.js và backend sang Spring Boot nếu đội kỹ thuật dùng Java; không cần đổi nghiệp vụ hoặc hợp đồng API ngay lập tức.
