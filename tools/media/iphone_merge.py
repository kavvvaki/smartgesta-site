"""Склейка источников iPhone в один манифест для press_pack2:
цвета — presskit-iphone2 (если цвета нет — presskit-iphone / presskit-apple), пресс-фото устройств — presskit-apple-nr (общие для пары моделей).
  python tools/media/iphone_merge.py OUT IPHONE2 IPHONE1 APPLE NR"""
import json, os, re, sys
out, r2, r1, ra, rn = sys.argv[1:6]
rc = sys.argv[6] if len(sys.argv) > 6 else None   # папка картинок страницы сравнения apple.com/iphone/compare
rp = sys.argv[7] if len(sys.argv) > 7 else None   # ветка presskit-apple-pages (страницы продукта + newsroom)
src = open(os.path.join(os.path.dirname(__file__), "iphone_full.py")).read()
exec(src[src.find("DEV = re.compile"):src.find("ART = {")])
PAIR = [(18120, 18119), (18146, 18145), (18166, 18165), (18188, 18187), (18205, 18204), (18228, 18229), (18206, 18197), (18190, 18189),
        (18167, 18156), (18147, 18136), (18121, 18112), (18234, 18233)]
CMPMAP = {"18121": "iphone12", "18112": "iphone12_mini", "18120": "iphone12_pro", "18119": "iphone12_pro_max", "18127": "iphoneSE_2nd_gen",
          "18147": "iphone13", "18136": "iphone13_mini", "18146": "iphone13_pro", "18145": "iphone13_pro_max", "18170": "iphoneSE_3rd_gen",
          "18167": "iphone14", "18156": "iphone14_plus", "18166": "iphone14_pro", "18165": "iphone14_pro_max", "18190": "iphone15", "18189": "iphone15_plus",
          "18188": "iphone15_pro", "18187": "iphone15_pro_max", "18206": "iphone16", "18197": "iphone16_plus", "18205": "iphone16_pro", "18204": "iphone16_pro_max",
          "18227": "iphone16e", "18230": "iphone17", "18228": "iphone17_pro", "18229": "iphone17_pro_max", "18231": "iphone_air", "18232": "iphone17e",
          "18234": "iphone_18_pro", "18233": "iphone_18_pro_max", "18235": "iphone_duo"}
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
    if rc:   # страница сравнения: один кадр на цвет
        import glob
        for f in sorted(glob.glob(f"{rc}/compare_*_large_2x.*")):
            m = re.match(r"compare_(.+?)__", os.path.basename(f)); key = m.group(1)
            mm = CMPMAP.get(k)
            if not mm or not key.startswith(mm + "_"): continue
            col = key[len(mm) + 1:]
            if re.match(r"(pro|max|mini|plus|\d)", col): continue
            code = col.replace("_", "").replace("productred", "red").replace("space", "space").replace("spacegrey", "spacegray")
            code = {"pacificblue": "pacificblue", "pink": "pink" if k not in ("18232",) else "softpink", "skyblue": "skyblue"}.get(code, code)
            if k == "18232" and code == "pink": code = "softpink"
            code = {c.replace("-", ""): c for c in cols}.get(code, code)
            tgt = cols.setdefault(code, {"name": col.replace("_", " ").title(), "imgs": []})
            tgt["imgs"].append({"f": rel(rc, os.path.basename(f)), "src": "https://www.apple.com/iphone/compare/", "angle": "compare"})
    press = []
    if rp:
        for kk in (k, sib.get(k)):
            sj = f"{rp}/{kk}/src.json"
            if kk and os.path.exists(sj):
                own = re.sub(r"[^a-z0-9]", "", (m2.get(kk) or m1.get(kk) or ma.get(kk) or {}).get("name", "").lower())
                for i in json.load(open(sj)):
                    fn = i["src"].rsplit("/", 1)[1].lower()
                    if re.search(r"trade.?in|upgrade|contrast|compare|android|switch|incentive|case|wallet|strap|charger|card|accessor", fn): continue
                    other = re.findall(r"iphone[_-]?(\d\d[a-z]?|air|duo|se)[_-]?(pro[_-]?max|pro|plus|mini|e)?", fn)
                    if other and not any(re.sub(r"[^a-z0-9]", "", "iphone" + a + b) in own or own.startswith(re.sub(r"[^a-z0-9]", "", "iphone" + a + b)) for a, b in other): continue
                    press.append({"f": rel(rp, f"{kk}/{i['f']}"), "src": i["src"]})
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
