from werkzeug.security import generate_password_hash, check_password_hash
from models.db import get_db_connection


class UserModel:
    @staticmethod
    def get_by_id(user_id):
        conn = get_db_connection()
        user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        conn.close()
        return user

    @staticmethod
    def get_by_username(username):
        conn = get_db_connection()
        user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        conn.close()
        return user

    @staticmethod
    def get_by_email(email):
        conn = get_db_connection()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        conn.close()
        return user

    @staticmethod
    def get_all(search=""):
        conn = get_db_connection()
        if search:
            kw = f"%{search}%"
            users = conn.execute(
                """SELECT * FROM users
                   WHERE username LIKE ? OR full_name LIKE ? OR email LIKE ?
                   ORDER BY created_at DESC""",
                (kw, kw, kw),
            ).fetchall()
        else:
            users = conn.execute("SELECT * FROM users ORDER BY created_at DESC").fetchall()
        conn.close()
        return users

    @staticmethod
    def create(username, full_name, email, password, role="user", is_active=1):
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO users (username, full_name, email, password_hash, role, is_active)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (username, full_name, email, generate_password_hash(password), role, is_active),
        )
        user_id = cur.lastrowid
        conn.commit()
        conn.close()
        return user_id

    @staticmethod
    def verify_password(user, password):
        if not user:
            return False
        return check_password_hash(user["password_hash"], password)

    @staticmethod
    def update_profile(user_id, full_name, email):
        conn = get_db_connection()
        conn.execute(
            "UPDATE users SET full_name = ?, email = ? WHERE id = ?",
            (full_name, email, user_id),
        )
        conn.commit()
        conn.close()

    @staticmethod
    def update_password(user_id, new_password):
        conn = get_db_connection()
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (generate_password_hash(new_password), user_id),
        )
        conn.commit()
        conn.close()

    @staticmethod
    def admin_update(user_id, full_name, email, role, is_active, new_password=None):
        conn = get_db_connection()
        if new_password:
            conn.execute(
                """UPDATE users
                   SET full_name = ?, email = ?, role = ?, is_active = ?, password_hash = ?
                   WHERE id = ?""",
                (full_name, email, role, is_active, generate_password_hash(new_password), user_id),
            )
        else:
            conn.execute(
                """UPDATE users
                   SET full_name = ?, email = ?, role = ?, is_active = ?
                   WHERE id = ?""",
                (full_name, email, role, is_active, user_id),
            )
        conn.commit()
        conn.close()

    @staticmethod
    def toggle_active(user_id):
        conn = get_db_connection()
        conn.execute(
            "UPDATE users SET is_active = CASE WHEN is_active = 1 THEN 0 ELSE 1 END WHERE id = ?",
            (user_id,),
        )
        conn.commit()
        conn.close()

    @staticmethod
    def delete(user_id):
        conn = get_db_connection()
        conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()
        conn.close()
