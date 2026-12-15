"""Наводит порядок в телефонах (кроме уже выверенных Apple, Samsung, Google):
1) суббренды — к производителю: iQOO → vivo, Redmi и POCO → Xiaomi, Red Magic → Nubia; самостоятельные компании — к себе:
   Honor → HONOR (с ноября 2020 отдельная компания), Realme → realme, Nubia из ZTE → Nubia;
2) убирает из названия лишний префикс («BBK Vivo », «Vivo »);
3) сливает дубли внутри бренда: одинаковое название после нормализации, или «Модель 2021» при наличии «Модель» того же года выхода.
   Данные дублей (характеристики, фото, видео, цены, 3D) переносятся в основную запись. Журнал: data/seed/phones_normalize_log.json
python tools/site/phones_normalize.py [--write]"""
import base64, gzip, json, re, sys, collections
D = "web/prototype/v5/data"
def L(p): return json.loads(gzip.decompress(base64.b64decode(open(f"{D}/{p}").read())))
def S(p, o): open(f"{D}/{p}", "w").write(base64.b64encode(gzip.compress(json.dumps(o, ensure_ascii=False, separators=(",", ":")).encode(), 9)).decode())
c, s, d = L("c/phones.txt"), L("search.txt"), L("d/phones.txt")
meta, rel, press, media, vids, prices, feed, m3d = (L(x) for x in ("meta.txt", "rel.txt", "press.txt", "media.txt", "videos.txt", "prices.txt", "feed.txt", "m3d.txt"))
B = s["brands"]; PH = s["cats"].index("phones")
def bid(name):
    if name not in B: B.append(name)
    return B.index(name)
SKIP = {"Apple", "Samsung", "Google"}
# (префикс в названии, бренд-источник или None=любой) → бренд-цель
MOVE = [(r"^iQOO\b", None, "vivo"), (r"^Redmi\b", None, "Xiaomi"), (r"^(Poco|POCO)\b", None, "Xiaomi"), (r"^Red ?Magic\b", None, "Nubia"),
        (r"^Honor\b", None, "HONOR"), (r"^Realme\b", None, "realme"), (r"^Nubia\b", None, "Nubia")]
BRAND_MOVE = {"iQOO": "vivo", "Redmi": "Xiaomi", "POCO": "Xiaomi", "REDMAGIC": "Nubia"}
STRIP = [r"^BBK Vivo\s+", r"^Vivo\s+(?=\S)"]
log = {"brand": {}, "renamed": {}, "merged": {}}
srow = {r[0]: r for r in s["rows"] if r[1] == PH}; crow = {r[0]: r for r in c["rows"]}
for i, r in srow.items():
    b = B[r[2]]
    if b in SKIP: continue
    name = r[3]; nb = BRAND_MOVE.get(b, b)
    for pat, src, tgt in MOVE:
        if re.match(pat, name): nb = tgt; break
    for pat in STRIP: name = re.sub(pat, "", name)
    name = re.sub(r"^Realme\b", "realme", name)
    if b == "LG Electronics":  # артикулы операторов: «LG LMG900EM Velvet 5G» → «Velvet 5G»
        name = re.sub(r"^LG\s+", "", name); name = re.sub(r"^(LM|LGL|LGM)[A-Z0-9]+\s+", "", name); name = re.sub(r"^[KWQ] Series\s+", "", name); name = re.sub(r"(?i)^lg\s+", "", name)
        if name == "K92": name = "K92 5G"  # у LG одна модель K92 5G
    if b in ("LG Electronics", "ZTE", "BLU Products"): name = re.sub(r"\s+(LTE|5G)\s+(US|CA)\s+[A-Z0-9]+$", "", name)
    if nb != b: log["brand"][i] = [b, nb]; r[2] = crow[i][1] = bid(nb)
    if name != r[3]: log["renamed"][i] = [r[3], name]; r[3] = crow[i][2] = name
def norm(n): return re.sub(r"[^a-z0-9+]", "", n.lower().replace("plus", "+"))
def score(i):
    k = str(i); return (k in press) * 10000 + (k in media.get("ids", {})) * 1000 + (k in vids or k in m3d) * 500 + (k in prices) * 200 + len(d.get(k, {}).get("s", {}))
groups = collections.defaultdict(list)
for i, r in srow.items():
    if B[r[2]] in SKIP: continue
    n = r[3]; m = re.match(r"^(.*\S)\s+\(?(20[2-3]\d)\)?$", n)
    key = norm(n)
    if m and int(m.group(2)) == r[4]:  # «Модель 2021» = «Модель», если та вышла в том же году
        base = norm(m.group(1))
        if any(norm(o[3]) == base and o[2] == r[2] and o[4] == r[4] for o in srow.values()): key = base
    groups[(r[2], key)].append(i)
# вышли до 2020 года (правило сайта: только с 2020), год в базе был от поздней операторской версии
OLD = {("LG Electronics", "G8X ThinQ"): "LG G8X ThinQ — ноябрь 2019", ("LG Electronics", "Q70"): "LG Q70 — сентябрь 2019",
       ("LG Electronics", "W30 Pro"): "LG W30 Pro — 2019", ("LG Electronics", "style3"): "LG style3 — 2018", ("LG Electronics", "Stylo 5x"): "LG Stylo 5x — 2019"}
gone = set(); log["old"] = {}
for i, r in srow.items():
    why = OLD.get((B[r[2]], r[3]))
    if why: gone.add(str(i)); log["old"][str(i)] = why
for (b, key), ids in groups.items():
    if len(ids) < 2: continue
    ids.sort(key=lambda i: (-score(i), len(srow[i][3]), i)); prim, rest = str(ids[0]), [str(x) for x in ids[1:]]
    pd = d.setdefault(prim, {"s": {}, "src": [], "lic": [], "tr": "C", "v": [], "nv": 0, "life": None})
    for o in rest:
        od = d.get(o) or {}
        for k, v in od.get("s", {}).items(): pd["s"].setdefault(k, v)
        for k in ("src", "lic"):
            for x in od.get(k, []):
                if x not in pd.setdefault(k, []): pd[k].append(x)
        pd["v"] = list(dict.fromkeys(pd.get("v", []) + od.get("v", []) + [log["renamed"].get(int(o), [srow[int(o)][3]])[0]]))
        for st in (press, media.get("ids", {}), vids, prices, m3d):
            if o in st and prim not in st: st[prim] = st[o]
            st.pop(o, None)
        if o in rel and prim not in rel: rel[prim] = rel[o]
        gone.add(o)
    pd["nv"] = len(pd.get("v", []))
    names = [srow[int(x)][3] for x in [prim] + rest]
    plain = [n for n in names if not re.search(r"\s\(?20[2-3]\d\)?$", n)]
    if B[b] == "Motorola":  # у Motorola год — часть официального названия: «moto g power (2021)»
        yr = srow[int(prim)][4]; basen = re.sub(r"\s+\(?20[2-3]\d\)?$", "", min(names, key=len)); best = f"{basen} ({yr})" if any(n != basen for n in names) and len(plain) < len(names) else min(names, key=len)
    else: best = min(plain or names, key=len)
    if best != srow[int(prim)][3]: srow[int(prim)][3] = crow[int(prim)][2] = best
    log["merged"][prim] = [srow[int(prim)][3], [srow[int(o)][3] for o in rest]]
for o in gone:
    for st in (press, media.get("ids", {}), vids, prices, m3d): st.pop(o, None)
print("старше 2020:", len(log["old"]), "смена бренда", len(log["brand"]), "переименовано", len(log["renamed"]), "слито групп", len(log["merged"]), "записей убрано", len(gone))
for k, v in list(log["merged"].items())[:40]: print("  ", v)
if "--write" in sys.argv:
    c["rows"] = [r for r in c["rows"] if str(r[0]) not in gone]; s["rows"] = [r for r in s["rows"] if str(r[0]) not in gone]
    for i in gone: d.pop(i, None); rel.pop(i, None)
    feed[:] = [f for f in feed if str(f.get("i")) not in gone]
    n_ph = sum(1 for r in s["rows"] if r[1] == PH)
    for cat in meta["categories"]:
        if cat["slug"] == "phones": cat["ready"] = sum(1 for r in s["rows"] if r[1] == PH and r[5]); cat["models"] = n_ph
    cnt = collections.Counter(B[r[2]] for r in s["rows"] if r[1] == PH)
    meta["topBrands"]["phones"] = [[b, k] for b, k in cnt.most_common(len(meta["topBrands"]["phones"]))]
    meta["totals"]["models"] = len(s["rows"])
    for p, o in (("c/phones.txt", c), ("search.txt", s), ("d/phones.txt", d), ("meta.txt", meta), ("rel.txt", rel), ("press.txt", press), ("media.txt", media),
                 ("videos.txt", vids), ("prices.txt", prices), ("feed.txt", feed), ("m3d.txt", m3d)): S(p, o)
    json.dump(log, open("data/seed/phones_normalize_log.json", "w"), ensure_ascii=False, indent=1); print("записано")
