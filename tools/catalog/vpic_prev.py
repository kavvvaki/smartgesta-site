"""Какие модели из vpic.json уже продавались ДО MIN_YEAR (2018–2019): их не считаем «вышедшими с 2020»."""
import json, sys, os, requests, time
from concurrent.futures import ThreadPoolExecutor
API = "https://vpic.nhtsa.dot.gov/api/vehicles"; S = requests.Session(); S.headers["User-Agent"] = "SmartgestaCatalog/0.1"
d = json.load(open(sys.argv[1])); MIN_YEAR = int(os.environ.get("MIN_YEAR", "2020"))
def get(path):
    for i in range(5):
        try:
            r = S.get(f"{API}/{path}", params={"format": "json"}, timeout=60)
            if r.status_code == 200: return r.json().get("Results", [])
        except Exception: pass
        time.sleep(3 + 5 * i)
    return None
makes = sorted({(i["type"], i["make_id"]) for i in d["items"]})
tasks = [(t, m, y) for t, m in makes for y in (MIN_YEAR - 2, MIN_YEAR - 1)]
prev = set()
with ThreadPoolExecutor(8) as ex:
    for (t, m, y), res in zip(tasks, ex.map(lambda a: get(f"GetModelsForMakeIdYear/makeId/{a[1]}/modelyear/{a[2]}/vehicletype/{a[0]}"), tasks)):
        for r in res or []: prev.add(f"{t}|{m}|{r.get('Model_ID')}")
d["prev"] = sorted(prev); json.dump(d, open(sys.argv[1], "w"), ensure_ascii=False)
print("моделей, продававшихся до", MIN_YEAR, ":", len(prev))
