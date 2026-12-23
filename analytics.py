from datetime import datetime, timedelta, timezone
from models.db import get_db_connection

VN_TZ = timezone(timedelta(hours=7))  # Tránh lệch ngày do server Vercel chạy giờ UTC


def linear_forecast(values, days_ahead=3):
    """Dự báo tuyến tính đơn giản bằng Python thuần (không cần numpy/sklearn)."""
    n = len(values)
    if n < 2:
        fallback = round(values[-1]) if values else 0
        return [fallback] * days_ahead

    x_mean = (n - 1) / 2
    y_mean = sum(values) / n
    denom = sum((i - x_mean) ** 2 for i in range(n))
    slope = (
        sum((i - x_mean) * (y - y_mean) for i, y in enumerate(values)) / denom
        if denom
        else 0
    )
    intercept = y_mean - slope * x_mean
    return [max(0, round(slope * (n + j) + intercept)) for j in range(days_ahead)]


def build_dashboard_analytics(total_users=None):
    today = datetime.now(VN_TZ).date()
    days_7 = [(today - timedelta(days=i)).isoformat() for i in range(6, -1, -1)]
    future_3 = [(today + timedelta(days=i)).isoformat() for i in range(1, 4)]
    cutoff_7 = days_7[0]
    cutoff_14 = (today - timedelta(days=13)).isoformat()
    cutoff_30 = (today - timedelta(days=29)).isoformat()

    conn = get_db_connection()
    try:
        # 1) Lượt đọc 7 ngày qua + dự báo 3 ngày tới (đổi UTC sang giờ VN +7)
        rows = conn.execute(
            """
            SELECT SUBSTR(datetime(read_at, '+7 hours'), 1, 10) AS day, COUNT(*) AS cnt
            FROM reading_history
            WHERE SUBSTR(datetime(read_at, '+7 hours'), 1, 10) >= ?
            GROUP BY day
            """,
            (cutoff_7,),
        ).fetchall()
        day_map = {r["day"]: r["cnt"] for r in rows}

        actual_vals = [day_map.get(d, 0) for d in days_7]
        reads_7d = sum(actual_vals)
        avg_actual = reads_7d / len(actual_vals)
        avg_7d = round(avg_actual, 1)
        forecast_vals = linear_forecast(actual_vals, days_ahead=3)

        avg_forecast = sum(forecast_vals) / len(forecast_vals)
        trend_pct = (
            round((avg_forecast - avg_actual) / avg_actual * 100, 1)
            if avg_actual > 0
            else None
        )

        fmt = lambda iso: f"{iso[8:10]}/{iso[5:7]}"
        trend_labels = [fmt(d) for d in days_7] + [fmt(d) for d in future_3]
        actual_series = actual_vals + [None, None, None]
        # Nối từ điểm thực tế cuối cùng để đường nét đứt không bị đứt quãng
        forecast_series = (
            [None] * (len(actual_vals) - 1) + [actual_vals[-1]] + forecast_vals
        )

        # 2) Phân bố lượt đọc theo thể loại (Top 4 + Khác)
        cat_rows = conn.execute(
            """
            SELECT c.name AS name, COALESCE(SUM(b.views), 0) AS total
            FROM categories c
            LEFT JOIN books b ON b.category_id = c.id
            GROUP BY c.id, c.name
            HAVING total > 0
            ORDER BY total DESC
            """
        ).fetchall()
        top_cat_names = [r["name"] for r in cat_rows[:2]]
        cat_labels = [r["name"] for r in cat_rows[:4]]
        cat_values = [r["total"] for r in cat_rows[:4]]
        other_total = sum(r["total"] for r in cat_rows[4:])
        if other_total > 0:
            cat_labels.append("Khác")
            cat_values.append(other_total)

        # 3) Tỷ lệ sách đã có lượt đọc
        book_row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_books,
                COALESCE(SUM(CASE WHEN COALESCE(views, 0) > 0 THEN 1 ELSE 0 END), 0) AS read_books
            FROM books
            """
        ).fetchone()
        total_books = book_row["total_books"] if book_row else 0
        read_books = book_row["read_books"] if book_row else 0
        read_books_rate = (
            round(read_books / total_books * 100, 1) if total_books > 0 else 0
        )

        # 4) Thống kê người dùng mới & ước tính 30 ngày tới
        user_row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_users,
                COALESCE(SUM(CASE WHEN SUBSTR(datetime(created_at, '+7 hours'), 1, 10) >= ? THEN 1 ELSE 0 END), 0) AS new_7d,
                COALESCE(SUM(CASE WHEN SUBSTR(datetime(created_at, '+7 hours'), 1, 10) >= ? THEN 1 ELSE 0 END), 0) AS new_30d
            FROM users
            """,
            (cutoff_7, cutoff_30),
        ).fetchone()
        if total_users is None:
            total_users = user_row["total_users"] if user_row else 0
        new_users_7d = user_row["new_7d"] if user_row else 0
        new_users_30d = user_row["new_30d"] if user_row else 0
        projected_total_30d = total_users + new_users_30d
        user_growth_pct = (
            round(new_users_30d / total_users * 100, 1)
            if total_users > 0
            else None
        )

        # 5) Sách đang tăng nóng (so 7 ngày gần nhất với 7 ngày trước đó)
        hot_rows = conn.execute(
            """
            SELECT b.id,
                   b.title,
                   SUM(CASE WHEN SUBSTR(datetime(r.read_at, '+7 hours'), 1, 10) >= ? THEN 1 ELSE 0 END) AS recent,
                   SUM(CASE WHEN SUBSTR(datetime(r.read_at, '+7 hours'), 1, 10) <  ? THEN 1 ELSE 0 END) AS prev
            FROM reading_history r
            JOIN books b ON b.id = r.book_id
            WHERE SUBSTR(datetime(r.read_at, '+7 hours'), 1, 10) >= ?
            GROUP BY b.id, b.title
            HAVING recent > 0
            ORDER BY (recent - prev) DESC, recent DESC
            LIMIT 3
            """,
            (cutoff_7, cutoff_7, cutoff_14),
        ).fetchall()
    finally:
        conn.close()

    hot_books = []
    for r in hot_rows:
        diff = r["recent"] - r["prev"]
        pct = round(diff / r["prev"] * 100) if r["prev"] > 0 else None
        hot_books.append({
            "id": r["id"],
            "title": r["title"],
            "recent": r["recent"],
            "diff": diff,
            "pct": pct,
        })

    return {
        "trend_labels": trend_labels,
        "actual_series": actual_series,
        "forecast_series": forecast_series,
        "trend_pct": trend_pct,
        "reads_7d": reads_7d,
        "avg_7d": avg_7d,
        "cat_labels": cat_labels,
        "cat_values": cat_values,
        "top_cat_names": top_cat_names,
        "read_books": read_books,
        "read_books_rate": read_books_rate,
        "new_users_7d": new_users_7d,
        "new_users_30d": new_users_30d,
        "projected_total_30d": projected_total_30d,
        "user_growth_pct": user_growth_pct,
        "hot_books": hot_books,
    }