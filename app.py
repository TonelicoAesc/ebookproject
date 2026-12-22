from datetime import datetime, timedelta, timezone
from flask import Flask
from config import Config
from models.db import init_db
from controllers.auth_controller import auth_bp
from controllers.user_controller import user_bp
from controllers.admin_controller import admin_bp
from utils import highlight, reading_minutes

VN_TZ = timezone(timedelta(hours=7))


def vn_time_filter(value, fmt="%d/%m/%Y %H:%M:%S"):
    if not value:
        return ""
    if isinstance(value, datetime):
        dt = value
    else:
        s = str(value).strip()
        if len(s) <= 10:  # Chỉ có ngày (vd: 2026-12-22) thì giữ nguyên, không cộng giờ
            return s
        try:
            dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return s
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(VN_TZ).strftime(fmt)


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    init_db()

    app.register_blueprint(auth_bp)
    app.register_blueprint(user_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")

    # Bộ lọc dùng trong template
    app.jinja_env.filters["highlight"] = highlight
    app.jinja_env.filters["reading_minutes"] = reading_minutes
    app.jinja_env.filters["vn_time"] = vn_time_filter
    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)