import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "ebook-mvc-secret-key-2026")
    DATABASE_PATH = os.path.join(BASE_DIR, "database.db")
