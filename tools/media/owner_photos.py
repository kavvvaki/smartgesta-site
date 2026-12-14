"""Фото владельца (фон уже убран им) → лента «Фото» модели.
Оставляет кадры сайта, которые владелец не удалил, добавляет его снимки, раскладывает по цветам,
убирает повторы, ставит лучший кадр первым. Снимки владельца не меняются: только обрезка пустого поля и размещение в кадре.

python tools/media/owner_photos.py SITE ID FOLDER [--hidden hidden.json] [--fix fix.json] [--sheet out.jpg] [--write]
fix.json: {"ID": {"drop": [имя..], "col": {"имя": "code"|"g"}, "main": имя}}  (имя файла владельца или «сайт:N»)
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


GLASS = set()
_gl = os.path.join(os.path.dirname(os.path.abspath(__file__)), "owner_photos_glass_iphone.txt")
if os.path.exists(_gl): GLASS = {l.strip() for l in open(_gl) if l.strip()}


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
        items.append(dict(fr=f, col=col_of[i], src=srcrow, name=f"сайт:{i}", kind="site"))
    # снимки владельца
    names = {norm(x.get("n") or c): c for c, x in cols.items()}
    names.update({norm(c): c for c in cols})
    files = sorted(f for f in glob.glob(folder + "/*") if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp")))
    refs = {}
    raw = []
    for fn in files:
        im = Image.open(fn)
        if im.mode not in ("RGBA", "LA", "P") or not has_alpha(im.convert("RGBA")):
            print("пропуск (есть фон, а фон не трогаем):", os.path.basename(fn)); continue
        im = im.convert("RGBA")
        if os.path.basename(fn) in GLASS:          # матовая спинка в файле полупрозрачная: делаем её непрозрачной только внутри силуэта
            from glass_fix import fix_glass
            im = Image.fromarray(fix_glass(np.array(im)))
        fr = to_frame(im)                          # снимок владельца: без удаления фона, без правки краёв
        base = norm(os.path.basename(fn)); c = None
        for nm, code in sorted(names.items(), key=lambda x: -len(x[0])):
            if nm and nm in base: c = code; break
        if c and "official" in base: refs[c] = hist(fr)
        raw.append(dict(fr=fr, col=c, src=SRC, name=os.path.basename(fn), kind="own", off="official" in base))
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
    byname = {it["name"]: it for it in keep}
    for nm in fx.get("drop", []):
        if nm in byname: byname[nm]["drop"] = True
    for nm, c in fx.get("col", {}).items():
        if nm in byname: byname[nm]["col"] = c
    keep = [it for it in keep if not it.get("drop")]
    if sheet: draw_sheet(keep, cols, sheet)
    return P, v, keep, fx


def vrank(it):
    from clipcheck import view_rank
    try: return view_rank(it["fr"])
    except Exception: return 5


def order(v, keep, fx):
    first = fx.get("first", []); main = fx.get("main")
    byn = {it["name"]: it for it in keep}
    def key(it):
        pri = first.index(it["name"]) if it["name"] in first else 99
        return (pri, 0 if it.get("off") else 1, vrank(it))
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
