from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from models.user_model import UserModel
from models.book_model import BookModel, CategoryModel
from models.history_model import HistoryModel
from controllers.auth_controller import admin_required
from analytics import build_dashboard_analytics

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/")
@admin_required
def dashboard():
    stats = HistoryModel.get_system_stats()
    popular_books = BookModel.get_popular(limit=6)
    recent_logs = HistoryModel.get_activity_logs(limit=10)
    analytics = build_dashboard_analytics(total_users=stats["total_users"])
    return render_template(
        "admin/dashboard.html",
        stats=stats,
        popular_books=popular_books,
        recent_logs=recent_logs,
        analytics=analytics,
    )


# ---------- QUẢN LÝ NGƯỜI DÙNG ----------
@admin_bp.route("/users")
@admin_required
def users():
    search = request.args.get("search", "").strip()
    user_list = UserModel.get_all(search=search)
    return render_template("admin/users.html", users=user_list, search=search)


@admin_bp.route("/users/create", methods=["POST"])
@admin_required
def create_user():
    username = request.form.get("username", "").strip()
    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")
    role = request.form.get("role", "user")

    if not username or not full_name or not email or not password:
        flash("Vui lòng điền đầy đủ thông tin tài khoản.", "danger")
    elif UserModel.get_by_username(username) or UserModel.get_by_email(email):
        flash("Tên đăng nhập hoặc email đã tồn tại.", "danger")
    else:
        UserModel.create(username, full_name, email, password, role=role)
        HistoryModel.add_activity(session["user_id"], f"Admin thêm tài khoản: {username}")
        flash(f"Đã tạo tài khoản {username}.", "success")

    return redirect(url_for("admin.users"))


@admin_bp.route("/users/<int:user_id>/edit", methods=["POST"])
@admin_required
def edit_user(user_id):
    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip()
    role = request.form.get("role", "user")
    is_active = int(request.form.get("is_active", 1))
    new_password = request.form.get("new_password", "").strip()

    if user_id == session["user_id"] and (role != "admin" or is_active == 0):
        flash("Không thể tự hạ quyền hoặc tự khóa tài khoản đang đăng nhập.", "warning")
        return redirect(url_for("admin.users"))

    UserModel.admin_update(user_id, full_name, email, role, is_active, new_password or None)
    HistoryModel.add_activity(session["user_id"], f"Admin cập nhật tài khoản ID {user_id}")
    flash("Đã cập nhật thông tin người dùng.", "success")
    return redirect(url_for("admin.users"))


@admin_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@admin_required
def toggle_user(user_id):
    if user_id == session["user_id"]:
        flash("Không thể tự khóa tài khoản của chính mình.", "warning")
        return redirect(url_for("admin.users"))

    UserModel.toggle_active(user_id)
    HistoryModel.add_activity(session["user_id"], f"Admin đổi trạng thái khóa/mở tài khoản ID {user_id}")
    flash("Đã cập nhật trạng thái tài khoản.", "info")
    return redirect(url_for("admin.users"))


@admin_bp.route("/users/<int:user_id>/delete", methods=["POST"])
@admin_required
def delete_user(user_id):
    if user_id == session["user_id"]:
        flash("Không thể tự xóa tài khoản đang đăng nhập.", "warning")
        return redirect(url_for("admin.users"))

    UserModel.delete(user_id)
    HistoryModel.add_activity(session["user_id"], f"Admin xóa tài khoản ID {user_id}")
    flash("Đã xóa tài khoản.", "success")
    return redirect(url_for("admin.users"))


# ---------- QUẢN LÝ SÁCH ----------
def _book_form():
    return dict(
        title=request.form.get("title", "").strip(),
        author=request.form.get("author", "").strip(),
        category_id=request.form.get("category_id", type=int),
        description=request.form.get("description", "").strip(),
        content=request.form.get("content", "").strip(),
        cover_color=request.form.get("cover_color", "#2c3e50"),
        publish_year=request.form.get("publish_year", type=int),
        tags=request.form.get("tags", "").strip(),
    )


@admin_bp.route("/books")
@admin_required
def books():
    search = request.args.get("search", "").strip()
    scope = request.args.get("scope", "all")
    book_list = BookModel.get_all(search=search, sort="popular") if scope == "all" else \
        BookModel.search(q=search, scope=scope, sort="popular", per_page=10_000)[0]
    categories = CategoryModel.get_all()
    return render_template("admin/books.html", books=book_list, categories=categories,
                           search=search, scope=scope)


@admin_bp.route("/books/create", methods=["POST"])
@admin_required
def create_book():
    f = _book_form()
    if not f["title"] or not f["author"] or not f["content"]:
        flash("Tên sách, tác giả và nội dung không được để trống.", "danger")
    else:
        BookModel.create(**f)
        HistoryModel.add_activity(session["user_id"], f"Admin thêm sách: {f['title']}")
        flash(f"Đã thêm sách '{f['title']}'.", "success")
    return redirect(url_for("admin.books"))


@admin_bp.route("/books/<int:book_id>/edit", methods=["POST"])
@admin_required
def edit_book(book_id):
    f = _book_form()
    if not f["title"] or not f["author"] or not f["content"]:
        flash("Tên sách, tác giả và nội dung không được để trống.", "danger")
        return redirect(url_for("admin.books"))
    BookModel.update(book_id, **f)
    HistoryModel.add_activity(session["user_id"], f"Admin cập nhật sách ID {book_id}")
    flash("Đã cập nhật thông tin sách.", "success")
    return redirect(url_for("admin.books"))


@admin_bp.route("/books/<int:book_id>/delete", methods=["POST"])
@admin_required
def delete_book(book_id):
    BookModel.delete(book_id)
    HistoryModel.add_activity(session["user_id"], f"Admin xóa sách ID {book_id}")
    flash("Đã xóa sách.", "success")
    return redirect(url_for("admin.books"))


# ---------- QUẢN LÝ DANH MỤC ----------
@admin_bp.route("/categories")
@admin_required
def categories():
    return render_template("admin/categories.html", categories=CategoryModel.get_all())


@admin_bp.route("/categories/create", methods=["POST"])
@admin_required
def create_category():
    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()
    if name:
        try:
            CategoryModel.create(name, description)
            HistoryModel.add_activity(session["user_id"], f"Admin thêm danh mục: {name}")
            flash("Đã thêm danh mục mới.", "success")
        except Exception:
            flash("Tên danh mục đã tồn tại.", "danger")
    return redirect(url_for("admin.categories"))


@admin_bp.route("/categories/<int:cat_id>/edit", methods=["POST"])
@admin_required
def edit_category(cat_id):
    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()
    if not name:
        flash("Tên danh mục không được để trống.", "danger")
    else:
        try:
            CategoryModel.update(cat_id, name, description)
            HistoryModel.add_activity(session["user_id"], f"Admin sửa danh mục ID {cat_id}")
            flash("Đã cập nhật danh mục.", "success")
        except Exception:
            flash("Tên danh mục đã tồn tại.", "danger")
    return redirect(url_for("admin.categories"))


@admin_bp.route("/categories/<int:cat_id>/delete", methods=["POST"])
@admin_required
def delete_category(cat_id):
    CategoryModel.delete(cat_id)
    HistoryModel.add_activity(session["user_id"], f"Admin xóa danh mục ID {cat_id}")
    flash("Đã xóa danh mục.", "info")
    return redirect(url_for("admin.categories"))


# ---------- LỊCH SỬ HOẠT ĐỘNG ----------
@admin_bp.route("/logs")
@admin_required
def logs():
    activity_logs = HistoryModel.get_activity_logs(limit=150)
    return render_template("admin/logs.html", logs=activity_logs)