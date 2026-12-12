"""Нормализация названий, слагов, дат и чисел."""
import re
import unicodedata

_TRANSLIT = str.maketrans({
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "zh", "з": "z", "и": "i",
    "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t",
    "у": "u", "ф": "f", "х": "h", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sch", "ъ": "", "ы": "y", "ь": "",
    "э": "e", "ю": "yu", "я": "ya",
})


def slugify(s: str) -> str:
    """'Mercedes-Benz GLE 450' -> 'mercedes-benz-gle-450'. Кириллица транслитерируется."""
    s = str(s).strip().lower().translate(_TRANSLIT)
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = s.replace("+", " plus ").replace("&", " and ")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "x"


def key(s: str) -> str:
    """Ключ сравнения для дедупликации: без регистра, пробелов и знаков."""
    s = unicodedata.normalize("NFKD", str(s).lower().translate(_TRANSLIT)).encode("ascii", "ignore").decode()
    return re.sub(r"[\W_]+", "", s)


def strip_brand(model: str, brand: str) -> str:
    """'Samsung Galaxy S24' + 'Samsung' -> 'Galaxy S24'."""
    m, b = model.strip(), brand.strip()
    if m.lower().startswith(b.lower() + " "):
        return m[len(b):].strip()
    return m


def clean_variant_suffix(name: str) -> str:
    """Убирает хвост в скобках: 'Galaxy S24 (SM-S921B)' -> 'Galaxy S24'."""
    return re.sub(r"\s*\([^)]*\)\s*$", "", name).strip() or name


def year_of(date_str) -> int | None:
    if not date_str:
        return None
    m = re.match(r"^(\d{4})", str(date_str))
    if not m:
        return None
    y = int(m.group(1))
    return y if 1800 <= y <= 2100 else None


def to_number(v):
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return v
    m = re.search(r"-?\d+(?:[.,]\d+)?", str(v))
    return float(m.group(0).replace(",", ".")) if m else None


_VARIANT_TAIL = re.compile(
    r"\s+(?:\d+\s?(?:GB|TB)(?:\s?RAM)?(?:\s*[+/]\s*\d+\s?(?:GB|TB))?|Global|Dual[ -]SIM|Single[ -]SIM|TD-LTE|LTE-A|UW|"
    r"Wi-?Fi(?:\s?\+\s?Cellular)?|Cellular|Premium Edition|Standard Edition|Top Edition|CDMA|GSM|NFC)\b.*$",
    re.I)


def family(name: str) -> str:
    """Семейство мобильного устройства без памяти, сети и региона:
    'Galaxy S24 8GB RAM 128GB' -> 'Galaxy S24', 'Galaxy A5 (2017)' -> 'Galaxy A5 (2017)', 'iPad Air Wi-Fi + Cellular' -> 'iPad Air'."""
    year = re.search(r"\((?:19|20)\d\d\)", name)   # 'Galaxy A5 (2017)' — год входит в название модели
    t = clean_variant_suffix(name)
    t = _VARIANT_TAIL.sub("", t).strip(" -/") or t
    if year and year.group(0) not in t:
        t = f"{t} {year.group(0)}"
    return t
