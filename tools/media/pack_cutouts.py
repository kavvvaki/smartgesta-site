"""Готовые вырезанные снимки (PNG с прозрачным фоном: BiRefNet или прозрачные рендеры магазинов) → лента «Фото» модели на сайте.
Никакой «доработки» телефона: только обрезка пустого поля, размещение по центру, порядок кадров, повторы убираются.
Порядок: пара «экран+спинка» → спинка 3/4 → спинка → экран → экран 3/4 → торцы (по самому изображению, не по имени файла).
python tools/media/pack_cutouts.py SITE ITEMS.json [--sheet DIR] [--write] [--keep id,id]
ITEMS.json: {id: {"name":..., "colors": {code: {"name":..., "imgs": [{"f": path.png, "who":..., "src":..., "lic":...}]}}}}"""
import base64, gzip, json, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
F, PER = 1000, 16
GC, GPER = 8, 64
def L(p): return json.loads(gzip.decompress(base64.b64decode(open(p).read())))
def S(p, d): open(p, "w").write(base64.b64encode(gzip.compress(json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode(), 9)).decode())

def frame(im, pad=0.05):
    a = np.array(im.convert("RGBA")); ys, xs = np.where(a[..., 3] > 12)
    if not len(xs): return None
    sub = Image.fromarray(a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]); w, h = sub.size
    sc = F / (max(w, h) * (1 + 2 * pad)); sub = sub.resize((max(1, round(w * sc)), max(1, round(h * sc))), Image.LANCZOS)
    fr = Image.new("RGBA", (F, F), (0, 0, 0, 0)); fr.alpha_composite(sub, ((F - sub.size[0]) // 2, (F - sub.size[1]) // 2)); return fr

def blobs(fr):
    al = (np.array(fr)[..., 3] > 128).astype(np.uint8)
    n, _, st, _ = cv2.connectedComponentsWithStats(al, 8)
    tot = al.sum() or 1
    return sorted([st[i] for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 0.08 * tot], key=lambda s: s[0])

def screen_frac(fr):
    """Доля «экрана» — насыщенной/яркой картинки внутри силуэта (у экрана обои, у спинки ровный цвет)."""
    a = np.array(fr.resize((200, 200))); m = a[..., 3] > 200
    if m.sum() < 50: return 0
    hsv = cv2.cvtColor(np.ascontiguousarray(a[..., :3]), cv2.COLOR_RGB2HSV)[m]
    return float(np.std(hsv[:, 0].astype(float)) / 60 + np.std(hsv[:, 2].astype(float)) / 80)

def view(fr):
    """0 пара, 1 спинка 3/4, 2 спинка, 3 экран, 4 экран 3/4, 5 торец."""
    bl = blobs(fr); a = np.array(fr)[..., 3] > 128; ys, xs = np.where(a)
    w, h = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
    if len(bl) >= 2 or 0.68 < w / h < 1.3: return 0       # пара «экран+спинка» (часто касаются — одно пятно)
    if w / h >= 1.3: return 4
    if w < 0.16 * h: return 5
    rows = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    tilt = abs(rows[: h // 4].sum(1).mean() - rows[-h // 4:].sum(1).mean()) / max(1, w)   # 3/4 вид: сужение к одному краю
    scr = screen_frac(fr) > 0.9
    if scr: return 4 if tilt > 0.04 else 3
    return 1 if tilt > 0.04 else 2

def sig(fr):
    a = np.array(fr); ys, xs = np.where(a[..., 3] > 40)
    c = fr.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)); bg = Image.new("RGBA", c.size, (128, 128, 128, 255)); bg.alpha_composite(c)
    asp = c.size[0] / c.size[1]
    return np.array(bg.convert("RGB").resize((16, 32) if asp < 1 else (32, 16), Image.BILINEAR), np.int16), asp
def same(s, t): return abs(np.log(s[1] / t[1])) < 0.08 and s[0].shape == t[0].shape and np.abs(s[0] - t[0]).mean() < 6

def hexof(frs):
    px = []
    for fr in frs:
        a = np.array(fr.resize((160, 160))); m = a[..., 3] > 220
        if m.sum(): px.append(np.median(a[..., :3][m], 0))
    if not px: return "#888888"
    c = np.median(px, 0).astype(int); return "#%02x%02x%02x" % tuple(c)

def card(fr):
    """Карточка-табличка (например «эко-упаковка»): светлый прямоугольник без скруглений, шире, чем выше. Это не телефон."""
    a = np.array(fr); al = a[..., 3] > 128; ys, xs = np.where(al)
    if not len(xs): return True
    w, h = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
    fill = al.sum() / (w * h); lum = a[..., :3][al].mean()
    return w > 1.2 * h and fill > 0.93 and lum > 200

def build(items, mid):
    it = items[mid]; cols = {}
    for code, c in it["colors"].items():
        frs = []; sigs = []
        for x in c["imgs"]:
            try: fr = frame(Image.open(x["f"]))
            except Exception as e: print("  ошибка", x["f"], e); continue
            if fr is None or card(fr): continue
            s = sig(fr)
            if any(same(s, t) for t in sigs): continue
            sigs.append(s); frs.append(dict(fr=fr, v=view(fr), src=[x.get("who", ""), x.get("src", ""), "", x.get("lic", "© производитель, пресс-материалы")]))
        frs.sort(key=lambda r: r["v"])
        if frs: cols[code] = dict(name=c.get("name") or code, frs=frs, h=hexof([r["fr"] for r in frs if r["v"] in (1, 2)] or [frs[0]["fr"]]))
    return cols

def sheet(name, cols, out, T=150):
    allf = [(code, r) for code, c in cols.items() for r in c["frs"]]
    cn = 12; S_ = Image.new("RGB", (cn * T, ((len(allf) + cn - 1) // cn) * (T + 12) + 16), (18, 22, 32)); d = ImageDraw.Draw(S_); d.text((3, 2), name, fill=(255, 255, 255))
    for j, (code, r) in enumerate(allf):
        t = r["fr"].copy(); t.thumbnail((T - 4, T - 4)); bg = Image.new("RGBA", (T, T), (30, 38, 56, 255)); bg.alpha_composite(t, ((T - t.size[0]) // 2, (T - t.size[1]) // 2))
        x, y = (j % cn) * T, (j // cn) * (T + 12) + 16; S_.paste(bg.convert("RGB"), (x, y)); d.text((x + 2, y + T), f"{code[:10]} v{r['v']}", fill=(255, 230, 0))
    S_.save(out, quality=78)

def write(site, P, mid, name, cols, brand, page):
    seq, srcs, cmap = [], [], {}
    for code, c in cols.items():
        cmap[code] = dict(i=list(range(len(seq), len(seq) + len(c["frs"]))), n=c["name"], h=c["h"]); seq += c["frs"]
    for f in os.listdir(f"{site}/data/press"):
        if f.split("-")[0] == mid: os.remove(f"{site}/data/press/{f}")
    def si(r):
        if r not in srcs: srcs.append(r)
        return srcs.index(r)
    fs = [si(r["src"]) for r in seq]
    # одна картинка-сетка на модель (GC кадров в ряд, до GPER кадров): меньше файлов на сайте
    ns = (len(seq) + GPER - 1) // GPER
    for k in range(ns):
        part = seq[k * GPER:(k + 1) * GPER]; cw = min(GC, len(part)); rows = (len(part) + GC - 1) // GC
        st = Image.new("RGBA", (F * cw, F * rows), (0, 0, 0, 0))
        for j, r in enumerate(part): st.paste(r["fr"], ((j % GC) * F, (j // GC) * F))
        st.save(f"{site}/data/press/{mid}-{k}.webp", "WEBP", quality=84, method=4)
    P[mid] = dict(b=brand, p=page, f=F, per=GPER, gc=GC, n=len(seq), s=ns, c=cmap, g=[], src=srcs, fs=fs)

if __name__ == "__main__":
    a = sys.argv; site, items = a[1], json.load(open(a[2]))
    shd = a[a.index("--sheet") + 1] if "--sheet" in a else None
    keep = set(a[a.index("--keep") + 1].split(",")) if "--keep" in a else set()
    P = L(f"{site}/data/press.txt"); n = 0
    for mid in items:
        if mid in keep: print(mid, "оставлено как есть"); continue
        cols = build(items, mid)
        cnt = sum(len(c["frs"]) for c in cols.values())
        print(mid, items[mid]["name"], {c: len(v["frs"]) for c, v in cols.items()}, "кадров", cnt, flush=True)
        if shd and cols: os.makedirs(shd, exist_ok=True); sheet(items[mid]["name"], cols, f"{shd}/{mid}.jpg")
        if "--write" in a and cnt: write(site, P, mid, items[mid]["name"], cols, items[mid].get("brand", "Samsung"), items[mid].get("page", "")); n += 1
    if "--write" in a: S(f"{site}/data/press.txt", P); print("записано моделей", n)
