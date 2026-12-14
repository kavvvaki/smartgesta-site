"""Склейка источников iPhone в один манифест для press_pack2:
цвета — presskit-iphone2 (если цвета нет — presskit-iphone / presskit-apple), пресс-фото устройств — presskit-apple-nr (общие для пары моделей).
  python tools/media/iphone_merge.py OUT IPHONE2 IPHONE1 APPLE NR"""
import json, os, re, sys
out, r2, r1, ra, rn = sys.argv[1:6]
src = open(os.path.join(os.path.dirname(__file__), "iphone_full.py")).read()
exec(src[src.find("DEV = re.compile"):src.find("ART = {")])
PAIR = [(18120, 18119), (18146, 18145), (18166, 18165), (18188, 18187), (18205, 18204), (18228, 18229), (18206, 18197), (18190, 18189),
        (18167, 18156), (18147, 18136), (18121, 18112), (18234, 18233)]
sib = {}
for a, b in PAIR: sib[str(a)] = str(b); sib[str(b)] = str(a)
L = lambda r: json.load(open(f"{r}/manifest.json")) if os.path.exists(f"{r}/manifest.json") else {}
m2, m1, ma, mn = L(r2), L(r1), L(ra), L(rn)
os.makedirs(out, exist_ok=True); man = {}
def rel(root, f):
    return os.path.relpath(os.path.join(root, f), out)
for k in sorted(set(m2) | set(m1) | set(ma), key=int):
    v = m2.get(k) or m1.get(k) or ma.get(k)
    cols = {}
    for root, mm in ((r2, m2), (r1, m1), (ra, ma)):
        for c, x in mm.get(k, {}).get("colors", {}).items():
            if x.get("press") or c in cols or not x["imgs"]: continue
            cols[c] = {"name": x.get("name", c), "imgs": [dict(i, f=rel(root, i["f"])) for i in x["imgs"]]}
    press = []
    for kk in (k, sib.get(k)):
        for c, x in mn.get(kk or "", {}).get("colors", {}).items():
            for i in x["imgs"]:
                fn = i["src"].rsplit("/", 1)[1]
                if DEV.search(fn) and not NOT.search(fn) and not re.search(r"Case|Contact-Posters|Live-Stickers|NameDrop|AirPods|FineWoven|Precision-Finding|USB-C|Camera-Control|back-camera|camera-system", fn):
                    press.append(dict(i, f=rel(rn, i["f"])))
    if press: cols["press"] = {"name": "Пресс-фото Apple Newsroom", "imgs": press, "press": True}
    man[k] = {"name": v.get("name"), "brand": "Apple", "found": bool(cols), "page": v.get("page", "https://www.apple.com/iphone/"), "colors": cols,
              "rights": "Official Apple product image (apple.com / Apple Newsroom)"}
json.dump(man, open(f"{out}/manifest.json", "w"), ensure_ascii=False, indent=1)
print(len(man), "models")
