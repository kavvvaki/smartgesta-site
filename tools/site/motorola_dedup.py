"""Дубли Motorola: одна модель под разными подписями из разных источников
(«Edge 20» / «Moto Edge 20», «Razr 50» / «RAZR 50 5G 2024», «Moto G Pure 2021 LTE US» и т.п.).
Ключ = название без «Moto» перед Edge/Razr/One/X/S, без сети 5G, года, «Nth gen», региона (LTE US, LATAM, NA, SIM).
Сливаем только если годы выхода отличаются не больше чем на 1 и чип совпадает (если чип есть у обеих).
python tools/site/motorola_dedup.py [--write] → JSON-правки для phones_manual_fix.py"""
import base64, gzip, json, re, sys, collections, subprocess
D = "web/prototype/v5/data"
def L(p): return json.loads(gzip.decompress(base64.b64decode(open(f"{D}/{p}").read())))
s, d = L("search.txt"), L("d/phones.txt"); B = s["brands"]; PH = s["cats"].index("phones")
rows = [r for r in s["rows"] if r[1] == PH and B[r[2]] == "Motorola"]
def key(n):
    x = n.lower()
    x = re.sub(r"\b(x?lte|latam|na|us|sim)\b", " ", x)
    x = re.sub(r"\b\d(st|nd|rd|th) gen\b", " ", x)
    x = re.sub(r"^moto\s+(?=(edge|razr|one|x\d|s\d))", "", x)
    x = re.sub(r"\b5g\b|\(?\b20[12]\d\b\)?", " ", x).replace("plus", "+")
    return re.sub(r"[^a-z0-9+]", "", x)
def soc(i):
    v = (d.get(str(i), {}).get("s", {}).get("soc") or [""])[0].lower()
    return re.sub(r"(qualcomm|snapdragon|mediatek|dimensity|helio|unisoc|samsung|exynos|5g|4g|[^a-z0-9+])", "", v)
def nyear(n):
    m = re.search(r"\b(20[12]\d)\b", n); return int(m.group(1)) if m else None
def good(n):  # насколько подпись похожа на официальную
    return (bool(re.search(r"\b(lte|latam|gen|sim)\b", n, re.I)), not re.search(r"\(20\d\d\)", n) and bool(nyear(n)), n.startswith("Moto Edge") or n.startswith("RAZR"), len(n))
g = collections.defaultdict(list)
for r in rows: g[key(r[3])].append(r)
merge = {}
for k, rs in g.items():
    if len(rs) < 2: continue
    rs.sort(key=lambda r: good(r[3])); used = set()
    for a in rs:
        if a[0] in used: continue
        for b in rs:
            if b is a or b[0] in used: continue
            ya, yb = nyear(a[3]) or a[4], nyear(b[3]) or b[4]
            if abs(a[4] - b[4]) > 1: continue
            if nyear(a[3]) and nyear(b[3]) and nyear(a[3]) != nyear(b[3]): continue
            sa, sb = soc(a[0]), soc(b[0])
            if sa and sb and sa != sb: continue
            if not (sa and sb) and a[4] != b[4]: continue
            if not (sa and sb) and nyear(a[3]) and nyear(b[3]) and nyear(a[3]) != nyear(b[3]): continue
            merge["#%d" % b[0]] = "#%d" % a[0]; used.add(b[0]); print(f"  {b[3]} [{b[4]}] → {a[3]} [{a[4]}]")
        used.add(a[0])
print(len(merge))
json.dump({"brand": "Motorola", "src": "сверка подписей; чип и год из карточек", "merge": merge}, open("/tmp/moto_fix.json", "w"), ensure_ascii=False)
