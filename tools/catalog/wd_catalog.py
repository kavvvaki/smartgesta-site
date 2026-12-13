"""Каталог моделей из Wikidata (CC0): все модели по классам техники с производителем и годом.
Выход: out/wd_catalog.json {classes:{label:{qid,count,cat}}, items:{qid:{cat,en,ru,mfr,year}}, makers:{qid:{en,ru}}}
Запуск в GitHub Actions (из чата Wikidata недоступна)."""
import json, time, sys, requests
UA = {"User-Agent": "SmartgestaBot/0.1 (https://github.com/soavtorapp-art/smartgesta) requests"}
SP = "https://query.wikidata.org/sparql"; WD = "https://www.wikidata.org/w/api.php"
S = requests.Session(); S.headers.update(UA)
CLASSES = {  # английская метка класса Wikidata -> наша категория
 "automobile model": "cars", "motorcycle model": "motorcycles", "scooter model": "mopeds-scooters",
 "truck model": "trucks", "bus model": "buses", "van model": "vans", "tractor model": "tractors",
 "locomotive class": "rail", "multiple unit class": "rail", "tram model": "rail",
 "aircraft model": "aircraft", "aircraft family": "aircraft", "helicopter model": "helicopters",
 "aircraft engine model": "aircraft-engines", "unmanned aerial vehicle model": "drones",
 "ship class": "ships", "car model": "cars", "automobile model": "cars", "sports car model": "cars", "yacht model": "boats-yachts", "boat model": "boats-yachts",
 "smartphone model": "phones", "mobile phone model": "phones", "tablet computer model": "tablets",
 "laptop model": "laptops", "smartwatch model": "smartwatches", "camera model": "cameras",
 "digital camera model": "cameras", "graphics card model": "gpus", "microprocessor model": "cpus",
 "system on a chip model": "mobile-chips", "excavator model": "excavators", "television model": "tvs",
 "headphones model": "headphones", "e-book reader model": "e-readers",
}
def sparql(q):
    for i in range(6):
        try:
            r = S.get(SP, params={"query": q, "format": "json"}, timeout=90)
            if r.status_code == 200: return r.json()["results"]["bindings"]
            print("sparql", r.status_code, flush=True)
        except Exception as e: print("sparql err", e, flush=True)
        time.sleep(5 + 10 * i)
    return []
def get(params):
    for i in range(5):
        try:
            r = S.get(WD, params=params, timeout=40)
            if r.status_code == 200: return r.json()
        except Exception: pass
        time.sleep(2 + 3 * i)
    return {}
qid = lambda u: u.rsplit("/", 1)[-1]
vals = " ".join(f'"{l}"@en' for l in CLASSES)
rows = sparql(f"SELECT ?c ?l (COUNT(?i) AS ?n) WHERE {{ VALUES ?l {{ {vals} }} ?c rdfs:label ?l . OPTIONAL {{ ?i wdt:P31 ?c }} }} GROUP BY ?c ?l")
best = {}
for r in rows:
    l, c, n = r["l"]["value"], qid(r["c"]["value"]), int(r["n"]["value"])
    if n and (l not in best or n > best[l][1]): best[l] = (c, n)
classes = {l: dict(qid=c, count=n, cat=CLASSES[l]) for l, (c, n) in best.items()}
for q, cat in {"Q3231690": "cars", "Q59773381": "cars", "Q15057021": "aircraft-engines", "Q29048322": "cars"}.items():
    if not any(v["qid"] == q for v in classes.values()):
        n = sparql(f"SELECT (COUNT(?i) AS ?n) WHERE {{ ?i wdt:P31 wd:{q} }}")
        cnt = int(n[0]["n"]["value"]) if n else 0
        if cnt: classes["qid:" + q] = dict(qid=q, count=cnt, cat=cat)
for l, v in sorted(classes.items(), key=lambda x: -x[1]["count"]): print(f"{v['count']:7d}  {v['qid']:12s} {l} -> {v['cat']}", flush=True)
items = {}
for l, v in classes.items():
    res = sparql(f"""SELECT ?i (SAMPLE(?m) AS ?mfr) (MIN(YEAR(?d)) AS ?y) WHERE {{ ?i wdt:P31 wd:{v['qid']} .
      OPTIONAL {{ ?i wdt:P176|wdt:P1716 ?m }} OPTIONAL {{ ?i wdt:P571|wdt:P729|wdt:P577|wdt:P606 ?d }} }} GROUP BY ?i""")
    for r in res:
        q = qid(r["i"]["value"])
        if q in items: continue
        items[q] = dict(cat=v["cat"], cls=l, mfr=qid(r["mfr"]["value"]) if "mfr" in r else None,
                        year=int(float(r["y"]["value"])) if "y" in r else None)
    print(l, len(res), flush=True)
def labels(ids, dst):
    ids = sorted(ids)
    for i in range(0, len(ids), 50):
        d = get(dict(action="wbgetentities", ids="|".join(ids[i:i + 50]), props="labels|aliases", languages="en|ru", format="json"))
        for k, e in d.get("entities", {}).items():
            lb = e.get("labels", {}); al = e.get("aliases", {})
            dst[k] = dict(en=lb.get("en", {}).get("value", ""), ru=lb.get("ru", {}).get("value", ""),
                          aka=[a["value"] for a in al.get("en", [])][:5])
lab = {}; labels(items, lab)
makers = {}; labels({v["mfr"] for v in items.values() if v["mfr"]}, makers)
for q, v in items.items(): v.update(lab.get(q, {}))
json.dump(dict(classes=classes, items=items, makers=makers), open("out/wd_catalog.json", "w"), ensure_ascii=False)
print("items", len(items), "makers", len(makers))
