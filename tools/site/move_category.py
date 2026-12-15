"""Переносит записи из одной категории в другую (планшеты, ПК и т.п., ошибочно попавшие в телефоны) или удаляет дубль.
python tools/site/move_category.py FROM TO ID[,ID...] [--write]     (TO = "-" — удалить: такая же модель уже есть в другой категории)
Строка c/<TO>.txt собирается заново: первые 8 полей как в исходной, числовые поля — по именам из nums целевой категории.
Журнал: data/seed/move_category_log.json"""
import base64, gzip, json, sys, collections, os
D = "web/prototype/v5/data"
def L(p): return json.loads(gzip.decompress(base64.b64decode(open(f"{D}/{p}").read())))
def S(p, o): open(f"{D}/{p}", "w").write(base64.b64encode(gzip.compress(json.dumps(o, ensure_ascii=False, separators=(",", ":")).encode(), 9)).decode())
src, dst, ids = sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[3].split(",")]
s, meta = L("search.txt"), L("meta.txt"); C = s["cats"]
cs, ds = L(f"c/{src}.txt"), L(f"d/{src}.txt")
if dst != "-": ct, dt = L(f"c/{dst}.txt"), (L(f"d/{dst}.txt") if os.path.exists(f"{D}/d/{dst}.txt") else {})
crow = {r[0]: r for r in cs["rows"]}; log = []
for i in ids:
    sr = next(r for r in s["rows"] if r[0] == i and C[r[1]] == src); r = crow[i]
    if dst == "-":
        s["rows"].remove(sr); log.append([i, sr[3], src, "удалено (дубль в другой категории)"])
    else:
        sr[1] = C.index(dst); vals = dict(zip(cs["nums"], r[8:]))
        ct["rows"].append(r[:8] + [vals.get(k) for k in ct["nums"]])
        if str(i) in ds: dt[str(i)] = ds[str(i)]
        log.append([i, sr[3], src, dst])
    cs["rows"].remove(r); ds.pop(str(i), None)
    print(log[-1])
if "--write" in sys.argv:
    for cat in meta["categories"]:
        rows = [r for r in s["rows"] if C[r[1]] == cat["slug"]]
        if cat["slug"] in (src, dst): cat["models"] = len(rows); cat["ready"] = sum(1 for r in rows if r[5])
    for slug in (src, dst):
        if slug == "-": continue
        rows = [r for r in s["rows"] if C[r[1]] == slug]
        meta["hist"][slug] = sorted([list(x) for x in collections.Counter(r[4] for r in rows).items()])
        if slug in meta.get("topBrands", {}):
            cnt = collections.Counter(s["brands"][r[2]] for r in rows); meta["topBrands"][slug] = [[b, k] for b, k in cnt.most_common(len(meta["topBrands"][slug]))]
    S("search.txt", s); S("meta.txt", meta); S(f"c/{src}.txt", cs); S(f"d/{src}.txt", ds)
    if dst != "-": S(f"c/{dst}.txt", ct); S(f"d/{dst}.txt", dt)
    old = []
    try: old = json.load(open("data/seed/move_category_log.json"))
    except FileNotFoundError: pass
    json.dump(old + log, open("data/seed/move_category_log.json", "w"), ensure_ascii=False, indent=1); print("записано")
