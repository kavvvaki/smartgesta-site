"""Наводит порядок в телефонах Samsung на сайте по достоверному списку (data/seed/samsung_phones_canonical.py):
— дубли одной модели (разные имена, спецверсии, региональные переименования) сливаются в одну карточку, характеристики/фото/видео
  переносятся в неё, лишние карточки убираются;
— несуществующие (слухи) и не телефоны убираются;
— недостающие модели добавляются (только название и дата из источника, остальное заполняется позже);
— у каждой модели точное название, год и месяц выхода (для порядка «сначала новые»).
Журнал изменений: data/seed/samsung_catalog_overrides.json (чтобы повторить при следующей выгрузке из базы).
python tools/site/samsung_catalog_fix.py SITE recon.json"""
import base64, gzip, json, os, sys
sys.path.insert(0, "data/seed")
from samsung_phones_canonical import P

SITE, RECON = sys.argv[1], sys.argv[2]
D = f"{SITE}/data"
def L(p): return json.loads(gzip.decompress(base64.b64decode(open(f"{D}/{p}").read())))
def S(p, o): open(f"{D}/{p}", "w").write(base64.b64encode(gzip.compress(json.dumps(o, ensure_ascii=False, separators=(",", ":")).encode(), 9)).decode())

c, s, d = L("c/phones.txt"), L("search.txt"), L("d/phones.txt")
meta, rel, press, media, vids, prices, feed, m3d = (L(x) for x in ("meta.txt", "rel.txt", "press.txt", "media.txt", "videos.txt", "prices.txt", "feed.txt", "m3d.txt"))
recon = json.load(open(RECON))
BYID = {"37834": "Galaxy A71 5G", "38726": "Galaxy Z Fold Special Edition"}   # ручные поправки сопоставления
for k, v in BYID.items():
    recon[k] = ["ALIAS", v, recon[k][2], recon[k][3]]
canon = {n: (y, src) for n, y, src in P}
groups = {}
drop = {}
for i, (st, cn, name, yr) in recon.items():
    if st == "DROP": drop[i] = cn
    else: groups.setdefault(cn, []).append(i)

def score(i):
    sc = 0
    if i in press: sc += 10000
    if i in media.get("ids", {}): sc += 1000
    if i in m3d or i in vids: sc += 500
    if i in prices: sc += 200
    sc += len(d.get(i, {}).get("s", {}))
    return sc
log = {"date": "2026-12-15", "dropped": {}, "merged": {}, "renamed": {}, "added": {}}
crow = {str(r[0]): r for r in c["rows"]}
srow = {str(r[0]): r for r in s["rows"]}
gone = set()
for cn, ids in groups.items():
    ids.sort(key=lambda i: (-score(i), int(i)))
    prim, rest = ids[0], ids[1:]
    y, src = canon[cn]
    # перенос данных из дублей
    pd = d.setdefault(prim, {"s": {}, "src": [], "lic": [], "tr": "C", "v": [], "nv": 0, "life": None})
    for o in rest:
        od = d.get(o)
        if od:
            for k, v in od.get("s", {}).items(): pd["s"].setdefault(k, v)
            for k in ("src", "lic"):
                for x in od.get(k, []):
                    if x not in pd.setdefault(k, []): pd[k].append(x)
            pd["v"] = list(dict.fromkeys(pd.get("v", []) + od.get("v", []) + [recon[o][2]]))
        for store in (press, media.get("ids", {}), vids, prices, m3d):
            if o in store and prim not in store: store[prim] = store[o]
            store.pop(o, None)
        gone.add(o)
    pd["nv"] = len(pd.get("v", []))
    # название, год, месяц
    old = crow[prim][2]
    crow[prim][2] = srow[prim][3] = cn
    crow[prim][3] = srow[prim][4] = int(y[:4])
    if len(y) == 7: rel[prim] = int(y[:4]) * 100 + int(y[5:])
    else: rel.pop(prim, None)
    if old != cn: log["renamed"][prim] = [old, cn]
    if rest: log["merged"][prim] = [[o, recon[o][2]] for o in rest]
for i, why in drop.items():
    gone.add(i); log["dropped"][i] = [recon[i][2], why]
    for store in (press, media.get("ids", {}), vids, prices, m3d): store.pop(i, None)
# новые модели
nid = max(r[0] for r in s["rows"]) + 1
have = set(groups)
samsung_b = srow["38813"][2]
tmpl = next(iter(crow.values()))
for n, y, src in P:
    if n in have: continue
    i = str(nid); nid += 1
    row = [nid - 1, samsung_b, n, int(y[:4])] + [0] + [None] * (len(tmpl) - 5)
    row[7] = "Android"
    c["rows"].append(row); s["rows"].append([nid - 1, s["cats"].index("phones"), samsung_b, n, int(y[:4]), 0])
    d[i] = {"s": {"release_date": [y, 1, 1]}, "src": ["wikipedia" if src.startswith("W") else "news"], "lic": ["CC BY-SA 4.0" if src.startswith("W") else "факт"],
            "tr": "B", "v": [], "nv": 0, "life": None}
    if len(y) == 7: rel[i] = int(y[:4]) * 100 + int(y[5:])
    log["added"][i] = [n, y, src]
# удаление
c["rows"] = [r for r in c["rows"] if str(r[0]) not in gone]
s["rows"] = [r for r in s["rows"] if str(r[0]) not in gone]
for i in gone: d.pop(i, None); rel.pop(i, None)
feed[:] = [f for f in feed if str(f.get("i")) not in gone]
# итоги в meta
n_ph = sum(1 for r in s["rows"] if r[1] == s["cats"].index("phones"))
for cat in meta["categories"]:
    if cat["slug"] == "phones": cat["models"] = n_ph
meta["topBrands"]["phones"] = [[b, (sum(1 for r in s["rows"] if r[1] == s["cats"].index("phones") and r[2] == samsung_b) if b == "Samsung" else k)] for b, k in meta["topBrands"]["phones"]]
meta["totals"]["models"] = len(s["rows"])
for p, o in (("c/phones.txt", c), ("search.txt", s), ("d/phones.txt", d), ("meta.txt", meta), ("rel.txt", rel), ("press.txt", press), ("media.txt", media),
             ("videos.txt", vids), ("prices.txt", prices), ("feed.txt", feed), ("m3d.txt", m3d)):
    S(p, o)
json.dump(log, open("data/seed/samsung_catalog_overrides.json", "w"), ensure_ascii=False, indent=1)
print("групп", len(groups), "слито", len(gone) - len(drop), "убрано", len(drop), "добавлено", len(log["added"]),
      "итого Samsung", sum(1 for r in s["rows"] if r[1] == s["cats"].index("phones") and r[2] == samsung_b))
