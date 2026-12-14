"""Официальные фото производителей (галерея магазина/пресс-кита) → out/<brand>/<model_id>/<color>-<n>.webp + manifest.json.
Каждое фото хранит источник (страница производителя). Только официальные сайты брендов.
Запуск в GitHub Actions: python tools/media/presskit.py media/presskit_wanted.json out"""
import json, re, sys, os, io, time, urllib.request
from PIL import Image
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36 SmartgestaPressBot"
want, out = json.load(open(sys.argv[1])), sys.argv[2]
LIM = int(os.environ.get("LIMIT", "400")); ANG = int(os.environ.get("ANGLES", "8"))
os.makedirs(out, exist_ok=True)
def get(u, t=40):
    r = urllib.request.Request(u, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
    with urllib.request.urlopen(r, timeout=t) as f: return f.status, f.read()
def save(url, path):
    for q in ("?wid=1400&hei=1400&fmt=png-alpha", "?$1300_1038_PNG$", ""):
        try:
            st, b = get(url + q, 60)
            im = Image.open(io.BytesIO(b)); im.load()
            if min(im.size) < 400: continue
            im = im.convert("RGBA") if im.mode in ("RGBA", "LA", "P") else im.convert("RGB")
            im.thumbnail((1400, 1400)); im.save(path, "WEBP", quality=88)
            return im.size
        except Exception: continue
    return None
def slugs(s):
    b = re.sub(r"-(20\d\d)$", "", s)
    v = [b, re.sub(r"-(\d)", r"\1", b), re.sub(r"(fold|flip|watch)-(\d)", r"\1\2", b), b + "-5g", re.sub(r"-(\d+)mm$", "", b),
         b.replace("-plus", "-plus-5g"), re.sub(r"-4g$", "", b)]
    return list(dict.fromkeys(v))
man = json.load(open(f"{out}/manifest.json")) if os.path.exists(f"{out}/manifest.json") else {}
done = 0
for w in want:
    if done >= LIM: break
    if man.get(str(w["id"]), {}).get("found"): continue
    page = None
    for s in slugs(w["slug"]):
        for reg in ("us", "uk", "in", "ae", "de"):
            u = f"https://www.samsung.com/{reg}/{w['cat']}/{s}/buy/"
            try:
                st, b = get(u)
                h = b.decode("utf-8", "replace")
                if st == 200 and "/gallery/" in h: page = (u, h, reg); break
            except Exception: pass
            time.sleep(0.5)
        if page: break
    done += 1
    if not page:
        man[str(w["id"])] = {"name": w["name"], "found": False}; print("miss", w["name"], flush=True); continue
    u, h, reg = page
    urls = re.findall(r"https://images\.samsung\.com/is/image/samsung/p6pim/[a-z]{2}/[a-z0-9]+/gallery/[a-z0-9-]+", h)
    by = {}
    for x in dict.fromkeys(urls):
        m = re.search(r"-(sm-[a-z0-9]+)-(\d+)$", x)
        if not m: continue
        sku = m.group(1); col = sku[-6:-4] if len(sku) > 10 else sku[-2:]
        by.setdefault(col, {}).setdefault(sku, []).append(x)
    cols = {}
    for col, skus in by.items():
        sku, lst = max(skus.items(), key=lambda kv: len(kv[1]))
        d = f"{out}/samsung/{w['id']}"; os.makedirs(d, exist_ok=True); got = []
        for n, x in enumerate(lst[:ANG]):
            sz = save(x, f"{d}/{col}-{n}.webp")
            if sz: got.append({"f": f"samsung/{w['id']}/{col}-{n}.webp", "src": x, "w": sz[0], "h": sz[1]})
        if got: cols[col] = {"sku": sku, "imgs": got}
    man[str(w["id"])] = {"name": w["name"], "found": True, "page": u, "colors": cols, "rights": "Official Samsung product image, samsung.com"}
    print("ok", w["name"], u, {c: len(v["imgs"]) for c, v in cols.items()}, flush=True)
    json.dump(man, open(f"{out}/manifest.json", "w"), ensure_ascii=False, indent=1)
json.dump(man, open(f"{out}/manifest.json", "w"), ensure_ascii=False, indent=1)
