"""Официальные фото всех iPhone с 2020 года с серверов Apple (store.storeimages.cdn-apple.com, как на apple.com/shop).
Имена картинок Apple строит по шаблонам: iphone-16-pink-select-202409, iphone-14-pro-finish-select-202209-6-1inch-deeppurple,
refurb-iphone-15-pro-bluetitanium-202412 … Проверяем кандидатов и сохраняем найденные (+ ракурсы _AV1.._AV6).
Цвета — официальные названия Apple. Выход: out/apple/<id>/<цвет>-<n>.webp + out/manifest.json"""
import json, os, io, sys, time, urllib.request, concurrent.futures as cf
from PIL import Image
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36 SmartgestaPressBot"
BASE = "https://store.storeimages.cdn-apple.com/1/as-images.apple.com/is/"
M = [  # id, slug, ym, size, colors
 (18121, "12", "202010", "6-1inch", "black white red green blue purple"), (18112, "12-mini", "202010", "5-4inch", "black white red green blue purple"),
 (18120, "12-pro", "202010", "6-1inch", "graphite silver gold pacificblue"), (18119, "12-pro-max", "202010", "6-7inch", "graphite silver gold pacificblue"),
 (18127, "se", "202004", "4-7inch", "black white red"), (18170, "se", "202203", "4-7inch", "midnight starlight red"),
 (18147, "13", "202109", "6-1inch", "midnight starlight pink blue red green"), (18136, "13-mini", "202109", "5-4inch", "midnight starlight pink blue red green"),
 (18146, "13-pro", "202109", "6-1inch", "graphite gold silver sierrablue alpinegreen"), (18145, "13-pro-max", "202109", "6-7inch", "graphite gold silver sierrablue alpinegreen"),
 (18167, "14", "202209", "6-1inch", "midnight purple starlight red blue yellow"), (18156, "14-plus", "202209", "6-7inch", "midnight purple starlight red blue yellow"),
 (18166, "14-pro", "202209", "6-1inch", "spaceblack silver gold deeppurple"), (18165, "14-pro-max", "202209", "6-7inch", "spaceblack silver gold deeppurple"),
 (18190, "15", "202309", "6-1inch", "black blue green yellow pink"), (18189, "15-plus", "202309", "6-7inch", "black blue green yellow pink"),
 (18188, "15-pro", "202309", "6-1inch", "blacktitanium whitetitanium bluetitanium naturaltitanium"), (18187, "15-pro-max", "202309", "6-7inch", "blacktitanium whitetitanium bluetitanium naturaltitanium"),
 (18206, "16", "202409", "6-1inch", "black white pink teal ultramarine"), (18197, "16-plus", "202409", "6-7inch", "black white pink teal ultramarine"),
 (18205, "16-pro", "202409", "6-3inch", "blacktitanium whitetitanium naturaltitanium deserttitanium"), (18204, "16-pro-max", "202409", "6-9inch", "blacktitanium whitetitanium naturaltitanium deserttitanium"),
 (18227, "16e", "202502", "6-1inch", "black white"), (18228, "17-pro", "202509", "6-3inch", "silver cosmicorange deepblue"), (18229, "17-pro-max", "202509", "6-9inch", "silver cosmicorange deepblue"),
 (18235, "duo", "202609", "7-6inch", "night-sky star-white"),
]
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
man = json.load(open(f"{out}/manifest.json")) if os.path.exists(f"{out}/manifest.json") else {}
def fetch(name):
    try:
        r = urllib.request.Request(BASE + name + "?wid=1400&hei=1400&fmt=png-alpha", headers={"User-Agent": UA})
        with urllib.request.urlopen(r, timeout=30) as f: b = f.read()
        im = Image.open(io.BytesIO(b)); im.load()
        if min(im.size) < 300 or len(b) < 6000: return None
        return im
    except Exception: return None
months = [f"{y}{m:02d}" for y in range(2020, 2027) for m in range(1, 13)]
def cands(slug, ym, size, c):
    y = ym[:4]; L = [f"iphone-{slug}-{c}-select-{ym}", f"iphone-{slug}-finish-select-{ym}-{size}-{c}", f"iphone-{slug}-finish-select-{c}-{ym}",
         f"iphone-{slug}-{c}-select-{y}", f"iphone-{slug}-{c}-select", f"iphone-{slug}-{c}-hero"]
    if slug == "se": L += [f"iphone-se-{c}-select-{y}", f"iphone-se-{c}-select-{ym}"]
    return L
import re as _re
def hy(c): return _re.sub(r"(?<=[a-z])(blue|green|purple|black|titanium|white|gold|orange|sky|red)$", r"-\1", c)
def one(mid, slug, ym, size, color):
    for n in cands(slug, ym, size, color) + (cands(slug, ym, size, hy(color)) if hy(color) != color else []):
        im = fetch(n)
        if im: return n, im
    for mo in months:
        if mo < ym: continue
        n = f"refurb-iphone-{slug}-{color}-{mo}"; im = fetch(n)
        if im: return n, im
    return None, None
for mid, slug, ym, size, colors in M:
    if man.get(str(mid), {}).get("found"): continue
    cols = {}; d = f"{out}/apple/{mid}"; os.makedirs(d, exist_ok=True)
    with cf.ThreadPoolExecutor(6) as ex:
        res = list(ex.map(lambda c: (c, *one(mid, slug, ym, size, c)), colors.split()))
    for c, n, im in res:
        if not n: continue
        got = []; ims = [(n, im)] + [(n + f"_AV{k}", fetch(n + f"_AV{k}")) for k in range(1, 7)]
        for k, (nn, ii) in enumerate(ims):
            if ii is None: continue
            ii = ii.convert("RGBA") if ii.mode in ("RGBA", "LA", "P") else ii.convert("RGB"); ii.thumbnail((1400, 1400))
            f = f"apple/{mid}/{c}-{k}.webp"; ii.save(f"{out}/{f}", "WEBP", quality=88); got.append({"f": f, "src": BASE + nn})
        if got: cols[c] = {"name": c, "imgs": got}
    man[str(mid)] = {"name": f"iPhone {slug}", "brand": "Apple", "found": bool(cols), "page": "https://www.apple.com/shop/buy-iphone", "colors": cols, "rights": "Official Apple product image, apple.com"}
    print("ok" if cols else "miss", slug, {c: len(v["imgs"]) for c, v in cols.items()}, flush=True)
    json.dump(man, open(f"{out}/manifest.json", "w"), ensure_ascii=False, indent=1)
