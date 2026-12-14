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
def frame(path):
    im = Image.open(path).convert("RGBA")
    if im.getchannel("A").getextrema()[0] == 255:   # без прозрачности: убираем белый фон
        g = im.convert("L").point(lambda v: 0 if v > 246 else 255); im.putalpha(g)
    bb = im.getchannel("A").getbbox() or (0, 0, *im.size); im = im.crop(bb)
    s = int(max(im.size) * 1.04); c = Image.new("RGBA", (s, s), (0, 0, 0, 0)); c.paste(im, ((s-im.size[0])//2, (s-im.size[1])//2))
    return c.resize((F, F), Image.LANCZOS)
out = {}
for root in roots:
    man = json.load(open(f"{root}/manifest.json"))
    for k, v in man.items():
        if not v.get("found") or not v.get("colors"): continue
        cols = sorted(v["colors"].items(), key=lambda kv: -len(kv[1]["imgs"]))
        frames, cs = [], {}
        for c, x in cols:
            idx = []
            for i in x["imgs"]:
                try: frames.append(frame(f"{root}/{i['f']}")); idx.append(len(frames) - 1)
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
