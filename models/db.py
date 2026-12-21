import base64
import json
import math
import os
import sqlite3
import urllib.error
import urllib.request

from werkzeug.security import generate_password_hash
from config import Config
from utils import unaccent


class TursoRow:
    """Tương thích sqlite3.Row: truy cập được cả theo index row[0] lẫn tên cột row['name']."""

    def __init__(self, cols, values):
        self._cols = list(cols)
        self._values = list(values)
        self._map = {}
        self._map_lower = {}
        for i, c in enumerate(self._cols):
            self._map.setdefault(c, i)
            self._map_lower.setdefault(c.lower(), i)

    def __getitem__(self, key):
        if isinstance(key, (int, slice)):
            return self._values[key]
        if key in self._map:
            return self._values[self._map[key]]
        low = str(key).lower()
        if low in self._map_lower:
            return self._values[self._map_lower[low]]
        raise IndexError(f"No item with that key: {key}")

    def keys(self):
        return list(self._cols)

    def __iter__(self):
        return iter(self._values)

    def __len__(self):
        return len(self._values)

    def __repr__(self):
        return repr(dict(zip(self._cols, self._values)))


def _normalize_pipeline_url(url):
    url = url.strip().rstrip("/")
    for prefix in ("libsql://", "turso://", "wss://"):
        if url.startswith(prefix):
            url = "https://" + url[len(prefix):]
            break
    else:
        if url.startswith("ws://"):
            url = "http://" + url[len("ws://"):]
    return url if url.endswith("/v2/pipeline") else f"{url}/v2/pipeline"


def _encode_arg(value):
    if value is None:
        return {"type": "null"}
    if isinstance(value, bool):
        return {"type": "integer", "value": "1" if value else "0"}
    if isinstance(value, int):
        return {"type": "integer", "value": str(value)}
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"Turso không hỗ trợ giá trị float: {value}")
        return {"type": "float", "value": value}
    if isinstance(value, (bytes, bytearray, memoryview)):
        return {
            "type": "blob",
            "base64": base64.b64encode(bytes(value)).decode("ascii"),
        }
    return {"type": "text", "value": str(value)}


def _decode_val(cell):
    t = cell.get("type")
    if t == "null":
        return None
    if t == "integer":
        return int(cell["value"])
    if t == "float":
        return float(cell["value"])
    if t == "text":
        return cell["value"]
    if t == "blob":
        return base64.b64decode(cell["base64"])
    return cell.get("value")


def _build_stmt(sql, params=None):
    stmt = {"sql": sql}
    if not params:
        return stmt
    if isinstance(params, dict):
        stmt["named_args"] = [
            {"name": str(k).lstrip(":@$"), "value": _encode_arg(v)}
            for k, v in params.items()
        ]
    else:
        stmt["args"] = [_encode_arg(v) for v in params]
    return stmt


def _raise_db_error(err_obj):
    msg = err_obj.get("message", "Lỗi Turso không xác định")
    code = str(err_obj.get("code", "")).upper()
    if "CONSTRAINT" in msg.upper() or "CONSTRAINT" in code:
        raise sqlite3.IntegrityError(msg)
    raise sqlite3.OperationalError(msg)


class TursoCursor:
    arraysize = 1

    def __init__(self, conn):
        self._conn = conn
        self._cols = []
        self._rows = []
        self._pos = 0
        self.description = None
        self.lastrowid = None
        self.rowcount = -1

    def execute(self, sql, params=None):
        normalized = sql.strip().rstrip(";").upper().replace(" ", "")
        if normalized == "PRAGMAFOREIGN_KEYS=ON":
            self._conn._foreign_keys = True
            self._rows = []
            self._pos = 0
            return self
        if normalized == "PRAGMAFOREIGN_KEYS=OFF":
            self._conn._foreign_keys = False
            self._rows = []
            self._pos = 0
            return self

        requests = []
        if self._conn._foreign_keys:
            requests.append({"type": "execute", "stmt": {"sql": "PRAGMA foreign_keys = ON"}})
        stmt_idx = len(requests)
        requests.append({"type": "execute", "stmt": _build_stmt(sql, params)})
        requests.append({"type": "close"})

        data = self._conn._send_pipeline(requests)
        result = data["results"][stmt_idx]["response"]["result"]

        cols = [c["name"] for c in result.get("cols", [])]
        self._cols = cols
        self.description = [(c, None, None, None, None, None, None) for c in cols] if cols else None
        self._rows = [
            TursoRow(cols, [_decode_val(cell) for cell in raw_row])
            for raw_row in result.get("rows", [])
        ]
        self._pos = 0
        raw_id = result.get("last_insert_rowid")
        self.lastrowid = int(raw_id) if raw_id is not None else None
        self.rowcount = result.get("affected_row_count", -1)
        return self

    def executemany(self, sql, seq_of_params):
        rows = list(seq_of_params)
        if not rows:
            self._rows = []
            self._pos = 0
            self.rowcount = 0
            self.lastrowid = None
            return self

        open_reqs = []
        if self._conn._foreign_keys:
            open_reqs.append({"type": "execute", "stmt": {"sql": "PRAGMA foreign_keys = ON"}})
        open_reqs.append({"type": "execute", "stmt": {"sql": "BEGIN"}})

        data = self._conn._send_pipeline(open_reqs, baton=None)
        baton = data.get("baton")
        sticky_url = data.get("base_url")
        if sticky_url:
            sticky_url = _normalize_pipeline_url(sticky_url)
        if not baton:
            raise sqlite3.OperationalError("Turso không trả về baton cho transaction.")

        try:
            exec_reqs = [{"type": "execute", "stmt": _build_stmt(sql, p)} for p in rows]
            res_data = self._conn._send_pipeline(
                exec_reqs, baton=baton, url=sticky_url, raise_on_error=False
            )
            baton = res_data.get("baton")
            if res_data.get("base_url"):
                sticky_url = _normalize_pipeline_url(res_data["base_url"])

            total_affected = 0
            last_id = None
            for item in res_data.get("results", []):
                if item.get("type") == "error":
                    _raise_db_error(item.get("error", {}))
                r = item.get("response", {}).get("result", {})
                total_affected += r.get("affected_row_count", 0)
                if r.get("last_insert_rowid") is not None:
                    last_id = int(r["last_insert_rowid"])

            if baton:
                self._conn._send_pipeline(
                    [{"type": "execute", "stmt": {"sql": "COMMIT"}}, {"type": "close"}],
                    baton=baton,
                    url=sticky_url,
                )
                baton = None

            self._rows = []
            self._pos = 0
            self.rowcount = total_affected
            self.lastrowid = last_id
            self.description = None
            return self
        except Exception:
            if baton:
                try:
                    self._conn._send_pipeline(
                        [{"type": "execute", "stmt": {"sql": "ROLLBACK"}}, {"type": "close"}],
                        baton=baton,
                        url=sticky_url,
                        raise_on_error=False,
                    )
                except Exception:
                    pass
            raise

    def fetchone(self):
        if self._pos >= len(self._rows):
            return None
        row = self._rows[self._pos]
        self._pos += 1
        return row

    def fetchall(self):
        rows = self._rows[self._pos:]
        self._pos = len(self._rows)
        return rows

    def fetchmany(self, size=None):
        n = self.arraysize if size is None else size
        rows = self._rows[self._pos:self._pos + n]
        self._pos += len(rows)
        return rows

    def __iter__(self):
        return self

    def __next__(self):
        row = self.fetchone()
        if row is None:
            raise StopIteration
        return row

    def close(self):
        pass


class TursoConnection:
    def __init__(self, database_url, auth_token):
        self._pipeline_url = _normalize_pipeline_url(database_url)
        self._auth_token = auth_token.strip()
        self._foreign_keys = False
        self.row_factory = None

    def _send_pipeline(self, requests, baton=None, url=None, raise_on_error=True):
        payload = json.dumps({"baton": baton, "requests": requests}).encode("utf-8")
        req = urllib.request.Request(
            url or self._pipeline_url,
            data=payload,
            method="POST",
            headers={
                "Authorization": f"Bearer {self._auth_token}",
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise sqlite3.OperationalError(f"Turso HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise sqlite3.OperationalError(f"Không kết nối được Turso: {exc.reason}") from exc

        if raise_on_error:
            for item in data.get("results", []):
                if item.get("type") == "error":
                    _raise_db_error(item.get("error", {}))
        return data

    def _execute_ddl_batch(self, statements):
        reqs = [{"type": "execute", "stmt": {"sql": s}} for s in statements]
        reqs.append({"type": "close"})
        self._send_pipeline(reqs)

    def cursor(self):
        return TursoCursor(self)

    def execute(self, sql, params=None):
        return self.cursor().execute(sql, params)

    def executemany(self, sql, seq_of_params):
        return self.cursor().executemany(sql, seq_of_params)

    def create_function(self, *args, **kwargs):
        # Turso từ xa không hỗ trợ Python UDF (create_function)
        pass

    def commit(self):
        pass

    def rollback(self):
        pass

    def close(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        return False


def get_db_connection():
    turso_url = os.environ.get("TURSO_DATABASE_URL", "").strip()
    if turso_url:
        turso_token = os.environ.get("TURSO_AUTH_TOKEN", "").strip()
        if not turso_token:
            raise RuntimeError("Thiếu biến môi trường TURSO_AUTH_TOKEN.")
        conn = TursoConnection(turso_url, turso_token)
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    if os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV") or os.path.isdir("/var/task"):
        found_keys = sorted(
            k for k in os.environ if "TURSO" in k.upper() or "LIBSQL" in k.upper()
        )
        raise RuntimeError(
            f"Thiếu biến môi trường TURSO_DATABASE_URL trên Vercel. Các biến Turso/libSQL hiện thấy: {found_keys}"
        )

    conn = sqlite3.connect(Config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    # Hàm bỏ dấu để tìm kiếm tiếng Việt khi chạy SQLite cục bộ
    conn.create_function("unaccent", 1, unaccent, deterministic=True)
    return conn


def _add_column_if_missing(cur, table, column, ddl):
    cols = [r["name"] for r in cur.execute(f"PRAGMA table_info({table})").fetchall()]
    if column not in cols:
        cur.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")


SAMPLE_CATEGORIES = [
    ("Lập trình & CNTT", "Sách về Python, Web, Cơ sở dữ liệu và Khoa học máy tính."),
    ("Kỹ năng sống", "Sách phát triển bản thân, tư duy và quản lý thời gian."),
    ("Văn học", "Tiểu thuyết, truyện ngắn và tác phẩm văn học chọn lọc."),
    ("Kinh tế & Quản trị", "Kiến thức về kinh doanh, khởi nghiệp và tài chính."),
    ("Khoa học & Đời sống", "Khám phá thiên nhiên, biển đảo và các hiện tượng quanh ta."),
    ("Lịch sử & Văn hóa", "Lịch sử, địa lý và văn hóa các vùng miền Việt Nam."),
]

# (title, author, category_index(1-based), description, content, cover_color, views, year, tags)
SAMPLE_BOOKS = [
    ("Nhập Môn Lập Trình Python", "Phạm Minh Tiến", 1,
     "Hướng dẫn cơ bản về Python từ biến, vòng lặp, hàm đến lập trình hướng đối tượng.",
     "Chương 1: Giới thiệu Python\n\nPython là ngôn ngữ lập trình bậc cao, cú pháp rõ ràng và dễ học. Python được ứng dụng rộng rãi trong phát triển web, phân tích dữ liệu và trí tuệ nhân tạo.\n\nChương 2: Biến và kiểu dữ liệu\n\nTrong Python, bạn không cần khai báo kiểu dữ liệu tường minh. Ví dụ: x = 10 là số nguyên, name = 'Python' là chuỗi ký tự.\n\nChương 3: Hàm và Module\n\nHàm giúp chia nhỏ chương trình thành các khối dễ tái sử dụng bằng từ khóa def.",
     "#1d3557", 45, 2024, "python, lập trình, người mới bắt đầu"),
    ("Xây Dựng Web Với Flask & MVC", "Trần Trung Hiếu", 1,
     "Thực hành xây dựng ứng dụng web bằng Flask theo mô hình Model - View - Controller.",
     "Chương 1: Tổng quan Flask\n\nFlask là một micro-framework nhẹ của Python, cho phép lập trình viên tự do tổ chức cấu trúc dự án.\n\nChương 2: Mô hình MVC\n\nModel chịu trách nhiệm làm việc với cơ sở dữ liệu SQLite. Controller xử lý yêu cầu từ người dùng thông qua Blueprint. View hiển thị dữ liệu bằng Jinja2 và Bootstrap.\n\nChương 3: Bảo mật và Phân quyền\n\nLuôn băm mật khẩu bằng Werkzeug trước khi lưu vào cơ sở dữ liệu và kiểm tra quyền Admin trên từng route quản trị.",
     "#0b7285", 62, 2025, "flask, web, mvc, python"),
    ("Cơ Sở Dữ Liệu SQLite Thực Chiến", "Trần Anh Khoa", 1,
     "Cách thiết kế bảng, khóa ngoại, truy vấn SELECT/JOIN và tối ưu SQLite trong Python.",
     "Chương 1: SQLite là gì?\n\nSQLite là hệ quản trị cơ sở dữ liệu quan hệ không cần máy chủ riêng, lưu toàn bộ dữ liệu trong một tệp .db duy nhất.\n\nChương 2: Thao tác CRUD\n\nBốn thao tác nền tảng gồm INSERT (thêm), SELECT (truy vấn), UPDATE (cập nhật) và DELETE (xóa). Luôn sử dụng tham số hóa (?) để tránh lỗi SQL Injection.\n\nChương 3: Khóa ngoại và JOIN\n\nKhóa ngoại giữ cho dữ liệu nhất quán giữa các bảng. JOIN cho phép ghép dữ liệu từ nhiều bảng trong một truy vấn.",
     "#3a5a40", 38, 2024, "sqlite, cơ sở dữ liệu, sql"),
    ("Giải Thuật Và Cấu Trúc Dữ Liệu Với Python", "Phạm Minh Tiến", 1,
     "Cài đặt các thuật toán sắp xếp, tìm kiếm và cấu trúc dữ liệu cơ bản bằng Python.",
     "Chương 1: Độ phức tạp thuật toán\n\nĐộ phức tạp cho biết thời gian và bộ nhớ mà thuật toán cần khi dữ liệu tăng lên. Ký hiệu Big-O mô tả tốc độ tăng này trong trường hợp xấu nhất.\n\nChương 2: Các thuật toán sắp xếp\n\nCounting Sort, Radix Sort và Sample Sort là những thuật toán sắp xếp không chỉ dựa trên so sánh, phù hợp với dữ liệu số nguyên có phạm vi giới hạn.\n\nChương 3: Tìm kiếm\n\nTìm kiếm nhị phân chỉ áp dụng cho dãy đã sắp xếp và giảm số bước tìm xuống còn log n.",
     "#6a4c93", 33, 2025, "thuật toán, sắp xếp, cấu trúc dữ liệu"),
    ("Mạng Máy Tính Căn Bản", "Trần Trung Hiếu", 1,
     "Kiến thức nền tảng về mô hình OSI, địa chỉ IP, DNS và quản trị Linux Server cho sinh viên.",
     "Chương 1: Mô hình OSI và TCP/IP\n\nMô hình OSI chia quá trình truyền dữ liệu thành bảy tầng, mỗi tầng đảm nhiệm một nhiệm vụ riêng, từ truyền tín hiệu vật lý đến ứng dụng.\n\nChương 2: Địa chỉ IP\n\nĐịa chỉ IPv4 gồm 32 bit, thường viết dưới dạng bốn số thập phân. Mặt nạ mạng xác định phần địa chỉ mạng và phần địa chỉ máy.\n\nChương 3: SSH và quản trị từ xa\n\nSSH cho phép đăng nhập và điều khiển máy chủ Linux từ xa một cách an toàn thông qua kênh mã hóa.",
     "#264653", 27, 2023, "mạng, linux, ssh, ip"),
    ("Nghệ Thuật Quản Lý Thời Gian", "Lê Hoàng Nam", 2,
     "Phương pháp Pomodoro, ma trận Eisenhower và thói quen học tập hiệu quả cho sinh viên.",
     "Chương 1: Tại sao chúng ta hay trì hoãn?\n\nTrì hoãn thường bắt nguồn từ việc mục tiêu quá lớn và thiếu bước hành động cụ thể.\n\nChương 2: Kỹ thuật Pomodoro\n\nTập trung làm việc 25 phút không xao nhãng, sau đó nghỉ 5 phút. Sau 4 chu kỳ, nghỉ dài 15-20 phút để tái tạo năng lượng.\n\nChương 3: Ma trận Eisenhower\n\nChia công việc thành bốn nhóm theo mức độ quan trọng và khẩn cấp để biết việc nào cần làm ngay, việc nào nên lên lịch.",
     "#e76f51", 29, 2023, "thời gian, pomodoro, học tập"),
    ("Đọc Nhanh Hiểu Sâu", "Lê Hoàng Nam", 2,
     "Cách đọc tài liệu hiệu quả, ghi chú thông minh và ghi nhớ kiến thức lâu hơn.",
     "Chương 1: Đọc có mục đích\n\nTrước khi đọc, hãy tự hỏi mình muốn tìm câu trả lời cho điều gì. Mục tiêu rõ ràng giúp não bộ lọc thông tin quan trọng.\n\nChương 2: Ghi chú bằng sơ đồ\n\nSơ đồ tư duy biến nội dung tuyến tính thành bức tranh tổng thể, giúp nhớ các mối liên hệ giữa ý chính và ý phụ.\n\nChương 3: Ôn tập ngắt quãng\n\nÔn lại kiến thức theo các khoảng thời gian tăng dần giúp chuyển thông tin từ trí nhớ ngắn hạn sang dài hạn.",
     "#bc6c25", 21, 2024, "đọc sách, ghi chú, trí nhớ"),
    ("Những Mùa Mưa Phố Biển", "Nguyễn Minh Châu", 3,
     "Tập truyện ngắn nhẹ nhàng về ký ức tuổi trẻ và những ngày mưa bên bờ biển.",
     "Phần 1: Chiều tháng Mười\n\nCơn mưa đầu mùa bất chợt đổ xuống con đường ven biển. Quán cà phê nhỏ góc phố vang lên tiếng nhạc cũ, nơi những người bạn cũ hẹn nhau sau nhiều năm xa cách...\n\nPhần 2: Trang sách bỏ dở\n\nTrong cuốn sách cũ kẹp một tấm vé tàu đã phai màu, ghi lại hành trình đáng nhớ nhất thời sinh viên.",
     "#6d597a", 51, 2022, "truyện ngắn, biển, tuổi trẻ"),
    ("Gió Từ Bến Cũ", "Nguyễn Minh Châu", 3,
     "Những trang văn về bến sông, chuyến đò ngang và người ở lại quê nhà.",
     "Phần 1: Chuyến đò cuối ngày\n\nCon đò ngang cập bến khi trời đã nhá nhem. Bà lái đò vẫn giữ thói quen thắp một ngọn đèn nhỏ ở mũi thuyền, dù ai cũng biết những chuyến đi sau này đã thưa dần.\n\nPhần 2: Người ở lại\n\nCó những người đi xa để tìm đường sống, và có những người ở lại để giữ cho quê hương một ngọn đèn không tắt.",
     "#7f5539", 18, 2021, "truyện ngắn, quê hương, bến sông"),
    ("Khởi Nghiệp Từ Ký Túc Xá", "Võ Quang Phú", 4,
     "Hành trình biến ý tưởng của sinh viên thành sản phẩm đầu tiên với nguồn lực hạn chế.",
     "Chương 1: Ý tưởng và vấn đề\n\nMột ý tưởng tốt bắt đầu từ một vấn đề có thật. Hãy trò chuyện với ít nhất hai mươi người dùng tiềm năng trước khi viết dòng mã đầu tiên.\n\nChương 2: Sản phẩm khả thi tối thiểu\n\nMVP là phiên bản đơn giản nhất đủ để kiểm chứng giả thuyết, giúp tiết kiệm thời gian và chi phí.\n\nChương 3: Quản lý dòng tiền\n\nKhởi nghiệp nhỏ càng cần theo dõi thu chi hằng tuần để biết mình còn bao nhiêu thời gian để thử nghiệm.",
     "#2a6f97", 24, 2025, "khởi nghiệp, sinh viên, mvp"),
    ("Biển Nha Trang Và Sinh Vật Biển", "Nguyễn Thị Hải Yên", 5,
     "Giới thiệu hệ sinh thái san hô, thảm cỏ biển và các loài sinh vật đặc trưng vùng vịnh Nha Trang.",
     "Chương 1: Vịnh Nha Trang\n\nVịnh Nha Trang có nhiều đảo nhỏ che chắn, tạo nên vùng nước êm và trong, thuận lợi cho san hô phát triển.\n\nChương 2: Rạn san hô\n\nSan hô là nơi cư trú của hàng trăm loài cá và sinh vật không xương sống. Nhiệt độ nước tăng bất thường có thể gây hiện tượng san hô tẩy trắng.\n\nChương 3: Bảo vệ biển\n\nGiảm rác thải nhựa, không giẫm lên san hô và chọn tour du lịch có trách nhiệm là những việc mỗi người đều có thể làm.",
     "#0096c7", 40, 2023, "biển, san hô, sinh học, nha trang"),
    ("Dấu Chân Trên Đất Khánh Hòa", "Võ Quang Phú", 6,
     "Lược sử vùng đất Khánh Hòa qua các di tích Chăm Pa, thành cổ Diên Khánh và làng nghề truyền thống.",
     "Chương 1: Dấu tích Chăm Pa\n\nTháp Bà Ponagar là quần thể kiến trúc Chăm Pa nằm bên cửa sông Cái, vẫn còn là nơi cúng bái của nhiều thế hệ người dân.\n\nChương 2: Thành cổ Diên Khánh\n\nThành Diên Khánh được xây dựng theo kiểu Vauban, là một trong những công trình quân sự cổ còn khá nguyên vẹn ở miền Trung.\n\nChương 3: Làng nghề\n\nNghề làm nước mắm, đan lưới và chế biến yến sào gắn bó chặt chẽ với đời sống ven biển.",
     "#8d6a3f", 35, 2022, "khánh hòa, lịch sử, văn hóa, chăm pa"),
]


TABLE_DDLS = [
    """
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        full_name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'user',
        is_active INTEGER NOT NULL DEFAULT 1,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        description TEXT DEFAULT ''
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        author TEXT NOT NULL,
        category_id INTEGER,
        description TEXT DEFAULT '',
        content TEXT NOT NULL,
        cover_color TEXT DEFAULT '#2c3e50',
        views INTEGER NOT NULL DEFAULT 0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS favorites (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        book_id INTEGER NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(user_id, book_id),
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS reading_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        book_id INTEGER NOT NULL,
        read_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS activity_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        action TEXT NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
    )
    """,
]


def init_db():
    conn = get_db_connection()
    cur = conn.cursor()

    if isinstance(conn, TursoConnection):
        conn._execute_ddl_batch(TABLE_DDLS)
    else:
        for ddl in TABLE_DDLS:
            cur.execute(ddl)

    # Bổ sung cột mới cho cơ sở dữ liệu cũ (không mất dữ liệu)
    _add_column_if_missing(cur, "books", "publish_year", "INTEGER")
    _add_column_if_missing(cur, "books", "tags", "TEXT DEFAULT ''")

    cur.execute("SELECT COUNT(*) FROM users")
    if cur.fetchone()[0] == 0:
        cur.executemany(
            """INSERT INTO users (username, full_name, email, password_hash, role, is_active)
               VALUES (?, ?, ?, ?, ?, 1)""",
            [
                ("admin", "Quản Trị Viên", "admin@ebook.vn", generate_password_hash("admin123"), "admin"),
                ("user1", "Nguyễn Văn An", "user1@ebook.vn", generate_password_hash("user123"), "user"),
            ],
        )

    cur.execute("SELECT COUNT(*) FROM categories")
    if cur.fetchone()[0] == 0:
        cur.executemany("INSERT INTO categories (name, description) VALUES (?, ?)", SAMPLE_CATEGORIES)

    cur.execute("SELECT COUNT(*) FROM books")
    if cur.fetchone()[0] == 0:
        cur.executemany(
            """INSERT INTO books (title, author, category_id, description, content,
                                  cover_color, views, publish_year, tags)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            SAMPLE_BOOKS,
        )

    conn.commit()
    conn.close()