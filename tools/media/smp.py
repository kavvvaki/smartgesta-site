"""Samsung Mobile Press (samsungmobilepress.com, официальный пресс-центр Samsung): продуктовые фото каждой модели,
каждого цвета и с 9 сторон (front, front2, back, ±30°, торцы). Скачивание — штатной кнопкой сайта (POST /file-download/url).
python tools/media/smp.py MODELS.json OUTDIR   → OUTDIR/manifest.json (формат presskit) + OUTDIR/samsung/<id>/<цвет>-<угол>.jpg"""
import io, json, os, re, sys, time, urllib.request
from PIL import Image
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36"
SITE = "https://www.samsungmobilepress.com"
API = "https://api.samsungmobilepress.com/api/v1/file-download/url"
ANG = ["front", "front2", "front-l30", "front-r30", "l-side", "r-side", "back-l30", "back-r30", "back"]

def get(u, data=None, tries=3):
    for i in range(tries):
        try:
            h = {"User-Agent": UA}
            if data is not None: h.update({"Content-Type": "application/json", "Accept": "application/json"})
            r = urllib.request.urlopen(urllib.request.Request(u, data=data, headers=h), timeout=90)
            return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404, 410): return None
        except Exception:
            pass
        time.sleep(4 * (i + 1))
    return None

def norm(s): return re.sub(r"[^a-z0-9]", "", s.lower())

def key(name):
    """'Galaxy S24+' → 's24plus'; 'Galaxy Z Fold6' → 'zfold6'; 'Galaxy A55 5G' → 'a55'."""
    n = re.sub(r"\s+20\d\d$", "", name).replace("+", " plus")
    n = re.sub(r"^galaxy\s+", "", n.lower()); n = re.sub(r"\b5g\b|\b4g\b|\blte\b", "", n)
    return norm(n)

SL = set(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "smp_slugs.txt")).read().split())
def slugs(name):
    n = re.sub(r"\s+20\d\d$", "", name).replace("+", " plus").lower()
    b = re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", n)).strip("-")
    if not b.startswith("galaxy"): b = "galaxy-" + b
    v = [b, re.sub(r"-5g$|-4g$", "", b)]
    v += [re.sub(r"-(\d)", r"\1", x) for x in v]                    # z-fold-6 → z-fold6
    v += [x + "-5g" for x in v if not x.endswith("5g")]
    base = re.sub(r"-(plus|ultra|fe|edge)$", "", re.sub(r"-5g$", "", b))
    v += [base, base + "-series"]                                    # серия: galaxy-s24 содержит s24+, s24 ultra
    return [x for x in dict.fromkeys(v) if x in SL]

def items(slug):
    out, seen = [], set()
    for page in range(1, 15):
        h = get(f"{SITE}/media-assets/{slug}?category=Product&page={page}")
        if not h: break
        s = h.decode("utf8", "ignore").replace('\\"', '"')
        new = 0
        for m in re.finditer(r'\{"no":\d+,"item":\{[^{}]*?"downloadKey":"([0-9A-F]+)","filename":"([^"]+)"', s):
            k, fn = m.group(1), m.group(2)
            if fn in seen or not re.search(r"\.(jpe?g|png)$", fn, re.I): continue
            seen.add(fn); out.append((fn, k)); new += 1
        if not new: break
    return out

ANGW = {"front", "front2", "back", "l30", "r30", "l", "r", "side", "open", "openfront", "openback", "openfront115",
        "openback115", "frontl30", "frontr30", "backl30", "backr30", "folded", "fold", "flex", "cover", "unfolded", "half",
        "back115", "front115", "table", "top", "lside", "rside", "backfront", "frontback", "perspective"}
BAD = {"lifestyle", "combo", "dynamic", "kv", "group", "lineup", "family", "case", "hand", "box", "spen", "pen", "accessories",
       "accessory", "cover-screen", "ui", "screen", "hinge", "detail", "closeup", "camera", "logo", "keyvisual", "key", "visual", "colors", "colours", "all", "set", "with", "and"}
def parse(fn, k, g4=False):
    """'012-galaxy-s24-onyxblack-back.jpg' / '003_galaxy_s23_back_cream.jpg' → (цвет, ракурс) для модели с ключом k, иначе None."""
    p = re.sub(r"(\.(jpe?g|png))+$", "", fn.lower())
    t = [x for x in re.split(r"[-_. ]+", p) if x]
    if t and t[0].isdigit(): t = t[1:]
    t = [x for x in t if x not in ("product", "lte")]
    if t and t[0].startswith("galaxy") and len(t[0]) > 6: t = ["galaxy", t[0][6:]] + t[1:]
    if not t or t[0] != "galaxy": return None
    acc, i = "", 1
    while i < len(t) and len(acc) < len(k):
        acc += t[i]; i += 1
    if acc != k: return None
    if g4 and "5g" in t: return None                      # модель 4G не берёт снимки 5G-версии
    rest = [x for x in t[i:] if x not in ("5g", "4g", "device")]
    if not rest or any(x in BAD for x in rest): return None
    ang = [x for x in rest if x in ANGW]; col = [x for x in rest if x not in ANGW]
    if not col or len(col) > 3 or not all(c.isalpha() for c in col): return None
    return "".join(col), "-".join(ang) or "front"

def urls(keys):
    r = get(API, data=json.dumps({"keys": keys}).encode())
    return json.loads(r)["urls"] if r else []

def main():
    models, out = sys.argv[1:3]
    L = json.load(open(models)); only = set(os.environ.get("ONLY", "").split()) - {""}
    man = json.load(open(f"{out}/manifest.json")) if os.path.exists(f"{out}/manifest.json") else {}
    cache = {}
    for m in L:
        mid = str(m["id"])
        if only and mid not in only: continue
        if mid in man and man[mid].get("found"): continue
        k = key(m["name"]); got = {}
        page = None
        for sl in slugs(m["name"]):
            if sl not in cache: cache[sl] = items(sl)
            for fn, dk in cache[sl]:
                r = parse(fn, k, bool(re.search(r'\b4G\b|\bLTE\b', m['name'])))
                if r: got.setdefault(r[0], {})[r[1]] = (fn, dk)
            if got: page = f"{SITE}/media-assets/{sl}"; break
        if not got:
            man[mid] = {"name": m["name"], "found": False}; print(mid, m["name"], "—", flush=True); continue
        d = f"{out}/samsung/{mid}"; os.makedirs(d, exist_ok=True); cols = {}
        for col, angs in got.items():
            order = sorted(angs, key=lambda a: (ANG.index(a) if a in ANG else 50, a))
            us = urls([angs[a][1] for a in order])
            imgs = []
            for a, u in zip(order, us):
                b = get(u)
                if not b: continue
                try:
                    im = Image.open(io.BytesIO(b)).convert("RGB"); im.thumbnail((2400, 2400))
                except Exception: continue
                f = f"samsung/{mid}/{col}-{a}.jpg"; im.save(f"{out}/{f}", quality=92)
                imgs.append({"f": f, "src": page, "who": "Samsung Mobile Press", "angle": a, "file": angs[a][0]})
            if imgs: cols[col] = {"name": col, "imgs": imgs}
        man[mid] = {"name": m["name"], "brand": "Samsung", "found": bool(cols), "page": page, "colors": cols,
                    "rights": "Samsung Mobile Press — официальные пресс-материалы Samsung"}
        print(mid, m["name"], {c: len(v["imgs"]) for c, v in cols.items()}, flush=True)
        json.dump(man, open(f"{out}/manifest.json", "w"), ensure_ascii=False, indent=1)
    json.dump(man, open(f"{out}/manifest.json", "w"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
