from models.db import get_db_connection
from utils import tokens, unaccent

PER_PAGE = 12

# Phạm vi tìm kiếm -> các cột được so khớp
SCOPES = {
    "all": ["b.title", "b.author", "c.name", "b.description", "b.tags"],
    "title": ["b.title"],
    "author": ["b.author"],
    "category": ["c.name"],
}

SORTS = {
    "relevance": "relevance",
    "newest": "b.created_at DESC, b.id DESC",
    "popular": "b.views DESC, b.id DESC",
    "title": "unaccent(b.title) ASC",
    "author": "unaccent(b.author) ASC, unaccent(b.title) ASC",
    "year": "b.publish_year DESC, b.id DESC",
}

BASE_SELECT = """
    SELECT b.*, c.name AS category_name
    FROM books b
    LEFT JOIN categories c ON b.category_id = c.id
"""


class BookModel:
    @staticmethod
    def search(q="", scope="all", category_id=None, author="", sort="relevance",
               page=1, per_page=PER_PAGE):
        """Tìm sách theo từ khóa (không phân biệt hoa thường và dấu).
        Mọi từ trong q phải xuất hiện ở ít nhất một cột thuộc phạm vi tìm kiếm."""
        scope = scope if scope in SCOPES else "all"
        where, params = ["1=1"], []

        for tok in tokens(q):
            cols = " OR ".join(f"unaccent({col}) LIKE ?" for col in SCOPES[scope])
            where.append(f"({cols})")
            params.extend([f"%{tok}%"] * len(SCOPES[scope]))

        if category_id:
            where.append("b.category_id = ?")
            params.append(category_id)
        if author:
            where.append("b.author = ?")
            params.append(author)

        where_sql = " WHERE " + " AND ".join(where)

        if sort == "relevance":
            if tokens(q):
                full = unaccent(q).strip()
                # Khớp tên sách -> khớp tác giả -> khớp thể loại/mô tả
                order = (
                    "CASE WHEN unaccent(b.title) LIKE ? THEN 0 "
                    "WHEN unaccent(b.title) LIKE ? THEN 1 "
                    "WHEN unaccent(b.author) LIKE ? THEN 2 "
                    "WHEN unaccent(c.name) LIKE ? THEN 3 ELSE 4 END, b.views DESC, b.id DESC"
                )
                order_params = [f"{full}%", f"%{full}%", f"%{full}%", f"%{full}%"]
            else:
                order, order_params = SORTS["newest"], []
        else:
            order, order_params = SORTS.get(sort, SORTS["newest"]), []

        conn = get_db_connection()
        total = conn.execute(
            f"SELECT COUNT(*) FROM books b LEFT JOIN categories c ON b.category_id = c.id {where_sql}",
            params,
        ).fetchone()[0]
        page = max(1, page)
        rows = conn.execute(
            f"{BASE_SELECT} {where_sql} ORDER BY {order} LIMIT ? OFFSET ?",
            params + order_params + [per_page, (page - 1) * per_page],
        ).fetchall()
        conn.close()
        return rows, total

    @staticmethod
    def get_all(search="", category_id=None, sort="newest"):
        rows, _ = BookModel.search(q=search, category_id=category_id, sort=sort,
                                   page=1, per_page=10_000)
        return rows

    @staticmethod
    def suggest(q, limit=6):
        """Gợi ý nhanh khi gõ: tên sách, tác giả, thể loại."""
        toks = tokens(q)
        if not toks:
            return []
        conn = get_db_connection()
        like = lambda col: " AND ".join([f"unaccent({col}) LIKE ?"] * len(toks))
        args = [f"%{t}%" for t in toks]
        out = []
        for r in conn.execute(
            f"SELECT id, title, author FROM books b WHERE {like('title')} "
            f"ORDER BY views DESC LIMIT ?", args + [limit]).fetchall():
            out.append({"type": "title", "label": r["title"], "sub": r["author"], "id": r["id"]})
        for r in conn.execute(
            f"SELECT author, COUNT(*) n FROM books WHERE {like('author')} "
            f"GROUP BY author ORDER BY n DESC LIMIT 3", args).fetchall():
            out.append({"type": "author", "label": r["author"], "sub": f"{r['n']} cuốn"})
        for r in conn.execute(
            f"SELECT c.id, c.name, COUNT(b.id) n FROM categories c LEFT JOIN books b ON b.category_id = c.id "
            f"WHERE {like('c.name')} GROUP BY c.id LIMIT 3", args).fetchall():
            out.append({"type": "category", "label": r["name"], "sub": f"{r['n']} cuốn", "id": r["id"]})
        conn.close()
        return out

    @staticmethod
    def get_authors(limit=8):
        conn = get_db_connection()
        rows = conn.execute(
            "SELECT author, COUNT(*) AS book_count FROM books "
            "GROUP BY author ORDER BY book_count DESC, author ASC LIMIT ?", (limit,)
        ).fetchall()
        conn.close()
        return rows

    @staticmethod
    def get_popular(limit=4):
        conn = get_db_connection()
        books = conn.execute(
            f"{BASE_SELECT} ORDER BY b.views DESC, b.id DESC LIMIT ?", (limit,)
        ).fetchall()
        conn.close()
        return books

    @staticmethod
    def get_related(book, limit=4):
        """Sách cùng thể loại hoặc cùng tác giả."""
        conn = get_db_connection()
        books = conn.execute(
            f"{BASE_SELECT} WHERE b.id != ? AND (b.category_id = ? OR b.author = ?) "
            f"ORDER BY (b.author = ?) DESC, b.views DESC LIMIT ?",
            (book["id"], book["category_id"], book["author"], book["author"], limit),
        ).fetchall()
        conn.close()
        return books

    @staticmethod
    def get_by_id(book_id):
        conn = get_db_connection()
        book = conn.execute(f"{BASE_SELECT} WHERE b.id = ?", (book_id,)).fetchone()
        conn.close()
        return book

    @staticmethod
    def increment_views(book_id):
        conn = get_db_connection()
        conn.execute("UPDATE books SET views = views + 1 WHERE id = ?", (book_id,))
        conn.commit()
        conn.close()

    @staticmethod
    def create(title, author, category_id, description, content, cover_color="#2c3e50",
               publish_year=None, tags=""):
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO books (title, author, category_id, description, content,
                                  cover_color, publish_year, tags)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (title, author, category_id or None, description, content, cover_color,
             publish_year or None, tags),
        )
        book_id = cur.lastrowid
        conn.commit()
        conn.close()
        return book_id

    @staticmethod
    def update(book_id, title, author, category_id, description, content, cover_color,
               publish_year=None, tags=""):
        conn = get_db_connection()
        conn.execute(
            """UPDATE books SET title = ?, author = ?, category_id = ?, description = ?,
                   content = ?, cover_color = ?, publish_year = ?, tags = ?
               WHERE id = ?""",
            (title, author, category_id or None, description, content, cover_color,
             publish_year or None, tags, book_id),
        )
        conn.commit()
        conn.close()

    @staticmethod
    def delete(book_id):
        conn = get_db_connection()
        conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
        conn.commit()
        conn.close()


class CategoryModel:
    @staticmethod
    def get_all():
        conn = get_db_connection()
        categories = conn.execute(
            """SELECT c.*, COUNT(b.id) AS book_count
               FROM categories c LEFT JOIN books b ON c.id = b.category_id
               GROUP BY c.id ORDER BY c.name ASC"""
        ).fetchall()
        conn.close()
        return categories

    @staticmethod
    def get_by_id(category_id):
        conn = get_db_connection()
        row = conn.execute("SELECT * FROM categories WHERE id = ?", (category_id,)).fetchone()
        conn.close()
        return row

    @staticmethod
    def create(name, description=""):
        conn = get_db_connection()
        conn.execute("INSERT INTO categories (name, description) VALUES (?, ?)", (name, description))
        conn.commit()
        conn.close()

    @staticmethod
    def update(category_id, name, description=""):
        conn = get_db_connection()
        conn.execute("UPDATE categories SET name = ?, description = ? WHERE id = ?",
                     (name, description, category_id))
        conn.commit()
        conn.close()

    @staticmethod
    def delete(category_id):
        conn = get_db_connection()
        conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        conn.commit()
        conn.close()
