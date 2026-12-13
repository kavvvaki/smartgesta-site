"""Wikidata (CC0): модели техники с датой (ввод/первый полёт/выпуск/создание) ≥ MIN_YEAR. Только SPARQL, метки через label service.
Выход в формате wd_catalog.json (classes, items, makers) — импорт тем же atlas.importers.wd_catalog."""
import json, os, sys, time, requests
SP = "https://query.wikidata.org/sparql"
S = requests.Session(); S.headers["User-Agent"] = "SmartgestaCatalog/0.1 (tech encyclopedia)"
MIN_YEAR = int(os.environ.get("MIN_YEAR", "2020"))
src = json.load(open(sys.argv[1]))["classes"]          # классы из прошлого полного сбора (qid -> категория)
out = sys.argv[2] if len(sys.argv) > 2 else "out/wd_2020.json"
def sparql(q):
    for i in range(6):
        try:
            r = S.post(SP, data={"query": q, "format": "json"}, timeout=120)
            if r.status_code == 200: return r.json()["results"]["bindings"]
            print("sparql", r.status_code, flush=True)
        except Exception as e: print("err", e, flush=True)
        time.sleep(10 + 15 * i)
    return []
qid = lambda u: u.rsplit("/", 1)[-1]
items, makers = {}, {}
for label, v in src.items():
    q = f"""SELECT ?i ?iEn ?iRu ?m ?mEn ?mRu (MIN(YEAR(?d)) AS ?y) WHERE {{
      ?i wdt:P31 wd:{v['qid']} . ?i wdt:P571|wdt:P729|wdt:P577|wdt:P606|wdt:P1191|wdt:P5444 ?d .
      OPTIONAL {{ ?i wdt:P176|wdt:P1716 ?m . OPTIONAL {{ ?m rdfs:label ?mEn FILTER(LANG(?mEn)="en") }} OPTIONAL {{ ?m rdfs:label ?mRu FILTER(LANG(?mRu)="ru") }} }}
      OPTIONAL {{ ?i rdfs:label ?iEn FILTER(LANG(?iEn)="en") }} OPTIONAL {{ ?i rdfs:label ?iRu FILTER(LANG(?iRu)="ru") }}
    }} GROUP BY ?i ?iEn ?iRu ?m ?mEn ?mRu HAVING (MIN(YEAR(?d)) >= {MIN_YEAR} && MIN(YEAR(?d)) <= 2030)"""
    res = sparql(q); n = 0
    for r in res:
        i = qid(r["i"]["value"])
        if i in items: continue
        en, ru = r.get("iEn", {}).get("value"), r.get("iRu", {}).get("value")
        if not (en or ru): continue
        m = qid(r["m"]["value"]) if "m" in r else None
        if m: makers.setdefault(m, dict(en=r.get("mEn", {}).get("value", ""), ru=r.get("mRu", {}).get("value", ""), aka=[]))
        items[i] = dict(cat=v["cat"], cls=label, en=en, ru=ru, mfr=m, year=int(float(r["y"]["value"]))); n += 1
    print(f"{label:30s} {v['cat']:16s} {n}", flush=True)
    time.sleep(2)
json.dump(dict(classes=src, items=items, makers=makers), open(out, "w"), ensure_ascii=False)
print("итого", len(items))
