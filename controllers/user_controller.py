from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from models.book_model import BookModel, CategoryModel
from models.history_model import HistoryModel
from models.user_model import UserModel
from controllers.auth_controller import login_required
from models.book_model import PER_PAGE, SCOPES, SORTS
from utils import parse_content

user_bp = Blueprint("user", __name__)


@user_bp.route("/")
def home():
    q = request.args.get("q", request.args.get("search", "")).strip()
    scope = request.args.get("scope", "all")
    scope = scope if scope in SCOPES else "all"
    category_id = request.args.get("category_id", type=int)
    author = request.args.get("author", "").strip()
    sort = request.args.get("sort", "relevance")
    sort = sort if sort in SORTS else "relevance"
    page = request.args.get("page", 1, type=int)

    books, total = BookModel.search(q=q, scope=scope, category_id=category_id,
                                    author=author, sort=sort, page=page)
    pages = max(1, -(-total // PER_PAGE))
    is_filtered = bool(q or category_id or author)

    selected_category = CategoryModel.get_by_id(category_id) if category_id else None
    return render_template(
        "user/home.html",
        books=books, total=total, page=page, pages=pages,
        popular_books=BookModel.get_popular(limit=4),
        categories=CategoryModel.get_all(),
        authors=BookModel.get_authors(limit=8),
        q=q, scope=scope, author=author, sort=sort,
        selected_category=selected_category, is_filtered=is_filtered,
    )


@user_bp.route("/api/suggest")
def suggest():
    q = request.args.get("q", "").strip()
    items = BookModel.suggest(q)
    for it in items:
        if it["type"] == "title":
            it["url"] = url_for("user.read_book", book_id=it["id"])
        elif it["type"] == "author":
            it["url"] = url_for("user.home", author=it["label"])
        else:
            it["url"] = url_for("user.home", category_id=it["id"])
    return jsonify(items)


@user_bp.route("/books/<int:book_id>")
def read_book(book_id):
    book = BookModel.get_by_id(book_id)
    if not book:
        flash("Không tìm thấy sách.", "danger")
        return redirect(url_for("user.home"))

    BookModel.increment_views(book_id)
    book = BookModel.get_by_id(book_id)

    is_fav = False
    if "user_id" in session:
        HistoryModel.add_reading_history(session["user_id"], book_id)
        HistoryModel.add_activity(session["user_id"], f"Đọc sách: {book['title']}")
        is_fav = HistoryModel.is_favorite(session["user_id"], book_id)

    return render_template(
        "user/read_book.html",
        book=book,
        blocks=parse_content(book["content"]),
        is_favorite=is_fav,
        related=BookModel.get_related(book, limit=4),
    )


@user_bp.route("/books/<int:book_id>/favorite", methods=["POST"])
@login_required
def toggle_favorite(book_id):
    book = BookModel.get_by_id(book_id)
    if not book:
        flash("Không tìm thấy sách.", "danger")
        return redirect(url_for("user.home"))

    added = HistoryModel.toggle_favorite(session["user_id"], book_id)
    if added:
        HistoryModel.add_activity(session["user_id"], f"Lưu sách yêu thích: {book['title']}")
        flash("Đã thêm vào danh sách yêu thích.", "success")
    else:
        HistoryModel.add_activity(session["user_id"], f"Bỏ lưu sách yêu thích: {book['title']}")
        flash("Đã xóa khỏi danh sách yêu thích.", "info")

    return redirect(url_for("user.read_book", book_id=book_id))


@user_bp.route("/favorites")
@login_required
def favorites():
    books = HistoryModel.get_favorites(session["user_id"])
    return render_template("user/favorites.html", books=books)


@user_bp.route("/history")
@login_required
def history():
    records = HistoryModel.get_reading_history(session["user_id"])
    return render_template("user/history.html", records=records)


@user_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    user = UserModel.get_by_id(session["user_id"])
    if request.method == "POST":
        form_type = request.form.get("form_type")

        if form_type == "update_info":
            full_name = request.form.get("full_name", "").strip()
            email = request.form.get("email", "").strip()
            if not full_name or not email:
                flash("Họ tên và email không được để trống.", "danger")
            else:
                existing = UserModel.get_by_email(email)
                if existing and existing["id"] != user["id"]:
                    flash("Email này đã được tài khoản khác sử dụng.", "danger")
                else:
                    UserModel.update_profile(user["id"], full_name, email)
                    session["full_name"] = full_name
                    HistoryModel.add_activity(user["id"], "Cập nhật thông tin cá nhân")
                    flash("Cập nhật thông tin thành công.", "success")

        elif form_type == "change_password":
            old_pw = request.form.get("old_password", "")
            new_pw = request.form.get("new_password", "")
            confirm_pw = request.form.get("confirm_password", "")

            if not UserModel.verify_password(user, old_pw):
                flash("Mật khẩu hiện tại không đúng.", "danger")
            elif len(new_pw) < 6:
                flash("Mật khẩu mới phải từ 6 ký tự trở lên.", "danger")
            elif new_pw != confirm_pw:
                flash("Mật khẩu xác nhận không khớp.", "danger")
            else:
                UserModel.update_password(user["id"], new_pw)
                HistoryModel.add_activity(user["id"], "Đổi mật khẩu")
                flash("Đổi mật khẩu thành công.", "success")

        return redirect(url_for("user.profile"))

    return render_template("user/profile.html", user=user)
