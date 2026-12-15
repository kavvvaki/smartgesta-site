"""Google Pixel: каталог телефонов с 2020 года = 28 моделей (Google Store / blog.google).
Переименования к официальным названиям, добавление Pixel 11 и Pixel 11 Pro Fold (Made by Google, 12.08.2026, в продаже 20.08.2026),
удаление дублей Pixel Fold / Pixel 9 Pro Fold из категории «Планшеты» (это телефоны). Журнал: data/seed/google_catalog_overrides.json"""
import base64, gzip, json, os
SITE = "web/prototype/v5/data"
L = lambda f: json.loads(gzip.decompress(base64.b64decode(open(f).read().strip())))
S = lambda f, o: open(f, "w").write(base64.b64encode(gzip.compress(json.dumps(o, separators=(",", ":"), ensure_ascii=False).encode(), 9)).decode())
c, s, t = L(f"{SITE}/c/phones.txt"), L(f"{SITE}/search.txt"), L(f"{SITE}/c/tablets.txt")
rel, meta = L(f"{SITE}/rel.txt"), L(f"{SITE}/meta.txt")
log = {"renamed": {}, "added": {}, "removed_dupes": {}}
REN = {21162: "Pixel 4a 5G", 21202: "Pixel 9a", 21193: "Pixel 8a"}
for rows, ni in ((c["rows"], 2), (s["rows"], 3)):
    for r in rows:
        if r[0] in REN: log["renamed"][str(r[0])] = [r[ni], REN[r[0]]]; r[ni] = REN[r[0]]
ADD = {268537: "Pixel 11", 268538: "Pixel 11 Pro Fold"}
have = {r[0] for r in c["rows"]}
for i, n in ADD.items():
    if i in have: continue
    c["rows"].append([i, 512, n, 2026, 0, None, None, "Android"] + [None] * 12)
    s["rows"].append([i, 17, 512, n, 2026, 0]); rel[str(i)] = 202608; log["added"][str(i)] = n
for i in (45821, 45823):
    n = [r for r in t["rows"] if r[0] == i]
    if n: log["removed_dupes"][str(i)] = n[0][2]
    t["rows"] = [r for r in t["rows"] if r[0] != i]; s["rows"] = [r for r in s["rows"] if r[0] != i]
for cat in meta["categories"]:
    if cat["slug"] == "phones": cat["models"] += len(log["added"])
    if cat["slug"] == "tablets": cat["models"] -= len(log["removed_dupes"]); cat["ready"] -= len(log["removed_dupes"])
S(f"{SITE}/c/phones.txt", c); S(f"{SITE}/search.txt", s); S(f"{SITE}/c/tablets.txt", t); S(f"{SITE}/rel.txt", rel); S(f"{SITE}/meta.txt", meta)
json.dump(log, open("data/seed/google_catalog_overrides.json", "w"), ensure_ascii=False, indent=1); print(log)
