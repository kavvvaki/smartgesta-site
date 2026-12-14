"""Samsung India: у A/M/F/S/Z страницы по каждому цвету (URL содержит цвет и SKU). Собираем галерею каждого цвета.
Вход: media/presskit_wanted.json. Выход: out/samsung/<id>/<цвет>-<n>.webp + out/manifest.json (формат presskit)."""
import json, re, sys, os, io, time, urllib.request
from PIL import Image
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36 SmartgestaPressBot"
want, out = json.load(open(sys.argv[1])), sys.argv[2]; os.makedirs(out, exist_ok=True)
man = json.load(open(f"{out}/manifest.json")) if os.path.exists(f"{out}/manifest.json") else {}
def get(u, t=40):
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=t) as f: return f.read().decode("utf-8", "replace")
def getb(u, t=60):
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=t) as f: return f.read()
pd = set()
for s in "asmfz":
    try: h = get(f"https://www.samsung.com/in/smartphones/galaxy-{s}/")
    except Exception as e: print("list fail", s, e); continue
    pd |= set(re.findall(r"/in/smartphones/galaxy-[a-z]/(galaxy-[a-z0-9-]+?-(?:\d+gb)[a-z0-9-]*-sm-?[a-z0-9]+)/", h))
pd = sorted(x for x in pd if "certified" not in x and "re-newed" not in x)
print("pd pages", len(pd), flush=True)
def variants(w):
    b = re.sub(r"\b(20\d\d)\b", "", w["name"]); b = re.sub(r"[^a-z0-9+]+", "-", b.lower().replace("+", " plus ")).strip("-")
    v = {b, re.sub(r"-(\d)", r"\1", b), re.sub(r"-(5g|4g)$", "", b)}
    if not b.endswith("5g"): v.add(b + "-5g")
    return sorted(v, key=len, reverse=True)
owner = {}
for w in want:
    for v in variants(w):
        for p in pd:
            if p.startswith(v + "-") and not re.match(r"(\d|plus|ultra|pro|fe|edge|lite|5g-?$)", p[len(v)+1:]) :
                cand = owner.get(p)
                if not cand or len(v) > cand[1]: owner[p] = (w, len(v), v)
by = {}
for p, (w, _, v) in owner.items(): by.setdefault(w["id"], (w, []))[1].append((p, v))
def save(url, path):
    for q in ("?$1300_1038_PNG$", "?wid=1400&hei=1400&fmt=png-alpha", ""):
        try:
            im = Image.open(io.BytesIO(getb(url + q))); im.load()
            if min(im.size) < 400: continue
            im = im.convert("RGBA") if im.mode in ("RGBA", "LA", "P") else im.convert("RGB"); im.thumbnail((1400, 1400)); im.save(path, "WEBP", quality=88); return im.size
        except Exception: continue
for mid, (w, pages) in by.items():
    if man.get(str(mid), {}).get("found"): continue
    cols = {}; d = f"{out}/samsung/{mid}"; os.makedirs(d, exist_ok=True); page0 = None
    for p, v in pages:
        col = re.sub(r"-\d+gb.*$", "", p[len(v)+1:]).replace("awesome-", "")[:24]
        if col in cols: continue
        u = f"https://www.samsung.com/in/smartphones/galaxy-{p.split('-')[1][0]}/{p}/buy/"
        try: h = get(u)
        except Exception:
            try: u = u[:-4]; h = get(u)
            except Exception: continue
        sku = p.split("-sm-")[-1] if "-sm-" in p else p[-12:]
        imgs = list(dict.fromkeys(re.findall(r"https://images\.samsung\.com/is/image/samsung/p6pim/in/[a-z0-9_/-]*%s[a-z0-9_/-]*" % re.escape(sku[:8]), h)))
        imgs = [x for x in imgs if "gallery" in x or re.search(r"-\d{6,}$", x)][:8]
        got = []
        for n, x in enumerate(imgs):
            sz = save(x, f"{d}/{col}-{n}.webp")
            if sz: got.append({"f": f"samsung/{mid}/{col}-{n}.webp", "src": x})
        if got: cols[col] = {"name": col.replace("-", " "), "imgs": got}; page0 = page0 or u
        time.sleep(0.5)
    man[str(mid)] = {"name": w["name"], "brand": "Samsung", "found": bool(cols), "page": page0, "colors": cols, "rights": "Official Samsung product image, samsung.com/in"}
    print("ok" if cols else "miss", w["name"], {c: len(x["imgs"]) for c, x in cols.items()}, flush=True)
    json.dump(man, open(f"{out}/manifest.json", "w"), ensure_ascii=False, indent=1)
