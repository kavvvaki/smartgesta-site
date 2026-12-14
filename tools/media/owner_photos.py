"""Фото владельца (фон уже убран им) → лента «Фото» модели.
Оставляет кадры сайта, которые владелец не удалил, добавляет его снимки, раскладывает по цветам,
убирает повторы, у обрезанных снимков делает плавно затухающие края, ставит лучший кадр первым.

python tools/media/owner_photos.py SITE ID FOLDER [--hidden hidden.json] [--fix fix.json] [--sheet out.jpg] [--write]
fix.json: {"ID": {"drop": [n..], "col": {"n": "code"|"g"}, "main": n, "first": [n..]}}  (n — номер на листе просмотра)
"""
import base64, glob, gzip, json, os, re, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
F = 1000          # размер кадра
PER = 16          # кадров в одной ленте
SRC = ["Apple — снимки, подобранные владельцем (фон убран)", "https://www.apple.com/iphone/", "", "© Apple, пресс-материалы"]


def L(p): return json.loads(gzip.decompress(base64.b64decode(open(p).read())))
def S(p, d): open(p, "w").write(base64.b64encode(gzip.compress(json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode(), 9)).decode())


def site_frames(site, k, v):
    f, fr = int(v["f"]), []
    for si in range(int(v["s"])):
        st = Image.open(f"{site}/data/press/{k}-{si}.webp").convert("RGBA")
        fr += [st.crop((j * f, 0, j * f + f, f)) for j in range(st.size[0] // f)]
    return fr


def has_alpha(im):
    if im.mode != "RGBA": return False
    a = np.array(im)[..., 3]
    return (a < 250).mean() > 0.02


def remove_bg(im):
    from rembg import remove, new_session
    global _SES
    try: _SES
    except NameError: _SES = new_session("isnet-general-use")
    return remove(im.convert("RGB"), session=_SES).convert("RGBA")


def border_cut(a):
    """Стороны, где снимок упирается в край исходной картинки (устройство обрезано кадром)."""
    al = a[..., 3]; h, w = al.shape; s = set()
    if (al[:, :2] > 200).sum() > 0.04 * h: s.add("l")
    if (al[:, -2:] > 200).sum() > 0.04 * h: s.add("r")
    if (al[:2, :] > 200).sum() > 0.04 * w: s.add("t")
    if (al[-2:, :] > 200).sum() > 0.04 * w: s.add("b")
    return s


def hard_sides(a, thr=0.35):
    al = a[..., 3]; ys, xs = np.where(al > 16)
    if not len(xs): return set()
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max(); s = set()
    for k, line, ext in (("l", al[y0:y1 + 1, x0], y1 - y0 + 1), ("r", al[y0:y1 + 1, x1], y1 - y0 + 1),
                         ("t", al[y0, x0:x1 + 1], x1 - x0 + 1), ("b", al[y1, x0:x1 + 1], x1 - x0 + 1)):
        if (line >= 245).sum() / ext > thr: s.add(k)
    return s


def feather(a, sides, frac=0.14):
    """Плавное затухание к обрезанным сторонам (по рамке содержимого)."""
    if not sides: return a
    al = a[..., 3].astype(np.float32); ys, xs = np.where(al > 16)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max(); W, H = x1 - x0 + 1, y1 - y0 + 1
    h, w = al.shape; X = np.arange(w, dtype=np.float32)[None, :]; Y = np.arange(h, dtype=np.float32)[:, None]
    m = np.ones((h, w), np.float32)
    def ramp(d, n): t = np.clip(d / max(n, 1), 0, 1); return t * t * (3 - 2 * t)
    if "l" in sides: m = m * ramp(X - x0, frac * W)
    if "r" in sides: m = m * ramp(x1 - X, frac * W)
    if "t" in sides: m = m * ramp(Y - y0, frac * H)
    if "b" in sides: m = m * ramp(y1 - Y, frac * H)
    a = a.copy(); a[..., 3] = np.clip(al * m, 0, 255).astype(np.uint8); return a


def solid(a):
    """Матовое стекло корпуса иногда выходит полупрозрачным после удаления фона: закрашиваем «дыры» внутри силуэта."""
    import cv2
    al = a[..., 3]; m = (al > 90).astype(np.uint8)
    h, w = m.shape; ff = np.pad(m, 1).copy(); mask = np.zeros((h + 4, w + 4), np.uint8)
    cv2.floodFill(ff, mask, (0, 0), 2)
    inside = (ff[1:-1, 1:-1] != 2).astype(np.uint8)
    inside = cv2.erode(inside, np.ones((5, 5), np.uint8))
    a = a.copy(); a[..., 3] = np.maximum(al, inside * 255); return a


def to_frame(im, pad=0.05):
    a = np.array(im.convert("RGBA")); al = a[..., 3]; ys, xs = np.where(al > 12)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    sub = Image.fromarray(a); w, h = sub.size; side = int(max(w, h) * (1 + 2 * pad))
    sc = F / side
    if sc < 1 or True: sub = sub.resize((max(1, round(w * sc)), max(1, round(h * sc))), Image.LANCZOS)
    fr = Image.new("RGBA", (F, F), (0, 0, 0, 0)); fr.alpha_composite(sub, ((F - sub.size[0]) // 2, (F - sub.size[1]) // 2))
    return fr


def sig(fr):
    a = np.array(fr); ys, xs = np.where(a[..., 3] > 40)
    c = fr.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    bg = Image.new("RGBA", c.size, (128, 128, 128, 255)); bg.alpha_composite(c)
    asp = c.size[0] / c.size[1]
    return np.array(bg.convert("RGB").resize((16, 32) if asp < 1 else (32, 16), Image.BILINEAR), np.int16), asp


def same(s, t):
    return abs(np.log(s[1] / t[1])) < 0.12 and s[0].shape == t[0].shape and np.abs(s[0] - t[0]).mean() < 7


def hist(fr):
    a = np.array(fr.convert("RGBA").resize((200, 200)))
    m = a[..., 3] > 200
    hsv = np.array(Image.fromarray(a[..., :3]).convert("HSV"))[m].astype(np.int32)
    if not len(hsv): return np.zeros(18 * 3 * 4)
    hb = hsv[:, 0] * 18 // 256; sb = np.minimum(hsv[:, 1] * 3 // 256, 2); vb = hsv[:, 2] * 4 // 256
    h = np.bincount(hb * 12 + sb * 4 + vb, minlength=216).astype(np.float64)
    return h / h.sum()


def bhat(p, q): return -np.log(np.sum(np.sqrt(p * q)) + 1e-9)


def norm(s): return re.sub(r"[^a-z]", "", s.lower())


def blobs(fr):
    import cv2
    al = (np.array(fr)[..., 3] > 128).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(al, 8)
    big = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 0.04 * al.sum()]
    return [(fr.crop((st[i, 0], st[i, 1], st[i, 0] + st[i, 2], st[i, 1] + st[i, 3]))) for i in big]


def build(site, k, folder, hidden, fix, sheet=None):
    P = L(f"{site}/data/press.txt"); v = P[k]; cols = v["c"]
    hid = set(hidden.get(k, [])); fx = fix.get(k, {})
    old = site_frames(site, k, v); col_of = {i: c for c, x in cols.items() for i in x["i"]}
    for i in v.get("g", []): col_of[i] = "g"
    items = []   # dict(fr, col, src(list), name, kind)
    for i, f in enumerate(old):
        if i in hid or i not in col_of: continue
        srcrow = v["src"][v["fs"][i]] if v.get("fs") and v.get("src") else SRC
        if f.size[0] != F: f = f.resize((F, F), Image.LANCZOS)
        a = np.array(f); hs = hard_sides(a)
        if hs: f = Image.fromarray(feather(a, hs))
        items.append(dict(fr=f, col=col_of[i], src=srcrow, name=f"сайт:{i}", kind="site"))
    # снимки владельца
    names = {norm(x.get("n") or c): c for c, x in cols.items()}
    names.update({norm(c): c for c in cols})
    files = sorted(f for f in glob.glob(folder + "/*") if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp")))
    refs = {}
    raw = []
    for fn in files:
        im = Image.open(fn)
        im = im.convert("RGBA") if im.mode in ("RGBA", "LA", "P") else im.convert("RGB")
        if not has_alpha(im): im = remove_bg(im)
        a = solid(np.array(im.convert("RGBA"))); sides = border_cut(a) | hard_sides(a)
        a = feather(a, sides)
        fr = to_frame(Image.fromarray(a))
        base = norm(os.path.basename(fn)); c = None
        for nm, code in sorted(names.items(), key=lambda x: -len(x[0])):
            if nm and nm in base: c = code; break
        if c and "official" in base: refs[c] = hist(fr)
        raw.append(dict(fr=fr, col=c, src=SRC, name=os.path.basename(fn), kind="own", off="official" in base, cut=bool(sides)))
    # эталоны цвета для остальных: официальные снимки владельца, иначе кадры сайта этого цвета
    for it in items:
        if it["col"] in cols and it["col"] not in refs: refs.setdefault(it["col"] + "#site", []).append(hist(it["fr"]))
    R = {c: h for c, h in refs.items() if not c.endswith("#site")}
    for c, hs in refs.items():
        if c.endswith("#site") and c[:-5] not in R: R[c[:-5]] = np.mean(hs, 0)
    for it in raw:
        if it["col"]: continue
        bl = blobs(it["fr"])
        if len(bl) >= 2 and R:
            cs = {min(R, key=lambda c: bhat(hist(b), R[c])) for b in bl}
            if len(cs) > 1: it["col"] = "g"; continue
        it["col"] = min(R, key=lambda c: bhat(hist(it["fr"]), R[c])) if R else "g"
    # повторы
    allit = items + raw; keep = []; sigs = []
    for it in allit:
        s = sig(it["fr"])
        if any(same(s, t) for t in sigs): it["dup"] = True; continue
        sigs.append(s); keep.append(it)
    for n, it in enumerate(keep): it["n"] = n
    # правки после просмотра
    for n in fx.get("drop", []): keep[n]["drop"] = True
    for n, c in fx.get("col", {}).items(): keep[int(n)]["col"] = c
    keep = [it for it in keep if not it.get("drop")]
    if sheet: draw_sheet(keep, cols, sheet)
    return P, v, keep, fx


def vrank(it):
    from clipcheck import view_rank
    try: return view_rank(it["fr"])
    except Exception: return 5


def order(v, keep, fx):
    first = fx.get("first", []); main = fx.get("main")
    byn = {it["n"]: it for it in keep}
    def key(it):
        pri = first.index(it["n"]) if it["n"] in first else 99
        return (pri, 0 if it.get("off") else 1, it.get("cut", False), vrank(it))
    groups = {}
    for it in keep: groups.setdefault(it["col"], []).append(it)
    for g in groups.values(): g.sort(key=key)
    cs = [c for c in v["c"] if c in groups]
    if main is not None and main in byn and byn[main]["col"] in groups and byn[main]["col"] != "g":
        mc = byn[main]["col"]; cs.remove(mc); cs.insert(0, mc)
        g = groups[mc]; g.remove(byn[main]); g.insert(0, byn[main])
    return cs, groups


def draw_sheet(keep, cols, out, T=170):
    n = len(keep); cn = 10; S_ = Image.new("RGB", (cn * T, ((n + cn - 1) // cn) * (T + 26)), (18, 22, 32)); d = ImageDraw.Draw(S_)
    for j, it in enumerate(keep):
        t = it["fr"].copy(); t.thumbnail((T, T)); bg = Image.new("RGBA", (T, T), (34, 40, 56, 255)); bg.alpha_composite(t)
        x, y = (j % cn) * T, (j // cn) * (T + 26); S_.paste(bg.convert("RGB"), (x, y))
        nm = (cols.get(it["col"], {}).get("n") or it["col"])[:14]
        d.text((x + 2, y + T), f"{it['n']} {nm}", fill=(255, 230, 0)); d.text((x + 2, y + T + 12), it["name"][:30], fill=(170, 170, 170))
    S_.save(out, quality=78)


def write(site, k, P, v, keep, fx):
    cs, groups = order(v, keep, fx)
    seq = [it for c in cs for it in groups[c]] + groups.get("g", [])
    srcs = []
    def sidx(r):
        r = list(r)
        if r not in srcs: srcs.append(r)
        return srcs.index(r)
    for si in range(int(v["s"])):
        try: os.remove(f"{site}/data/press/{k}-{si}.webp")
        except OSError: pass
    nc = {}; pos = 0
    for c in cs:
        x = dict(v["c"][c]); x["i"] = list(range(pos, pos + len(groups[c]))); pos += len(groups[c]); nc[c] = x
    v["c"] = nc; v["g"] = list(range(pos, pos + len(groups.get("g", []))))
    v["fs"] = [sidx(it["src"]) for it in seq]; v["src"] = srcs
    v["f"] = F; v["per"] = PER; v["s"] = (len(seq) + PER - 1) // PER
    for si in range(v["s"]):
        part = seq[si * PER:(si + 1) * PER]; st = Image.new("RGBA", (F * len(part), F), (0, 0, 0, 0))
        for j, it in enumerate(part): st.paste(it["fr"], (j * F, 0))
        st.save(f"{site}/data/press/{k}-{si}.webp", "WEBP", quality=84, method=4)
    P[k] = v; S(f"{site}/data/press.txt", P)
    return len(seq)


if __name__ == "__main__":
    a = sys.argv; site, k, folder = a[1], a[2], a[3]
    opt = lambda n, d=None: a[a.index(n) + 1] if n in a else d
    hidden = json.load(open(opt("--hidden"))) if opt("--hidden") else {}
    fix = json.load(open(opt("--fix"))) if opt("--fix") and os.path.exists(opt("--fix")) else {}
    P, v, keep, fx = build(site, k, folder, hidden, fix, opt("--sheet"))
    print(k, "кадров:", len(keep), {c: sum(1 for it in keep if it["col"] == c) for c in set(it["col"] for it in keep)})
    if "--write" in a: print("записано", write(site, k, P, v, keep, fx))
