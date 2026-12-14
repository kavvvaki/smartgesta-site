"""Склеивает ленты фото модели (id-0.webp, id-1.webp, …) в одну картинку-сетку, кадры не меняются.
Меньше файлов на сайте. python tools/media/press_regrid.py SITE"""
import base64, gzip, json, os, sys
from PIL import Image
site = sys.argv[1]; GC, GPER = 8, 64
L = lambda p: json.loads(gzip.decompress(base64.b64decode(open(p).read())))
S = lambda p, d: open(p, "w").write(base64.b64encode(gzip.compress(json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode(), 9)).decode())
P = L(f"{site}/data/press.txt"); saved = 0
for mid, p in P.items():
    if p.get("gc") or (p.get("s") or 1) < 2: continue
    F = p["f"]; frs = []
    for k in range(p["s"]):
        im = Image.open(f"{site}/data/press/{mid}-{k}.webp").convert("RGBA"); n = round(im.size[0] / F)
        frs += [im.crop((j * F, 0, j * F + F, F)) for j in range(n)]
    if len(frs) > GPER: continue
    cw = min(GC, len(frs)); rows = (len(frs) + GC - 1) // GC
    st = Image.new("RGBA", (F * cw, F * rows), (0, 0, 0, 0))
    for j, f in enumerate(frs): st.paste(f, ((j % GC) * F, (j // GC) * F))
    for k in range(p["s"]): os.remove(f"{site}/data/press/{mid}-{k}.webp")
    st.save(f"{site}/data/press/{mid}-0.webp", "WEBP", quality=90, method=4)
    saved += p["s"] - 1; p.update(per=GPER, gc=GC, n=len(frs), s=1)
S(f"{site}/data/press.txt", P); print("файлов меньше на", saved)
