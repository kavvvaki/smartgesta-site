"""Ручные правки каталога телефонов по списку (каждая с причиной/источником).
FIX.json: {"brand": "OPPO", "src": "URL", "rename": {"Старое имя": "Новое"}, "merge": {"Дубль": "Основная"},
           "rebrand": {"Имя": "Бренд"}, "year": {"Имя": "ГГГГ-ММ"}}
Имена ищутся внутри бренда (точное совпадение). Слияние переносит характеристики, фото, видео, 3D, цены в основную запись.
Журнал: data/seed/phones_manual_fix_log.json
python tools/site/phones_manual_fix.py FIX.json [--write]"""
import base64, gzip, json, sys, collections
D = "web/prototype/v5/data"
def L(p): return json.loads(gzip.decompress(base64.b64decode(open(f"{D}/{p}").read())))
def S(p, o): open(f"{D}/{p}", "w").write(base64.b64encode(gzip.compress(json.dumps(o, ensure_ascii=False, separators=(",", ":")).encode(), 9)).decode())
fx = json.load(open(sys.argv[1]))
c, s, d = L("c/phones.txt"), L("search.txt"), L("d/phones.txt")
meta, rel, press, media, vids, prices, feed, m3d = (L(x) for x in ("meta.txt", "rel.txt", "press.txt", "media.txt", "videos.txt", "prices.txt", "feed.txt", "m3d.txt"))
B = s["brands"]; PH = s["cats"].index("phones")
srow = {r[0]: r for r in s["rows"] if r[1] == PH}; crow = {r[0]: r for r in c["rows"]}
def find(name, brand=None):
    if name.startswith("#"): return int(name[1:])  # по id, когда имена совпадают
    if "::" in name: brand, name = name.split("::", 1)
    brand = brand or fx["brand"]
    hit = [i for i, r in srow.items() if B[r[2]] == brand and r[3] == name]
    if len(hit) != 1: raise SystemExit(f"не найдено однозначно: {brand} / {name} → {hit}")
    return hit[0]
log = {"src": fx.get("src"), "rename": {}, "merge": {}, "rebrand": {}, "year": {}}; gone = set()
for a, b in fx.get("merge", {}).items():
    o, p = find(a), find(b); po, oo = str(p), str(o)
    pd = d.setdefault(po, {"s": {}, "src": [], "lic": [], "tr": "C", "v": [], "nv": 0, "life": None}); od = d.get(oo) or {}
    for k, v in od.get("s", {}).items(): pd["s"].setdefault(k, v)
    for k in ("src", "lic"):
        for x in od.get(k, []):
            if x not in pd.setdefault(k, []): pd[k].append(x)
    pd["v"] = list(dict.fromkeys(pd.get("v", []) + od.get("v", []) + [a])); pd["nv"] = len(pd["v"])
    for st in (press, media.get("ids", {}), vids, prices, m3d):
        if oo in st and po not in st: st[po] = st[oo]
        st.pop(oo, None)
    if oo in rel and po not in rel: rel[po] = rel[oo]
    if len(pd["s"]) >= 5: srow[p][5] = crow[p][4] = 1
    gone.add(oo); log["merge"][oo] = [a, po, b]
for a, b in fx.get("rename", {}).items():
    i = find(a); srow[i][3] = crow[i][2] = b; log["rename"][str(i)] = [a, b]
for a, b in fx.get("rebrand", {}).items():
    i = find(a)
    if b not in B: B.append(b)
    if b not in meta["brands"]: meta["brands"].append(b)  # список имён брендов сайта должен совпадать с search.brands
    srow[i][2] = crow[i][1] = B.index(b); log["rebrand"][str(i)] = [a, fx["brand"], b]
for a, ym in fx.get("year", {}).items():
    i = find(a); y = int(ym[:4]); old = srow[i][4]; srow[i][4] = crow[i][3] = y
    if len(ym) >= 7: rel[str(i)] = int(ym[:4] + ym[5:7])
    log["year"][str(i)] = [a, old, ym]
for k, v in log.items():
    if isinstance(v, dict):
        for x in v.values(): print(k, x)
print("убрано", len(gone))
if "--write" in sys.argv:
    c["rows"] = [r for r in c["rows"] if str(r[0]) not in gone]; s["rows"] = [r for r in s["rows"] if str(r[0]) not in gone]
    for i in gone: d.pop(i, None); rel.pop(i, None)
    feed[:] = [f for f in feed if str(f.get("i")) not in gone]
    rows = [r for r in s["rows"] if r[1] == PH]
    for cat in meta["categories"]:
        if cat["slug"] == "phones": cat["models"] = len(rows); cat["ready"] = sum(1 for r in rows if r[5])
    meta["hist"]["phones"] = sorted([list(x) for x in collections.Counter(r[4] for r in rows).items()])
    cnt = collections.Counter(B[r[2]] for r in rows); meta["topBrands"]["phones"] = [[b, k] for b, k in cnt.most_common(len(meta["topBrands"]["phones"]))]
    meta["totals"]["models"] = len(s["rows"]); meta["totals"]["ready"] = sum(1 for r in s["rows"] if r[5])
    for p, o in (("c/phones.txt", c), ("search.txt", s), ("d/phones.txt", d), ("meta.txt", meta), ("rel.txt", rel), ("press.txt", press), ("media.txt", media),
                 ("videos.txt", vids), ("prices.txt", prices), ("feed.txt", feed), ("m3d.txt", m3d)): S(p, o)
    old = []
    try: old = json.load(open("data/seed/phones_manual_fix_log.json"))
    except FileNotFoundError: pass
    old.append(log); json.dump(old, open("data/seed/phones_manual_fix_log.json", "w"), ensure_ascii=False, indent=1); print("записано")
