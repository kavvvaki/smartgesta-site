"""Загрузка характеристик из Wikidata (CC0) в claims. Вход: wd_specs.json из ветки wd-specs."""
import json, sys, psycopg
DB = "postgresql://atlas:atlas@localhost:5432/atlas"
T = {"P2109": "power_kw", "P2067": "mass_kg", "P2043": "length_mm", "P2049": "width_mm", "P2048": "height_mm", "P3039": "wheelbase_mm",
     "P2052": "top_speed_kmh", "P2073": "range_km", "P2050": "wingspan_m", "P1092": "units_produced", "P1083": "capacity_people",
     "P516": "engine", "P176": "manufacturer", "P495": "country", "P571": "production_start", "P730": "production_end", "P606": "first_flight"}
DEFS = {  # key: (тип, единица, группа, en, ru, ключевая)
 "power_kw": ("number", "kW", "performance", "Power", "Мощность", True), "top_speed_kmh": ("number", "km/h", "performance", "Top speed", "Максимальная скорость", True),
 "range_km": ("number", "km", "performance", "Range", "Запас хода / дальность", True), "mass_kg": ("number", "kg", "body", "Mass", "Масса", True),
 "length_mm": ("number", "mm", "body", "Length", "Длина", False), "width_mm": ("number", "mm", "body", "Width", "Ширина", False),
 "height_mm": ("number", "mm", "body", "Height", "Высота", False), "wheelbase_mm": ("number", "mm", "body", "Wheelbase", "Колёсная база", False),
 "wingspan_m": ("number", "m", "body", "Wingspan", "Размах крыла", True), "capacity_people": ("integer", None, "general", "Capacity", "Вместимость, человек", True),
 "units_produced": ("integer", None, "general", "Units produced", "Выпущено экземпляров", False), "engine": ("text", None, "performance", "Engine", "Двигатель", True),
 "manufacturer": ("text", None, "general", "Manufacturer", "Производитель", False), "country": ("text", None, "general", "Country of origin", "Страна", False),
 "production_start": ("date", None, "general", "Production start", "Начало выпуска", False), "production_end": ("date", None, "general", "Production end", "Конец выпуска", False),
 "first_flight": ("date", None, "general", "First flight", "Первый полёт", True)}
UNIT = {"kilowatt": ("kW", 1), "watt": ("kW", .001), "horsepower": ("kW", .7457), "metric horsepower": ("kW", .7355), "megawatt": ("kW", 1000),
        "kilogram": ("kg", 1), "tonne": ("kg", 1000), "gram": ("kg", .001), "pound": ("kg", .4536), "short ton": ("kg", 907.18), "long ton": ("kg", 1016.05),
        "millimetre": ("mm", 1), "centimetre": ("mm", 10), "metre": ("mm", 1000), "inch": ("mm", 25.4), "foot": ("mm", 304.8),
        "kilometre per hour": ("km/h", 1), "mile per hour": ("km/h", 1.609344), "knot": ("km/h", 1.852), "metre per second": ("km/h", 3.6), "Mach number": ("km/h", 1225),
        "kilometre": ("km", 1), "mile": ("km", 1.609344), "nautical mile": ("km", 1.852)}

def conv(key, amount, unit_label):
    if key in ("units_produced", "capacity_people"): return round(amount)
    u = UNIT.get(unit_label)
    if not u: return None
    v = amount * u[1]
    if key == "wingspan_m": v = v / 1000
    return round(v, 2 if key == "wingspan_m" else 1)

def main(path):
    d = json.load(open(path)); L = d["labels"]; db = psycopg.connect(DB); cur = db.cursor()
    cur.execute("insert into source(code,name,url,kind,license_code,trust) values('wikidata','Wikidata','https://www.wikidata.org','api','CC0','C') on conflict (code) do nothing")
    src = cur.execute("select id from source where code='wikidata'").fetchone()[0]
    cats = dict(cur.execute("select m.id, m.category_id from model m where m.id = any(%s)", ([int(k) for k in d["models"]],)).fetchall())
    specid = {}
    def sid(cat, key):
        if (cat, key) in specid: return specid[(cat, key)]
        t, u, g, en, ru, k = DEFS[key]
        cur.execute("""insert into spec_def(category_id,key,value_type,unit,name_en,name_ru,grp,is_key) values(%s,%s,%s,%s,%s,%s,%s,%s)
                       on conflict (category_id,key) do update set name_ru=excluded.name_ru returning id""", (cat, key, t, u, en, ru, g, k))
        specid[(cat, key)] = cur.fetchone()[0]; return specid[(cat, key)]
    n = 0
    for mid, v in d["models"].items():
        mid = int(mid); cat = cats.get(mid)
        if not cat: continue
        for p, vals in v["props"].items():
            key = T.get(p)
            if not key: continue
            val = None
            if DEFS[key][0] in ("number", "integer"):
                for amount, unit in vals:
                    val = conv(key, amount, L.get(unit, ["", ""])[0] if unit != "1" else "")
                    if val: break
            elif DEFS[key][0] == "date":
                val = vals[0] if vals[0][:4] != "0000" else None
                if val and val.endswith("-00-00"): val = val[:4] + "-01-01"
                elif val and val.endswith("-00"): val = val[:7] + "-01"
            else:
                names = [L.get(q, ["", ""])[1] or L.get(q, ["", ""])[0] for q in vals]
                val = ", ".join(x for x in names if x) or None
            if val in (None, "", 0): continue
            cur.execute("""insert into claim(model_id,spec_id,value,raw_value,source_id,source_url,license_code,trust)
                           values(%s,%s,%s,%s,%s,%s,'CC0','C') on conflict do nothing""",
                        (mid, sid(cat, key), json.dumps(val, ensure_ascii=False), str(vals)[:200], src, f"https://www.wikidata.org/wiki/{v['qid']}"))
            n += 1
        if v["props"].get("P571") or v["props"].get("P606"):
            y = (v["props"].get("P571") or v["props"].get("P606"))[0][:4]
            if y.isdigit() and 1800 <= int(y) <= 2100: cur.execute("update model set year_start=coalesce(year_start,%s) where id=%s", (int(y), mid))
    db.commit(); print("claims", n)

if __name__ == "__main__":
    main(sys.argv[1])
