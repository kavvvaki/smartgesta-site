"""Второй проход по телефонам (кроме Apple/Samsung/Google): слияние одной и той же модели под разными подписями.
- «iQOO» в начало названия моделей бывшего бренда iQOO («Z9 5G» → «iQOO Z9 5G»); убрать «BBK», «Price in …», «Base Edition», «standard version».
- Одна модель = тот же бренд + то же название без сетевого суффикса + тот же год (год из названия, иначе год выхода).
  «X80» и «X80 5G» сливаются; «Y27 4G» и «Y27 5G» — нет (обе версии реальны); если у модели без суффикса чип совпадает
  с одной из версий — сливается с ней. Журнал: data/seed/phones_normalize2_log.json
python tools/site/phones_normalize2.py [--brand vivo] [--write]"""
import base64, gzip, json, re, sys, collections
D = "web/prototype/v5/data"
def L(p): return json.loads(gzip.decompress(base64.b64decode(open(f"{D}/{p}").read())))
def S(p, o): open(f"{D}/{p}", "w").write(base64.b64encode(gzip.compress(json.dumps(o, ensure_ascii=False, separators=(",", ":")).encode(), 9)).decode())
c, s, d = L("c/phones.txt"), L("search.txt"), L("d/phones.txt")
meta, rel, press, media, vids, prices, feed, m3d = (L(x) for x in ("meta.txt", "rel.txt", "press.txt", "media.txt", "videos.txt", "prices.txt", "feed.txt", "m3d.txt"))
B = s["brands"]; PH = s["cats"].index("phones"); SKIP = {"Apple", "Samsung", "Google"}
only = sys.argv[sys.argv.index("--brand") + 1] if "--brand" in sys.argv else None
srow = {r[0]: r for r in s["rows"] if r[1] == PH}; crow = {r[0]: r for r in c["rows"]}
log = {"renamed": {}, "merged": {}}
fromiqoo = {int(k) for k, v in json.load(open("data/seed/phones_normalize_log.json")).get("brand", {}).items() if v[0] == "iQOO"}
try:
    p1 = json.load(open("data/seed/phones_normalize_log_pass1.json"))
    fromiqoo |= {int(k) for k, v in p1.get("brand", {}).items() if v[0] == "iQOO"}
except FileNotFoundError: pass
def setname(i, n):
    if n != srow[i][3]: log["renamed"].setdefault(str(i), [srow[i][3], n])[1:] = [n]; srow[i][3] = crow[i][2] = n
for i, r in srow.items():
    b = B[r[2]]
    if b in SKIP or (only and b != only): continue
    n = r[3]
    n = re.sub(r"(?i)^BBK\s+(vivo\s+)?", "", n)
    n = re.sub(r"\s*\(\d+GB/\d+GB\)\s*Price in .*$", "", n); n = re.sub(r"(?i)\s+price in .*$", "", n)
    n = re.sub(r"(?i)\s+(base edition|standard version|standard|normal)(?=\s|$)", "", n).strip()
    if b == "vivo" and i in fromiqoo and not n.lower().startswith("iqoo"): n = "iQOO " + n
    setname(i, n)
NET = re.compile(r"(?i)\s+([45]G)(?=\s|$)")
YR = re.compile(r"\s+\(?(20[2-3]\d)\)?(?=\s|$)")
def parts(r):
    n = r[3]; m = YR.search(n); y = int(m.group(1)) if m else r[4]; n2 = YR.sub("", n)
    net = (NET.search(n2).group(1).upper() if NET.search(n2) else "")
    base = re.sub(r"[^a-z0-9+]", "", re.sub(r"(?i)\s*plus\b", "+", NET.sub("", n2)).lower())
    return base, y, net
def soc(i): return (d.get(str(i), {}).get("s", {}).get("soc") or [None])[0]
def score(i):
    k = str(i); return (k in press) * 10000 + (k in media.get("ids", {})) * 1000 + (k in vids or k in m3d) * 500 + (k in prices) * 200 + len(d.get(k, {}).get("s", {}))
try: PROTECT = {int(x["id"]) for x in json.load(open("data/seed/added_models.json"))}  # добавлены по источнику как отдельные модели
except FileNotFoundError: PROTECT = set()
grp = collections.defaultdict(list)
for i, r in srow.items():
    if B[r[2]] in SKIP or (only and B[r[2]] != only): continue
    if i in PROTECT: continue
    base, y, net = parts(r); grp[(r[2], base, y)].append((i, net))
gone = set(); clusters = []
for key, mem in grp.items():
    if len(mem) < 2: continue
    by = collections.defaultdict(list)
    for i, net in mem: by[net].append(i)
    if "4G" in by and "5G" in by:   # обе версии реальны; без суффикса — к той, где совпал чип
        for i in by.pop("", []):
            t = next((n for n in ("5G", "4G") if any(soc(j) and soc(j) == soc(i) for j in by[n])), None)
            if t: by[t].append(i)
            else: by.setdefault("", []).append(i)
    else:
        merged = by.pop("", []) + by.pop("5G", []) + by.pop("4G", []); by = {}
        # разные чипы = разные телефоны (vivo V21e 4G и V21e 5G): делим по чипу, без чипа — к самой большой группе
        sc = collections.defaultdict(list); nos = []
        def sk(i): return re.sub(r"(mediatek|qualcomm|snapdragon|samsung|exynos|unisoc|hisilicon|kirin|dimensity|helio|5g|4g|[^a-z0-9])", "", (soc(i) or "").lower())
        for i in merged:
            k = sk(i)
            if not k: nos.append(i); continue
            hit = next((x for x in sc if x in k or k in x), None)
            sc[hit if hit else k].append(i)
        if sc:
            big = max(sc, key=lambda k: len(sc[k])); sc[big] += nos
            for k, v in sc.items(): by[k] = v
        elif nos: by["*"] = nos
    for net, ids in by.items():
        if len(ids) > 1: clusters.append(ids)
PAREN = re.compile(r"\((20[2-3]\d)\)")
clusters = [ids for ids in clusters if len({bool(PAREN.search(srow[i][3])) for i in ids}) == 1]  # «Moto G (2020)» ≠ «Moto G 5G»
for ids in clusters:
    ids.sort(key=lambda i: (-score(i), i)); prim, rest = str(ids[0]), [str(x) for x in ids[1:]]
    pd = d.setdefault(prim, {"s": {}, "src": [], "lic": [], "tr": "C", "v": [], "nv": 0, "life": None})
    for o in rest:
        od = d.get(o) or {}
        for k, v in od.get("s", {}).items(): pd["s"].setdefault(k, v)
        for k in ("src", "lic"):
            for x in od.get(k, []):
                if x not in pd.setdefault(k, []): pd[k].append(x)
        pd["v"] = list(dict.fromkeys(pd.get("v", []) + od.get("v", []) + [srow[int(o)][3]]))
        for st in (press, media.get("ids", {}), vids, prices, m3d):
            if o in st and prim not in st: st[prim] = st[o]
            st.pop(o, None)
        if o in rel and prim not in rel: rel[prim] = rel[o]
        gone.add(o)
    pd["nv"] = len(pd.get("v", []))
    names = [srow[int(x)][3] for x in [prim] + rest]
    best = min(names, key=lambda n: (bool(YR.search(n)) and B[srow[int(prim)][2]] != "Motorola", len(n)))
    setname(int(prim), best)
    log["merged"][prim] = [best, [srow[int(o)][3] for o in rest]]
print("переименовано", len(log["renamed"]), "групп слито", len(log["merged"]), "записей убрано", len(gone))
for v in list(log["merged"].values())[:400]: print("  ", v[0], "<=", v[1])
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
    old = {}
    try: old = json.load(open("data/seed/phones_normalize2_log.json"))
    except FileNotFoundError: pass
    for k in log: old.setdefault(k, {}).update(log[k])
    json.dump(old, open("data/seed/phones_normalize2_log.json", "w"), ensure_ascii=False, indent=1); print("записано")
