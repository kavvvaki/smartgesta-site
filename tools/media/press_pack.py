"""presskit-ветка → data/press.txt + data/press/<id>.webp (лента кадров, кадр F×F, прозрачный фон).
Основной цвет — все ракурсы (до 8), остальные цвета — по 3 кадра. Цвет кружка = средний цвет самого изделия."""
import json, sys, os, gzip, base64
from PIL import Image
root, site = sys.argv[1], sys.argv[2]; F = int(os.environ.get("F", "720")); MAXF = 22
man = json.load(open(f"{root}/manifest.json")); out = {}
os.makedirs(f"{site}/data/press", exist_ok=True)
def px(im): return list(im.get_flattened_data()) if hasattr(im, "get_flattened_data") else list(im.getdata())
def hexof(im):
    t = im.copy(); t.thumbnail((160, 160))
    p = [q for q in px(t) if q[3] > 200 and not (q[0] > 238 and q[1] > 238 and q[2] > 238)]
    if not p: return "#888888"
    p.sort(key=lambda q: sum(q[:3])); mid = p[len(p)//4: len(p)*3//4] or p
    return "#%02x%02x%02x" % tuple(sum(q[i] for q in mid)//len(mid) for i in range(3))
def frame(f):
    im = Image.open(f"{root}/{f}").convert("RGBA"); bb = im.getchannel("A").getbbox() or (0, 0, *im.size)
    im = im.crop(bb); s = max(im.size); c = Image.new("RGBA", (s, s), (0, 0, 0, 0)); c.paste(im, ((s-im.size[0])//2, (s-im.size[1])//2))
    return c.resize((F, F), Image.LANCZOS)
for k, v in man.items():
    if not v.get("found") or not v.get("colors"): continue
    cols = sorted(v["colors"].items(), key=lambda kv: -len(kv[1]["imgs"]))
    frames, cs = [], {}
    for n, (c, x) in enumerate(cols):
        fs = [i["f"] for i in x["imgs"]][: (8 if n == 0 else 3)]
        idx = []
        for f in fs:
            if len(frames) >= MAXF: break
            try: frames.append(frame(f)); idx.append(len(frames) - 1)
            except Exception: pass
        if idx:
            back = Image.open(f"{root}/{fs[min(2, len(fs)-1)]}").convert("RGBA")
            cs[c] = {"i": idx, "h": hexof(back)}
    if not frames: continue
    strip = Image.new("RGBA", (F * len(frames), F), (0, 0, 0, 0))
    for i, fr in enumerate(frames): strip.paste(fr, (i * F, 0))
    strip.save(f"{site}/data/press/{k}.webp", "WEBP", quality=82, method=4)
    out[k] = {"b": "Samsung", "p": v["page"], "f": F, "c": cs}
raw = json.dumps(out, separators=(",", ":")).encode()
open(f"{site}/data/press.txt", "w").write(base64.b64encode(gzip.compress(raw, 9)).decode())
print(len(out), "models")
