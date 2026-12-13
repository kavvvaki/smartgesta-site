"""Характеристики из Wikidata (CC0) для моделей, найденных сборщиком фото.
Вход: файлы media.json (ветки media2-*), выход: out/wd_specs.json {model_id: {qid, props:{P: [[amount, unitLabel] | label | date]}}}
"""
import json, sys, glob, time, requests
UA = {"User-Agent": "SmartgestaBot/0.1 (https://github.com/soavtorapp-art/smartgesta) requests"}
WD = "https://www.wikidata.org/w/api.php"
QP = ["P2109", "P2067", "P2043", "P2049", "P2048", "P2052", "P2073", "P2050", "P1092", "P3039", "P1083", "P2230", "P4140", "P2101"]
IP = ["P516", "P176", "P495", "P1269"]
DP = ["P571", "P606", "P730", "P577", "P729"]
S = requests.Session(); S.headers.update(UA)
def get(params):
    for i in range(5):
        try:
            r = S.get(WD, params=params, timeout=40)
            if r.status_code == 200: return r.json()
        except Exception: pass
        time.sleep(2 + 3 * i)
    return {}
src = {}
import os
if os.path.exists("tools/catalog/qids.json"): src.update(json.load(open("tools/catalog/qids.json")))
for f in glob.glob(sys.argv[1] + "/*/media.json"):
    for k, v in json.load(open(f)).items(): src[k] = v["qid"]
qids = sorted(set(src.values())); ent = {}
for i in range(0, len(qids), 50):
    d = get(dict(action="wbgetentities", ids="|".join(qids[i:i + 50]), props="claims", format="json"))
    ent.update(d.get("entities", {}))
    if i % 5000 == 0: print("entities", i, flush=True)
labels_needed = set(); out = {}
for mid, q in src.items():
    c = ent.get(q, {}).get("claims", {}); props = {}
    for p in QP:
        vals = []
        for x in c.get(p, []):
            dv = x.get("mainsnak", {}).get("datavalue", {}).get("value")
            if isinstance(dv, dict) and "amount" in dv:
                u = dv.get("unit", "1").rsplit("/", 1)[-1]; labels_needed.add(u); vals.append([float(dv["amount"]), u])
        if vals: props[p] = vals[:3]
    for p in IP:
        vals = [x["mainsnak"]["datavalue"]["value"]["id"] for x in c.get(p, []) if x.get("mainsnak", {}).get("datavalue")]
        if vals: props[p] = vals[:4]; labels_needed.update(vals[:4])
    for p in DP:
        vals = [x["mainsnak"]["datavalue"]["value"]["time"][1:11] for x in c.get(p, []) if x.get("mainsnak", {}).get("datavalue")]
        if vals: props[p] = vals[:2]
    if props: out[mid] = dict(qid=q, props=props)
labels = {}
lst = sorted(l for l in labels_needed if l.startswith("Q"))
for i in range(0, len(lst), 50):
    d = get(dict(action="wbgetentities", ids="|".join(lst[i:i + 50]), props="labels", languages="en|ru", format="json"))
    for k, v in d.get("entities", {}).items():
        lb = v.get("labels", {}); labels[k] = [lb.get("en", {}).get("value", ""), lb.get("ru", {}).get("value", "")]
json.dump(dict(models=out, labels=labels), open("out/wd_specs.json", "w"), ensure_ascii=False)
print("models with props", len(out), "labels", len(labels))
