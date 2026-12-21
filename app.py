from flask import Flask
from config import Config
from models.db import init_db
from controllers.auth_controller import auth_bp
from controllers.user_controller import user_bp
from controllers.admin_controller import admin_bp
from utils import highlight, reading_minutes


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
    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
   
   