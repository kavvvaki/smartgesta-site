"""NHTSA vPIC (общественное достояние США): марки и модели по модельным годам с MIN_YEAR.
Выход: out/vpic.json {items:[{type,make,make_id,model,model_id,year}]}
Типы: мотоциклы, грузовики, автобусы, легковые, MPV. Запуск: python tools/catalog/vpic.py [out/vpic.json]"""
import json, os, sys, time, requests
API = "https://vpic.nhtsa.dot.gov/api/vehicles"
TYPES = ["Motorcycle", "Truck", "Bus", "Passenger Car", "Multipurpose Passenger Vehicle (MPV)"]
MIN_YEAR = int(os.environ.get("MIN_YEAR", "2020")); MAX_YEAR = int(os.environ.get("MAX_YEAR", "2027"))
S = requests.Session(); S.headers["User-Agent"] = "SmartgestaCatalog/0.1"
def get(path):
    for i in range(6):
        try:
            r = S.get(f"{API}/{path}", params={"format": "json"}, timeout=60)
            if r.status_code == 200: return r.json().get("Results", [])
        except Exception: pass
        time.sleep(3 + 5 * i)
    return None
out = sys.argv[1] if len(sys.argv) > 1 else "out/vpic.json"
os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
items, seen = [], set()
from concurrent.futures import ThreadPoolExecutor
def job(args):
    t, mid, mk, y = args
    return t, mid, mk, y, get(f"GetModelsForMakeIdYear/makeId/{mid}/modelyear/{y}/vehicletype/{t}")
for t in TYPES:
    makes = get(f"GetMakesForVehicleType/{t}") or []
    print(t, "марок:", len(makes), flush=True)
    tasks = [(t, m.get("MakeId"), (m.get("MakeName") or "").strip(), y) for m in makes for y in range(MIN_YEAR, MAX_YEAR + 1)]
    with ThreadPoolExecutor(int(os.environ.get("THREADS", "8"))) as ex:
        for n, (t_, mid, mk, y, res) in enumerate(ex.map(job, tasks)):
            for r in res or []:
                k = (t_, mid, r.get("Model_ID"))
                if k in seen: continue
                seen.add(k)
                items.append(dict(type=t_, make=mk, make_id=mid, model=(r.get("Model_Name") or "").strip(), model_id=r.get("Model_ID"), year=y))
            if n % 2000 == 0: print(t, n, len(tasks), len(items), flush=True)
    json.dump({"items": items}, open(out, "w"), ensure_ascii=False)
print("моделей:", len(items))
