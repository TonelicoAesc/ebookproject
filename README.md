# Trang Sách — Website đọc sách điện tử & quản trị người dùng

Website thư viện e-book xây dựng theo mô hình **MVC** bằng **Python · Flask · Jinja2 · Bootstrap 5**, hỗ trợ **SQLite** khi chạy cục bộ và **Turso (libSQL HTTP pipeline)** khi triển khai trên **Vercel**.

## Tính năng chính

### Người dùng
- **Tìm kiếm tiếng Việt thông minh:** Tìm theo *Tất cả / Tên sách / Tác giả / Thể loại*, không phân biệt hoa thường và dấu (ví dụ `nguyen minh chau` → *Nguyễn Minh Châu*, `lap trinh` → *Lập trình & CNTT*), hỗ trợ nhiều từ khóa cùng lúc và tô sáng từ khóa trong kết quả.
- **Gợi ý trực tiếp (Autocomplete):** Gọi `/api/suggest` khi gõ, hiển thị sách/tác giả/thể loại phù hợp, điều hướng bằng phím `↑` `↓` `Enter` `Esc`.
- **Lọc, sắp xếp & phân trang:** Lọc theo thể loại và tác giả; 6 chế độ sắp xếp (*Phù hợp nhất, Mới thêm, Đọc nhiều, Tên sách A–Z, Tác giả A–Z, Năm xuất bản*); phân trang 12 sách/trang.
- **Trình đọc sách tùy biến:**
  - Tự động nhận diện tiêu đề `Chương` / `Phần` để tạo mục lục và theo dõi vị trí đang đọc.
  - Thanh tiến độ đọc, ước tính số phút đọc và gợi ý sách liên quan.
  - Chỉnh cỡ chữ (`14px`–`30px`), kiểu chữ (có chân / không chân), 3 nền đọc (*Sáng / Giấy / Tối*) — tự lưu vào `localStorage`.
- **Cá nhân hóa tài khoản:** Đăng ký, đăng nhập, lưu sách yêu thích, xem lịch sử đọc (hiển thị theo múi giờ Việt Nam `UTC+7`), cập nhật hồ sơ và đổi mật khẩu.

### Quản trị viên (`/admin`)
- **Bảng điều khiển:** Thống kê tổng quan người dùng (hoạt động / bị khóa), tổng sách, danh mục, tổng lượt đọc, sách phổ biến và hoạt động gần đây.
- **Quản lý người dùng:** Tìm kiếm, thêm, sửa, đặt lại mật khẩu, khóa/mở khóa và xóa tài khoản (chặn tự hạ quyền, tự khóa hoặc tự xóa chính mình).
- **Quản lý sách & danh mục:** Thêm, sửa, xóa sách (qua modal) và quản lý thể loại.
- **Nhật ký hoạt động:** Theo dõi 150 thao tác gần nhất trong hệ thống theo giờ Việt Nam (`UTC+7`).
- **Thống kê dữ liệu:** xu hướng đọc sách và dự báo.

## Công nghệ sử dụng
- **Backend:** Python, Flask (`>=3.0.0`), Werkzeug (`>=3.0.0`) — không cần thêm SDK bên ngoài để gọi Turso (sử dụng `urllib.request` tới endpoint `/v2/pipeline`).
- **Frontend:** Jinja2, Bootstrap `5.3.3`, Google Fonts (`Be Vietnam Pro`, `Literata`), HTML/CSS/JS thuần.
- **Cơ sở dữ liệu:** SQLite (local) / Turso libSQL (production). Gồm 6 bảng: `users`, `categories`, `books`, `favorites`, `reading_history`, `activity_logs`.
- **Triển khai:** Vercel (chế độ Serverless Functions; khuyến nghị chọn region gần cơ sở dữ liệu, ví dụ `sin1` — Singapore nếu database Turso đặt tại Singapore để giảm độ trễ).

## Cài đặt & chạy cục bộ (Local)

```bash
python -m venv venv
venv\Scripts\activate        # Windows (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
python app.py
```

Mở trình duyệt tại `http://127.0.0.1:5000`.

### Dữ liệu mẫu & nạp thêm sách
- Khi chạy lần đầu với database trống, `init_db()` tự tạo **6 thể loại**, **12 cuốn sách mẫu** và 2 tài khoản dùng thử cục bộ (`admin` / `admin123`, `user1` / `user123`).
- *(Tùy chọn)* Chạy lệnh dưới đây để nạp bổ sung thêm **11 thể loại** và **220 đầu sách** (tổng cộng **17 thể loại** và **232 đầu sách** duy nhất, tự bỏ qua các bản ghi đã tồn tại và chia lô 25 cuốn/lần để tránh timeout):

```bash
python seed_books.py
```

> **Lưu ý bảo mật:** Sau khi triển khai lên môi trường chạy thật (production), hãy đăng nhập đổi ngay mật khẩu của tài khoản mặc định (`admin`, `user1`) và không dùng lại mật khẩu mẫu trong mã nguồn.

## Biến môi trường (Production / Vercel)

Khi chạy trên Vercel (tự nhận diện qua biến `VERCEL`, `VERCEL_ENV` hoặc thư mục `/var/task`), ứng dụng yêu cầu kết nối Turso thay vì ghi vào file SQLite tạm. Cấu hình các biến sau trong **Settings → Environment Variables**:

| Biến | Bắt buộc | Mô tả |
|---|---|---|
| `TURSO_DATABASE_URL` | Có | URL cơ sở dữ liệu Turso (`libsql://...` hoặc `https://...`, code tự chuẩn hóa sang `/v2/pipeline`) |
| `TURSO_AUTH_TOKEN` | Có | Token xác thực truy cập Turso (đặt loại `Secret`) |
| `SECRET_KEY` | Khuyến nghị | Chuỗi ngẫu nhiên mạnh dùng để ký session cookie của Flask (trên local dùng giá trị dự phòng trong `config.py`) |

Sinh nhanh `SECRET_KEY` an toàn bằng Python:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Sau khi thêm hoặc thay đổi biến môi trường trên Vercel, cần **Redeploy** bản triển khai mới nhất để cấu hình có hiệu lực.

## Cấu trúc thư mục

```text
ebookproject/
├── analytics.py               # Phân tích dữ liệu
├── app.py                     # Khởi tạo ứng dụng Flask, đăng ký blueprint & template filters
├── config.py                  # Cấu hình SECRET_KEY và đường dẫn SQLite cục bộ
├── utils.py                   # Bỏ dấu tiếng Việt, tô sáng từ khóa, tách chương, ước tính thời gian đọc
├── seed_books.py              # Script nạp thêm 11 thể loại và 220 đầu sách (chia lô 25 cuốn)
├── requirements.txt           # Danh sách thư viện Python (Flask, Werkzeug)
├── controllers/
│   ├── __init__.py
│   ├── auth_controller.py     # Đăng ký, đăng nhập, đăng xuất & decorator phân quyền
│   ├── user_controller.py     # Trang chủ, gợi ý /api/suggest, đọc sách, yêu thích, lịch sử, hồ sơ
│   └── admin_controller.py    # Dashboard, CRUD người dùng/sách/danh mục, nhật ký hoạt động
├── models/
│   ├── __init__.py
│   ├── db.py                  # Kết nối SQLite / Turso HTTP pipeline, tạo bảng, migration & dữ liệu mẫu
│   ├── book_model.py          # Tìm kiếm không dấu, gợi ý, lọc/sắp xếp và CRUD sách/danh mục
│   ├── user_model.py          # Truy vấn, băm/xác thực mật khẩu và quản lý tài khoản
│   └── history_model.py       # Yêu thích, lịch sử đọc, nhật ký hoạt động và thống kê hệ thống
├── templates/
│   ├── base.html
│   ├── _macros.html
│   ├── auth/                  # login.html, register.html
│   ├── user/                  # home.html, read_book.html, favorites.html, history.html, profile.html
│   └── admin/                 # dashboard.html, users.html, books.html, categories.html, logs.html
└── static/
    ├── css/style.css
    └── js/main.js             # Autocomplete tìm kiếm, tùy chỉnh trình đọc, modal sửa sách
```

## Bảo mật
- Mật khẩu người dùng được băm bằng `werkzeug.security` (`generate_password_hash` / `check_password_hash`).
- Truy vấn cơ sở dữ liệu sử dụng tham số hóa (`?`) nhằm phòng tránh SQL Injection.
- Nội dung tô sáng từ khóa được `escape()` trước khi bọc `Markup` và gợi ý tìm kiếm render bằng `textContent` nhằm hạn chế XSS.
- Các route quản trị đều bảo vệ bằng decorator `@admin_required` và kiểm tra trạng thái khóa tài khoản (`is_active`).
- Toàn bộ khóa và thông tin kết nối production tách riêng qua biến môi trường; `.gitignore` loại trừ `database.db`, `*.sql`, `.env`, `__pycache__/` và môi trường ảo.
