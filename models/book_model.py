from models.db import get_db_connection
from utils import tokens, unaccent

PER_PAGE = 12

# Phạm vi tìm kiếm -> tên cột (khớp alias trong BASE_SELECT)
SCOPES = {
    "all": ["title", "author", "category_name", "description", "tags"],
    "title": ["title"],
    "author": ["author"],
    "category": ["category_name"],
}

SORTS = {
    "relevance": "relevance",
    "newest": "newest",
    "popular": "popular",
    "title": "title",
    "author": "author",
    "year": "year",
}

BASE_SELECT = """
    SELECT b.*, c.name AS category_name
    FROM books b
    LEFT JOIN categories c ON b.category_id = c.id
"""


def _norm(value):
    return unaccent(str(value or "")).lower()


def _to_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


class BookModel:
    @staticmethod
    def search(q="", scope="all", category_id=None, author="", sort="relevance",
               page=1, per_page=PER_PAGE):
        """Tìm sách theo từ khóa (không phân biệt hoa thường và dấu).
        Lọc và sắp xếp bằng Python để chạy được trên cả Turso từ xa lẫn SQLite cục bộ."""
        scope = scope if scope in SCOPES else "all"
        where, params = ["1=1"], []

        if category_id:
            where.append("b.category_id = ?")
            params.append(category_id)
        if author:
            where.append("b.author = ?")
            params.append(author)

        where_sql = " WHERE " + " AND ".join(where)

        conn = get_db_connection()
        try:
            rows = conn.execute(f"{BASE_SELECT} {where_sql}", params).fetchall()
        finally:
            conn.close()

        toks = [_norm(t) for t in tokens(q or "") if t]
        if toks:
            fields = SCOPES[scope]
            rows = [
                r for r in rows
                if all(any(tok in _norm(r[col]) for col in fields) for tok in toks)
            ]

        if sort == "relevance":
            if toks:
                full = _norm(q or "").strip()

                def _relevance_key(r):
                    title_norm = _norm(r["title"])
                    author_norm = _norm(r["author"])
                    cat_norm = _norm(r["category_name"])
                    if title_norm.startswith(full):
                        rank = 0
                    elif full in title_norm:
                        rank = 1
                    elif full in author_norm:
                        rank = 2
                    elif full in cat_norm:
                        rank = 3
                    else:
                        rank = 4
                    return (rank, -_to_int(r["views"]), -_to_int(r["id"]))

                rows.sort(key=_relevance_key)
            else:
                rows.sort(key=lambda r: (str(r["created_at"] or ""), _to_int(r["id"])), reverse=True)
        elif sort == "popular":
            rows.sort(key=lambda r: (_to_int(r["views"]), _to_int(r["id"])), reverse=True)
        elif sort == "title":
            rows.sort(key=lambda r: (_norm(r["title"]), _to_int(r["id"])))
        elif sort == "author":
            rows.sort(key=lambda r: (_norm(r["author"]), _norm(r["title"])))
        elif sort == "year":
            def _year_key(r):
                y = r["publish_year"]
                has_year = y not in (None, "")
                return (has_year, _to_int(y) if has_year else 0, _to_int(r["id"]))

            rows.sort(key=_year_key, reverse=True)
        else:  # "newest" và mặc định
            rows.sort(key=lambda r: (str(r["created_at"] or ""), _to_int(r["id"])), reverse=True)

        total = len(rows)
        page = max(1, _to_int(page, 1))
        per_page = max(1, _to_int(per_page, PER_PAGE))
        start = (page - 1) * per_page
        return rows[start:start + per_page], total

    @staticmethod
    def get_all(search="", category_id=None, sort="newest"):
        rows, _ = BookModel.search(q=search, category_id=category_id, sort=sort,
                                   page=1, per_page=10_000)
        return rows

    @staticmethod
    def suggest(q, limit=6):
        """Gợi ý nhanh khi gõ: tên sách, tác giả, thể loại."""
        toks = [_norm(t) for t in tokens(q or "") if t]
        if not toks:
            return []

        conn = get_db_connection()
        try:
            books = conn.execute(
                "SELECT id, title, author FROM books ORDER BY views DESC"
            ).fetchall()
            categories = conn.execute(
                "SELECT c.id, c.name, COUNT(b.id) AS n "
                "FROM categories c LEFT JOIN books b ON b.category_id = c.id "
                "GROUP BY c.id"
            ).fetchall()
        finally:
            conn.close()

        def _match_all(text):
            norm = _norm(text)
            return all(t in norm for t in toks)

        out = []
        for r in [b for b in books if _match_all(b["title"])][:limit]:
            out.append({"type": "title", "label": r["title"], "sub": r["author"], "id": r["id"]})

        author_counts = {}
        for b in books:
            a = b["author"] or ""
            if a and _match_all(a):
                author_counts[a] = author_counts.get(a, 0) + 1
        for a, n in sorted(author_counts.items(), key=lambda item: -item[1])[:3]:
            out.append({"type": "author", "label": a, "sub": f"{n} cuốn"})

        for r in [c for c in categories if _match_all(c["name"])][:3]:
            out.append({"type": "category", "label": r["name"], "sub": f"{r['n']} cuốn", "id": r["id"]})
        return out

    @staticmethod
    def get_authors(limit=8):
        conn = get_db_connection()
        try:
            rows = conn.execute(
                "SELECT author, COUNT(*) AS book_count FROM books "
                "GROUP BY author ORDER BY book_count DESC, author ASC LIMIT ?", (limit,)
            ).fetchall()
        finally:
            conn.close()
        return rows

    @staticmethod
    def get_popular(limit=4):
        conn = get_db_connection()
        try:
            books = conn.execute(
                f"{BASE_SELECT} ORDER BY b.views DESC, b.id DESC LIMIT ?", (limit,)
            ).fetchall()
        finally:
            conn.close()
        return books

    @staticmethod
    def get_related(book, limit=4):
        """Sách cùng thể loại hoặc cùng tác giả."""
        conn = get_db_connection()
        try:
            books = conn.execute(
                f"{BASE_SELECT} WHERE b.id != ? AND (b.category_id = ? OR b.author = ?) "
                f"ORDER BY (b.author = ?) DESC, b.views DESC LIMIT ?",
                (book["id"], book["category_id"], book["author"], book["author"], limit),
            ).fetchall()
        finally:
            conn.close()
        return books

    @staticmethod
    def get_by_id(book_id):
        conn = get_db_connection()
        try:
            book = conn.execute(f"{BASE_SELECT} WHERE b.id = ?", (book_id,)).fetchone()
        finally:
            conn.close()
        return book

    @staticmethod
    def increment_views(book_id):
        conn = get_db_connection()
        try:
            conn.execute("UPDATE books SET views = views + 1 WHERE id = ?", (book_id,))
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def create(title, author, category_id, description, content, cover_color="#2c3e50",
               publish_year=None, tags=""):
        conn = get_db_connection()
        try:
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
            return book_id
        finally:
            conn.close()

    @staticmethod
    def update(book_id, title, author, category_id, description, content, cover_color,
               publish_year=None, tags=""):
        conn = get_db_connection()
        try:
            conn.execute(
                """UPDATE books SET title = ?, author = ?, category_id = ?, description = ?,
                       content = ?, cover_color = ?, publish_year = ?, tags = ?
                   WHERE id = ?""",
                (title, author, category_id or None, description, content, cover_color,
                 publish_year or None, tags, book_id),
            )
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def delete(book_id):
        conn = get_db_connection()
        try:
            conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
            conn.commit()
        finally:
            conn.close()


class CategoryModel:
    @staticmethod
    def get_all():
        conn = get_db_connection()
        try:
            categories = conn.execute(
                """SELECT c.*, COUNT(b.id) AS book_count
                   FROM categories c LEFT JOIN books b ON c.id = b.category_id
                   GROUP BY c.id ORDER BY c.name ASC"""
            ).fetchall()
        finally:
            conn.close()
        return categories

    @staticmethod
    def get_by_id(category_id):
        conn = get_db_connection()
        try:
            row = conn.execute("SELECT * FROM categories WHERE id = ?", (category_id,)).fetchone()
        finally:
            conn.close()
        return row

    @staticmethod
    def create(name, description=""):
        conn = get_db_connection()
        try:
            conn.execute("INSERT INTO categories (name, description) VALUES (?, ?)", (name, description))
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def update(category_id, name, description=""):
        conn = get_db_connection()
        try:
            conn.execute("UPDATE categories SET name = ?, description = ? WHERE id = ?",
                         (name, description, category_id))
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def delete(category_id):
        conn = get_db_connection()
        try:
            conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))
            conn.commit()
        finally:
            conn.close()