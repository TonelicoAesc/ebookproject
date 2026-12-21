import re
import unicodedata
from markupsafe import Markup, escape


def _base_char(ch):
    """Bỏ dấu một ký tự tiếng Việt, luôn trả về đúng 1 ký tự (để giữ nguyên độ dài chuỗi)."""
    if ch in "đĐ":
        return "d"
    d = unicodedata.normalize("NFD", ch)
    d = "".join(c for c in d if not unicodedata.combining(c))
    return (d[:1] or ch).lower()


def unaccent(text):
    """'Nguyễn Minh Châu' -> 'nguyen minh chau' (dùng cho tìm kiếm không phân biệt dấu)."""
    if text is None:
        return ""
    return "".join(_base_char(c) for c in str(text))


def tokens(query):
    return [t for t in unaccent(query).split() if t]


def highlight(text, query):
    """Tô sáng từ khóa tìm kiếm, không phân biệt hoa/thường và dấu."""
    text = "" if text is None else str(text)
    toks = tokens(query)
    if not toks:
        return escape(text)
    norm = unaccent(text)
    mask = [False] * len(text)
    for t in toks:
        for m in re.finditer(re.escape(t), norm):
            for i in range(m.start(), m.end()):
                mask[i] = True
    out, i = [], 0
    while i < len(text):
        j = i
        while j < len(text) and mask[j] == mask[i]:
            j += 1
        chunk = escape(text[i:j])
        out.append(f"<mark>{chunk}</mark>" if mask[i] else str(chunk))
        i = j
    return Markup("".join(out))


CHAPTER_RE = re.compile(r"^(Chương|Phần|Chuong|Phan)\s+\S+", re.IGNORECASE)


def parse_content(content):
    """Tách nội dung sách thành các khối: tiêu đề chương (heading) và đoạn văn (p)."""
    blocks, n = [], 0
    for raw in re.split(r"\n\s*\n", content or ""):
        raw = raw.strip()
        if not raw:
            continue
        if CHAPTER_RE.match(raw) and len(raw) < 120:
            n += 1
            blocks.append({"type": "h", "text": raw, "id": f"chap-{n}"})
        else:
            blocks.append({"type": "p", "text": raw})
    return blocks


def reading_minutes(content):
    words = len((content or "").split())
    return max(1, round(words / 200))
