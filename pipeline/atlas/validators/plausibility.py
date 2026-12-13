"""Проверка правдоподобия значений по категориям: выход за физические пределы → check_status='suspect' (в очередь проверки).
Значения не удаляются (правило 3). Запуск: python -m atlas.validators.plausibility"""
import psycopg, json
DB = "postgresql://atlas:atlas@localhost:5432/atlas"
R = {
 "mass_kg": {"cars": (300, 6000), "motorcycles": (40, 600), "mopeds-scooters": (20, 300), "trucks": (1000, 80000), "buses": (1500, 40000), "vans": (800, 7000),
             "aircraft": (100, 700000), "helicopters": (200, 60000), "drones": (0.05, 15000), "ships": (500, 300000000), "boats-yachts": (100, 20000000), "rail": (3000, 1000000), "tractors": (500, 40000)},
 "length_mm": {"cars": (2000, 7500), "motorcycles": (1200, 3600), "trucks": (3500, 30000), "buses": (5000, 26000), "aircraft": (2500, 90000), "helicopters": (3000, 45000),
               "ships": (5000, 500000), "boats-yachts": (2000, 200000), "rail": (4000, 500000)},
 "width_mm": {"cars": (1200, 2700), "motorcycles": (500, 1400), "aircraft": (2000, 120000)},
 "height_mm": {"cars": (900, 2600), "motorcycles": (700, 1700)},
 "wheelbase_mm": {"cars": (1500, 4500)},
 "top_speed_kmh": {"cars": (30, 520), "motorcycles": (25, 450), "trucks": (40, 250), "buses": (40, 220), "aircraft": (40, 4000), "helicopters": (60, 500), "ships": (5, 130), "rail": (20, 650)},
 "power_kw": {"cars": (3, 1500), "motorcycles": (1, 300), "aircraft": (10, 200000)},
 "wingspan_m": {"aircraft": (3, 120), "helicopters": (2, 40)},
}
def main():
    db = psycopg.connect(DB); cur = db.cursor(); n = 0
    for key, cats in R.items():
        for cat, (lo, hi) in cats.items():
            cur.execute("""update claim cl set check_status='suspect' from spec_def sd, model m, category c
                where sd.id=cl.spec_id and sd.key=%s and m.id=cl.model_id and c.id=m.category_id and c.slug=%s and cl.check_status='ok'
                and jsonb_typeof(cl.value)='number' and ((cl.value::text)::numeric < %s or (cl.value::text)::numeric > %s)""", (key, cat, lo, hi))
            n += cur.rowcount
    cur.execute("insert into audit_log(actor,action,entity,entity_id,new) values('validator','plausibility','claim',0,%s)", (json.dumps({"suspect": n}),))
    db.commit(); print("в очередь проверки:", n)
if __name__ == "__main__": main()
