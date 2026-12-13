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
for t in TYPES:
    makes = get(f"GetMakesForVehicleType/{t}") or []
    print(t, "марок:", len(makes), flush=True)
    for m in makes:
        mid, mk = m.get("MakeId"), (m.get("MakeName") or "").strip()
        for y in range(MIN_YEAR, MAX_YEAR + 1):
            res = get(f"GetModelsForMakeIdYear/makeId/{mid}/modelyear/{y}/vehicletype/{t}")
            for r in res or []:
                k = (t, mid, r.get("Model_ID"))
                if k in seen: continue
                seen.add(k)
                items.append(dict(type=t, make=mk, make_id=mid, model=(r.get("Model_Name") or "").strip(), model_id=r.get("Model_ID"), year=y))
            time.sleep(0.15)
    json.dump({"items": items}, open(out, "w"), ensure_ascii=False)
print("моделей:", len(items))
