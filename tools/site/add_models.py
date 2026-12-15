"""Добавить подтверждённые модели в каталог телефонов: JSON [{brand, name, ym:'ГГГГ-ММ', src:URL, note}].
Только дата выхода из источника (остальное — потом из характеристик); без даты из источника модель не добавляется.
python tools/site/add_models.py FILE.json [--write]"""
import base64, gzip, json, sys
D = "web/prototype/v5/data"
def L(p): return json.loads(gzip.decompress(base64.b64decode(open(f"{D}/{p}").read())))
def S(p, o): open(f"{D}/{p}", "w").write(base64.b64encode(gzip.compress(json.dumps(o, ensure_ascii=False, separators=(",", ":")).encode(), 9)).decode())
c, s, d, rel, meta = L("c/phones.txt"), L("search.txt"), L("d/phones.txt"), L("rel.txt"), L("meta.txt")
B = s["brands"]; PH = s["cats"].index("phones"); add = json.load(open(sys.argv[1]))
have = {(B[r[2]], r[3].lower()) for r in s["rows"] if r[1] == PH}
nid = max(r[0] for r in s["rows"]) + 1; tmpl_len = len(c["rows"][0]); log = []
for m in add:
    if not m.get("ym") or not m.get("src"): print("пропуск без источника", m); continue
    if (m["brand"], m["name"].lower()) in have: print("уже есть", m["name"]); continue
    b = B.index(m["brand"]); y = int(m["ym"][:4]); i = nid; nid += 1
    row = [i, b, m["name"], y, 0] + [None] * (tmpl_len - 5); row[7] = "Android"; c["rows"].append(row)
    s["rows"].append([i, PH, b, m["name"], y, 0])
    d[str(i)] = {"s": {"release_date": [m["ym"], 1, 1]}, "src": ["wikipedia" if "wikipedia" in m["src"] else m["src"]], "lic": ["CC BY-SA 4.0" if "wikipedia" in m["src"] else "факт"], "tr": "B", "v": [], "nv": 0, "life": None}
    if len(m["ym"]) == 7: rel[str(i)] = y * 100 + int(m["ym"][5:7])
    log.append({**m, "id": i}); print("добавлено", i, m["brand"], m["name"], m["ym"])
if "--write" in sys.argv and log:
    rows = [r for r in s["rows"] if r[1] == PH]
    for cat in meta["categories"]:
        if cat["slug"] == "phones": cat["models"] = len(rows)
    meta["totals"]["models"] = len(s["rows"])
    for p, o in (("c/phones.txt", c), ("search.txt", s), ("d/phones.txt", d), ("rel.txt", rel), ("meta.txt", meta)): S(p, o)
    try: old = json.load(open("data/seed/added_models.json"))
    except FileNotFoundError: old = []
    json.dump(old + log, open("data/seed/added_models.json", "w"), ensure_ascii=False, indent=1); print("записано", len(log))
