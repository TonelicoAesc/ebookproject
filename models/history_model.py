from models.db import get_db_connection


class HistoryModel:
    @staticmethod
    def add_activity(user_id, action):
        conn = get_db_connection()
        conn.execute(
            "INSERT INTO activity_logs (user_id, action) VALUES (?, ?)",
            (user_id, action),
        )
        conn.commit()
        conn.close()

    @staticmethod
    def get_activity_logs(limit=100):
        conn = get_db_connection()
        logs = conn.execute(
            """SELECT a.*, u.username, u.full_name
               FROM activity_logs a
               LEFT JOIN users u ON a.user_id = u.id
               ORDER BY a.created_at DESC, a.id DESC
               LIMIT ?""",
            (limit,),
        ).fetchall()
        conn.close()
        return logs

    @staticmethod
    def add_reading_history(user_id, book_id):
        conn = get_db_connection()
        conn.execute(
            "INSERT INTO reading_history (user_id, book_id) VALUES (?, ?)",
            (user_id, book_id),
        )
        conn.commit()
        conn.close()

    @staticmethod
    def get_reading_history(user_id):
        conn = get_db_connection()
        rows = conn.execute(
            """SELECT rh.read_at, b.id AS book_id, b.title, b.author, b.views, c.name AS category_name
               FROM reading_history rh
               JOIN books b ON rh.book_id = b.id
               LEFT JOIN categories c ON b.category_id = c.id
               WHERE rh.user_id = ?
               ORDER BY rh.read_at DESC, rh.id DESC
               LIMIT 50""",
            (user_id,),
        ).fetchall()
        conn.close()
        return rows

    @staticmethod
    def is_favorite(user_id, book_id):
        conn = get_db_connection()
        row = conn.execute(
            "SELECT 1 FROM favorites WHERE user_id = ? AND book_id = ?",
            (user_id, book_id),
        ).fetchone()
        conn.close()
        return row is not None

    @staticmethod
    def toggle_favorite(user_id, book_id):
        conn = get_db_connection()
        existing = conn.execute(
            "SELECT id FROM favorites WHERE user_id = ? AND book_id = ?",
            (user_id, book_id),
        ).fetchone()
        if existing:
            conn.execute("DELETE FROM favorites WHERE id = ?", (existing["id"],))
            added = False
        else:
            conn.execute(
                "INSERT INTO favorites (user_id, book_id) VALUES (?, ?)",
                (user_id, book_id),
            )
            added = True
        conn.commit()
        conn.close()
        return added

    @staticmethod
    def get_favorites(user_id):
        conn = get_db_connection()
        books = conn.execute(
            """SELECT b.*, c.name AS category_name, f.created_at AS favorited_at
               FROM favorites f
               JOIN books b ON f.book_id = b.id
               LEFT JOIN categories c ON b.category_id = c.id
               WHERE f.user_id = ?
               ORDER BY f.created_at DESC""",
            (user_id,),
        ).fetchall()
        conn.close()
        return books

    @staticmethod
    def get_system_stats():
        conn = get_db_connection()
        stats = {
            "total_users": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
            "active_users": conn.execute("SELECT COUNT(*) FROM users WHERE is_active = 1").fetchone()[0],
            "locked_users": conn.execute("SELECT COUNT(*) FROM users WHERE is_active = 0").fetchone()[0],
            "total_books": conn.execute("SELECT COUNT(*) FROM books").fetchone()[0],
            "total_categories": conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0],
            "total_views": conn.execute("SELECT COALESCE(SUM(views), 0) FROM books").fetchone()[0],
        }
        conn.close()
        return stats
