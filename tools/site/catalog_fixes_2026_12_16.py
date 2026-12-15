"""Точечные поправки каталога 16.12.2026 (с источниками) + пересчёт гистограммы лет в meta.txt.
- Motorola Signature (30222): вышел в январе 2026 (анонс 7.01.2026, phonearena.com), а не в 2027.
- Airbus ZEROe (234024): концепт водородного самолёта, не выпускался — не «вышедшая техника», убран."""
import base64, gzip, json, collections
D = "web/prototype/v5/data"
def L(p): return json.loads(gzip.decompress(base64.b64decode(open(f"{D}/{p}").read())))
def S(p, o): open(f"{D}/{p}", "w").write(base64.b64encode(gzip.compress(json.dumps(o, ensure_ascii=False, separators=(",", ":")).encode(), 9)).decode())
s, meta, rel, cph = L("search.txt"), L("meta.txt"), L("rel.txt"), L("c/phones.txt")
for r in s["rows"]:
    if r[0] == 30222: r[4] = 2026
for r in cph["rows"]:
    if r[0] == 30222: r[3] = 2026
rel["30222"] = 202601
ca = L("c/aircraft.txt"); ca["rows"] = [r for r in ca["rows"] if r[0] != 234024]; s["rows"] = [r for r in s["rows"] if r[0] != 234024]
cnt = collections.Counter(s["cats"][r[1]] for r in s["rows"])
for c in meta["categories"]:
    if c["slug"] in cnt: c["models"] = cnt[c["slug"]]
    rows = [r for r in s["rows"] if s["cats"][r[1]] == c["slug"]]
    c["ready"] = sum(1 for r in rows if r[5])
    meta["hist"][c["slug"]] = sorted([list(x) for x in collections.Counter(r[4] for r in rows if r[4]).items()])
meta["totals"]["models"] = len(s["rows"]); meta["totals"]["ready"] = sum(1 for r in s["rows"] if r[5])
for p, o in (("search.txt", s), ("meta.txt", meta), ("rel.txt", rel), ("c/phones.txt", cph), ("c/aircraft.txt", ca)): S(p, o)
print(meta["totals"], meta["hist"]["phones"])
