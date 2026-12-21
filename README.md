# Trang Sách — Website đọc sách điện tử & quản trị người dùng

Python · Flask · SQLite · Bootstrap 5 · mô hình MVC.

## Chạy dự án
```bash
python -m venv venv
venv\Scripts\activate        # Windows  (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
python app.py
```
Mở http://127.0.0.1:5000

> Nếu bạn đã chạy bản cũ, hãy **xóa file `database.db`** để tạo lại dữ liệu mẫu mới.
> (Bản mới tự bổ sung cột `publish_year`, `tags` vào database cũ nên không xóa cũng vẫn chạy.)


## Tìm kiếm sách
- Tìm theo **Tất cả / Tên sách / Tác giả / Thể loại** (chọn dưới ô tìm kiếm).
- **Không cần gõ dấu**: `nguyen minh chau` → Nguyễn Minh Châu, `lap trinh` → Lập trình & CNTT.
- Nhiều từ khóa: mọi từ phải khớp (ví dụ `python tien`).
- Gợi ý ngay khi gõ (tên sách, tác giả, thể loại), điều hướng bằng phím ↑ ↓ Enter.
- Lọc theo thể loại, tác giả ở cột trái; sắp xếp; phân trang; từ khóa được tô sáng.

## Cấu trúc
- `models/` Model: `db.py` (kết nối, tạo bảng, dữ liệu mẫu), `book_model.py` (tìm kiếm), `user_model.py`, `history_model.py`
- `controllers/` Controller: `auth_controller.py`, `user_controller.py`, `admin_controller.py`
- `templates/` View (Jinja2) · `static/` CSS, JS · `utils.py` bỏ dấu tiếng Việt, tô sáng, tách chương
