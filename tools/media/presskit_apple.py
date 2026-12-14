"""Официальные фото Apple со страниц покупки apple.com/shop: все цвета (finish-select-<цвет>) и ракурсы (_AV1.._AV3).
Выход: out/apple/<model_id>/<цвет>-<n>.webp + out/manifest.json (тот же формат, что у Samsung)."""
import json, re, sys, os, io, time, urllib.request
from PIL import Image
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36 SmartgestaPressBot"
want, out = json.load(open(sys.argv[1])), sys.argv[2]; os.makedirs(out, exist_ok=True)
PAGES = ["buy-iphone/iphone-18-pro", "buy-iphone/iphone-duo", "buy-iphone/iphone-air", "buy-iphone/iphone-17", "buy-iphone/iphone-17e",
         "buy-iphone/iphone-17-pro", "buy-iphone/iphone-16", "buy-iphone/iphone-16e", "buy-ipad/ipad-pro", "buy-ipad/ipad-air", "buy-ipad/ipad",
         "buy-ipad/ipad-mini", "buy-watch/apple-watch", "buy-watch/apple-watch-ultra", "buy-watch/apple-watch-se"]
VAR_OK = {"max", "plus"}
def get(u, t=40):
    r = urllib.request.Request(u, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
    with urllib.request.urlopen(r, timeout=t) as f: return f.read()
norm = lambda s: re.sub(r"[^a-z0-9]+", " ", s.lower()).split()
man = json.load(open(f"{out}/manifest.json")) if os.path.exists(f"{out}/manifest.json") else {}
groups = {}   # prefix -> {color: [names]}, page
for p in PAGES:
    u = f"https://www.apple.com/shop/{p}"
    try: h = get(u).decode("utf-8", "replace")
    except Exception as e: print("miss page", u, e); continue
    for pre, col, ym, av in re.findall(r"as-images\.apple\.com/is/([a-z0-9-]+?)-finish-select-([a-z]+)-(\d{6})(_AV\d)?", h):
        g = groups.setdefault(pre, {"page": u, "c": {}})
        nm = f"{pre}-finish-select-{col}-{ym}" + (av or "")
        lst = g["c"].setdefault(col, [])
        if nm not in lst: lst.append(nm)
    time.sleep(1)
print("prefixes:", {k: list(v["c"]) for k, v in groups.items()}, flush=True)
def save(name, path):
    for q in ("?wid=1400&hei=1400&fmt=png-alpha", "?wid=1400&hei=1400&fmt=jpeg&qlt=92"):
        try:
            im = Image.open(io.BytesIO(get("https://store.storeimages.cdn-apple.com/1/as-images.apple.com/is/" + name + q, 60))); im.load()
            if min(im.size) < 300: continue
            im = im.convert("RGBA") if im.mode in ("RGBA", "LA", "P") else im.convert("RGB")
            im.save(path, "WEBP", quality=88); return im.size
        except Exception: continue
for w in want:
    mt = norm(w["name"]); best = None
    for pre in groups:
        pt = norm(pre)
        if mt[:len(pt)] == pt and set(mt[len(pt):]) <= VAR_OK and (not best or len(pt) > len(norm(best))): best = pre
    if not best: continue
    g = groups[best]; cols = {}; d = f"{out}/apple/{w['id']}"; os.makedirs(d, exist_ok=True)
    for col, names in g["c"].items():
        names = sorted(names, key=lambda n: (("_AV" in n), n)); got = []
        for n, nm in enumerate(names[:5]):
            sz = save(nm, f"{d}/{col}-{n}.webp")
            if sz: got.append({"f": f"apple/{w['id']}/{col}-{n}.webp", "src": nm, "w": sz[0], "h": sz[1]})
        if got: cols[col] = {"name": col, "imgs": got}
    if cols:
        man[str(w["id"])] = {"name": w["name"], "found": True, "brand": "Apple", "page": g["page"], "colors": cols, "rights": "Official Apple product image, apple.com"}
        print("ok", w["name"], best, {c: len(v["imgs"]) for c, v in cols.items()}, flush=True)
json.dump(man, open(f"{out}/manifest.json", "w"), ensure_ascii=False, indent=1)
