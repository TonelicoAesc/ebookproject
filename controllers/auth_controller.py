from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from models.user_model import UserModel
from models.history_model import HistoryModel

auth_bp = Blueprint("auth", __name__)


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Vui lòng đăng nhập để tiếp tục.", "warning")
            return redirect(url_for("auth.login"))
        user = UserModel.get_by_id(session["user_id"])
        if not user or user["is_active"] == 0:
            session.clear()
            flash("Tài khoản của bạn đã bị khóa hoặc không tồn tại.", "danger")
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Vui lòng đăng nhập bằng tài khoản quản trị.", "warning")
            return redirect(url_for("auth.login"))
        user = UserModel.get_by_id(session["user_id"])
        if not user or user["role"] != "admin" or user["is_active"] == 0:
            flash("Bạn không có quyền truy cập trang quản trị.", "danger")
            return redirect(url_for("user.home"))
        return f(*args, **kwargs)
    return decorated


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if not username or not full_name or not email or not password:
            flash("Vui lòng điền đầy đủ thông tin.", "danger")
            return render_template("auth/register.html")

        if password != confirm:
            flash("Mật khẩu xác nhận không khớp.", "danger")
            return render_template("auth/register.html")

        if len(password) < 6:
            flash("Mật khẩu cần ít nhất 6 ký tự.", "danger")
            return render_template("auth/register.html")

        if UserModel.get_by_username(username):
            flash("Tên đăng nhập đã tồn tại.", "danger")
            return render_template("auth/register.html")

        if UserModel.get_by_email(email):
            flash("Email đã được sử dụng.", "danger")
            return render_template("auth/register.html")

        user_id = UserModel.create(username, full_name, email, password, role="user")
        HistoryModel.add_activity(user_id, "Đăng ký tài khoản mới")
        flash("Đăng ký thành công! Bạn có thể đăng nhập ngay.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = UserModel.get_by_username(username)
        if not user or not UserModel.verify_password(user, password):
            flash("Sai tên đăng nhập hoặc mật khẩu.", "danger")
            return render_template("auth/login.html")

        if user["is_active"] == 0:
            flash("Tài khoản của bạn đang bị khóa. Vui lòng liên hệ quản trị viên.", "danger")
            return render_template("auth/login.html")

        session["user_id"] = user["id"]
        session["username"] = user["username"]
        session["full_name"] = user["full_name"]
        session["role"] = user["role"]

        HistoryModel.add_activity(user["id"], "Đăng nhập hệ thống")
        flash(f"Chào mừng trở lại, {user['full_name']}!", "success")

        if user["role"] == "admin":
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("user.home"))

    return render_template("auth/login.html")


@auth_bp.route("/logout")
def logout():
    if "user_id" in session:
        HistoryModel.add_activity(session["user_id"], "Đăng xuất hệ thống")
    session.clear()
    flash("Bạn đã đăng xuất.", "info")
    return redirect(url_for("user.home"))
