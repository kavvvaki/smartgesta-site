"""Добавить характеристики к моделям телефонов: JSON {id: {key: value}}, источник URL. Существующие значения не меняет.
Готовность (ready) = год и ≥5 характеристик. python tools/site/apply_specs.py SPECS.json SRC_URL LICENSE"""
import base64, gzip, json, sys
D = "web/prototype/v5/data"
def L(p): return json.loads(gzip.decompress(base64.b64decode(open(f"{D}/{p}").read())))
def S(p, o): open(f"{D}/{p}", "w").write(base64.b64encode(gzip.compress(json.dumps(o, ensure_ascii=False, separators=(",", ":")).encode(), 9)).decode())
c, s, d, meta = L("c/phones.txt"), L("search.txt"), L("d/phones.txt"), L("meta.txt")
sp = json.load(open(sys.argv[1])); src, lic = sys.argv[2], sys.argv[3]; PH = s["cats"].index("phones")
for i, kv in sp.items():
    e = d.setdefault(str(i), {"s": {}, "src": [], "lic": [], "tr": "B", "v": [], "nv": 0, "life": None})
    for k, v in kv.items(): e["s"].setdefault(k, [v, 1, 1])
    if src not in e["src"]: e["src"].append(src)
    if lic not in e["lic"]: e["lic"].append(lic)
    n = len(e["s"])
    for r in c["rows"]:
        if r[0] == int(i):
            for j, k in enumerate(c["nums"]):
                if r[8 + j] is None and k in e["s"] and isinstance(e["s"][k][0], (int, float)): r[8 + j] = e["s"][k][0]
            if n >= 5: r[4] = 1
    for r in s["rows"]:
        if r[0] == int(i) and n >= 5: r[5] = 1
    print(i, n)
rows = [r for r in s["rows"] if r[1] == PH]
for cat in meta["categories"]:
    if cat["slug"] == "phones": cat["ready"] = sum(1 for r in rows if r[5])
meta["totals"]["ready"] = sum(1 for r in s["rows"] if r[5])
for p, o in (("c/phones.txt", c), ("search.txt", s), ("d/phones.txt", d), ("meta.txt", meta)): S(p, o)
