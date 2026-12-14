"""Ветки presskit(-apple) → data/press.txt + data/press/<id>-<k>.webp (ленты по 12 кадров F×F, прозрачный фон).
ВСЕ цвета и ВСЕ ракурсы. Цвет кружка = средний цвет корпуса со снимка. Запуск: press_pack.py <site> <root1> [root2 ...]"""
import json, sys, os, gzip, base64, glob
from PIL import Image
site, roots = sys.argv[1], sys.argv[2:]; F = int(os.environ.get("F", "640")); PER = 12
os.makedirs(f"{site}/data/press", exist_ok=True)
for f in glob.glob(f"{site}/data/press/*.webp"): os.remove(f)
def px(im): return list(im.get_flattened_data()) if hasattr(im, "get_flattened_data") else list(im.getdata())
def hexof(im):
    t = im.copy(); t.thumbnail((160, 160))
    p = [q for q in px(t) if q[3] > 200 and not (q[0] > 238 and q[1] > 238 and q[2] > 238)]
    if not p: return "#888888"
    p.sort(key=lambda q: sum(q[:3])); mid = p[len(p)//4: len(p)*3//4] or p
    return "#%02x%02x%02x" % tuple(sum(q[i] for q in mid)//len(mid) for i in range(3))
from PIL import ImageDraw
def frame(path):
    """Только «в полный рост»: товар целиком, не обрезан краями кадра; фон прозрачный.
    Белый/светлый фон убирается заливкой от краёв (белый корпус не страдает). Иначе — None (кадр отбрасывается)."""
    im = Image.open(path).convert("RGBA"); W0, H0 = im.size
    bb0 = im.getchannel("A").getbbox()
    if not bb0: return None
    if sum([bb0[0] <= 2, bb0[1] <= 2, bb0[2] >= W0 - 2, bb0[3] >= H0 - 2]) >= 2 and im.getchannel("A").crop(bb0).getextrema()[0] < 250: return None
    im = im.crop(bb0); W, H = im.size
    A0 = im.getchannel("A")
    def full(box):
        r = A0.crop(box); d = list(r.get_flattened_data()) if hasattr(r, "get_flattened_data") else list(r.getdata()); return sum(v > 200 for v in d) / max(1, len(d))
    if A0.getextrema()[0] < 250 and max(full((0, H-2, W, H)), full((0, 0, W, 2)), full((0, 0, 2, H)), full((W-2, 0, W, H))) > 0.93: return None   # срез ровной линией
    solid = im.getchannel("A").getextrema()[0] >= 250
    if solid:   # сплошной прямоугольник: фото с фоном
        rgb = im.convert("RGB"); m = Image.new("L", (W + 2, H + 2), 0)
        big = Image.new("RGB", (W + 2, H + 2), rgb.getpixel((0, 0))); big.paste(rgb, (1, 1))
        ImageDraw.floodfill(big, (0, 0), (255, 0, 255), thresh=18)
        bg = [1 if p == (255, 0, 255) else 0 for p in (big.get_flattened_data() if hasattr(big, "get_flattened_data") else big.getdata())]
        a = Image.new("L", (W + 2, H + 2)); a.putdata([0 if v else 255 for v in bg]); im.putalpha(a.crop((1, 1, W + 1, H + 1)))
        if sum(bg) < (W + 2) * (H + 2) * 0.12: return None          # фона почти нет — это крупный план/фото в интерьере
    A = im.getchannel("A"); bb = A.getbbox()
    if not bb: return None
    if solid and sum([bb[0] <= 2, bb[1] <= 2, bb[2] >= W - 2, bb[3] >= H - 2]) >= 1: return None   # товар упирается в край фото                                          # обрезан краями кадра — «кусочек», не берём
    im = im.crop(bb); s = int(max(im.size) * 1.04); c = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    c.paste(im, ((s - im.size[0]) // 2, (s - im.size[1]) // 2)); return c.resize((F, F), Image.LANCZOS)
MERGED = json.load(open(os.environ["MERGED"])) if os.environ.get("MERGED") else {}
out = {}
for root in roots:
    man = json.load(open(f"{root}/manifest.json"))
    for k0, v in man.items():
        k = MERGED.get(k0, k0)
        if k in out: continue
        if not v.get("found") or not v.get("colors"): continue
        cols = sorted(v["colors"].items(), key=lambda kv: -len(kv[1]["imgs"]))
        frames, cs, sigs = [], {}, []
        for c, x in cols:
            idx = []
            for i in x["imgs"]:
                try:
                    fr = frame(f"{root}/{i['f']}")
                    if fr is not None:
                        sig = list(fr.convert("RGB").resize((16, 16)).getdata()) if not hasattr(fr, "get_flattened_data") else list(fr.convert("RGB").resize((16, 16)).get_flattened_data())
                        if any(sum(abs(x - y) for a, b in zip(sig, o) for x, y in zip(a, b)) / 768 < 5 for o in sigs): continue   # тот же кадр в другом размере
                        sigs.append(sig); frames.append(fr); idx.append(len(frames) - 1)
                except Exception: pass
            if idx:
                fs = x["imgs"]; back = Image.open(f"{root}/{fs[min(2, len(fs)-1)]['f']}").convert("RGBA")
                cs[c] = {"i": idx, "h": hexof(back), "n": x.get("name", "")}
        if not frames: continue
        ns = (len(frames) + PER - 1) // PER
        for s in range(ns):
            part = frames[s*PER:(s+1)*PER]; st = Image.new("RGBA", (F * len(part), F), (0, 0, 0, 0))
            for i, fr in enumerate(part): st.paste(fr, (i * F, 0))
            st.save(f"{site}/data/press/{k}-{s}.webp", "WEBP", quality=80, method=4)
        out[k] = {"b": v.get("brand", "Samsung"), "p": v["page"], "f": F, "per": PER, "s": ns, "c": cs}
raw = json.dumps(out, separators=(",", ":")).encode()
open(f"{site}/data/press.txt", "w").write(base64.b64encode(gzip.compress(raw, 9)).decode())
print(len(out), "models", sum(len(c["i"]) for v in out.values() for c in v["c"].values()), "frames")
