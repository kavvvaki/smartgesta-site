"""EPA / DOE Fuel Economy (fueleconomy.gov, общественное достояние США): легковые модели с 2020 года.
Вход: vehicles.csv или vehicles.csv.zip с https://www.fueleconomy.gov/feg/epadata/vehicles.csv.zip
Модель = марка + baseModel; модификации = полные названия EPA. Год = минимальный модельный год EPA (с источником).
Характеристики: тип топлива, привод, коробка, двигатель/мотор, класс, запас хода EV, расход (л/100 км), CO2 (г/км).
Правила: ничего не выдумываем; пустое = пусто; каждое значение — claim с источником и URL записи EPA.
Запуск: python -m atlas.importers.epa путь/к/vehicles.csv[.zip]  (DRY=1 — без записи)."""
import csv, io, json, os, re, sys, zipfile, collections, psycopg
from atlas.normalize import slugify
from atlas.importers.wd_catalog import norm, bkey

DB = "postgresql://atlas:atlas@localhost:5432/atlas"
MIN_YEAR = int(os.environ.get("MIN_YEAR", "2020"))
URL = "https://www.fueleconomy.gov/feg/PowerSearch.do?action=noform&path=1&year1={y}&year2={y}&make={mk}&baseModel={bm}"
REC = "https://www.fueleconomy.gov/feg/noframes/{id}.shtml"
NEW_SPECS = [  # key, value_type, unit, name_en, name_ru, grp
    ("fuel_type", "text", None, "Fuel type", "Тип топлива", "powertrain"),
    ("drive", "text", None, "Drive", "Привод", "powertrain"),
    ("transmission", "text", None, "Transmission", "Коробка передач", "powertrain"),
    ("vehicle_class", "text", None, "Vehicle class (EPA)", "Класс (EPA)", "body"),
    ("consumption_l100km", "number", "l/100 km", "Combined consumption", "Расход, смешанный цикл", "powertrain"),
    ("co2_gkm", "number", "g/km", "CO2 emissions", "Выбросы CO2", "powertrain"),
    ("electric_range_km", "number", "km", "Electric range", "Запас хода на электричестве", "powertrain"),
]
TRUCK = re.compile(r"pickup|van|special purpose", re.I)

def rows(path):
    if path.endswith(".zip"):
        z = zipfile.ZipFile(path); name = [n for n in z.namelist() if n.endswith(".csv")][0]
        yield from csv.DictReader(io.TextIOWrapper(z.open(name), encoding="utf-8", errors="replace"))
    else:
        yield from csv.DictReader(open(path, encoding="utf-8", errors="replace"))

def num(x):
    try: v = float(x); return v if v > 0 else None
    except Exception: return None

def main(path):
    groups = collections.defaultdict(list)
    for r in rows(path):
        y = int(r.get("year") or 0)
        if y < MIN_YEAR: continue
        bm = (r.get("baseModel") or r.get("model") or "").strip()
        if not bm or not r.get("make"): continue
        groups[(r["make"].strip(), bm)].append(r)
    print("групп марка+модель с", MIN_YEAR, ":", len(groups))

    db = psycopg.connect(DB); cur = db.cursor()
    cur.execute("insert into source(code,name,url,kind,license_code,trust) values('epa','U.S. EPA / DOE Fuel Economy','https://www.fueleconomy.gov','dataset','US-PD','B') on conflict (code) do nothing")
    src = cur.execute("select id from source where code='epa'").fetchone()[0]
    cat_id = dict(cur.execute("select slug,id from category").fetchall())
    spec = {}
    for cat in ("cars", "vans"):
        cid = cat_id[cat]
        for key, vt, unit, en, ru, grp in NEW_SPECS:
            cur.execute("""insert into spec_def(category_id,key,value_type,unit,name_en,name_ru,grp,is_key) select %s,%s,%s,%s,%s,%s,%s,false
                           where not exists(select 1 from spec_def where category_id=%s and key=%s)""", (cid, key, vt, unit, en, ru, grp, cid, key))
        spec[cat] = dict(cur.execute("select key,id from spec_def where category_id=%s", (cid,)).fetchall())

    by_name = {}
    for bid, name in cur.execute("select id,name from brand").fetchall(): by_name.setdefault(norm(name), bid); by_name.setdefault(bkey(name), bid)
    for bid, alias in cur.execute("select brand_id,alias from brand_alias").fetchall(): by_name.setdefault(norm(alias), bid)
    slugs = {r[0] for r in cur.execute("select slug from brand").fetchall()}
    mods = {}
    for mid, c, b, name in cur.execute("select id,category_id,brand_id,name from model where status not in ('merged','rejected')").fetchall():
        mods.setdefault((c, b, norm(name)), mid)
    mslugs = {(r[0], r[1], r[2]) for r in cur.execute("select category_id,brand_id,slug from model").fetchall()}
    stats = collections.Counter()

    def brand(make):
        for k in (norm(make), bkey(make)):
            if k in by_name: return by_name[k]
        slug = slugify(make); base = slug; i = 2
        while slug in slugs: slug = f"{base}-{i}"; i += 1
        slugs.add(slug); stats["new_brands"] += 1
        bid = cur.execute("insert into brand(slug,name) values(%s,%s) returning id", (slug, make)).fetchone()[0]
        by_name[norm(make)] = bid; return bid

    def claim(mid, cat, key, val, raw, url):
        sid = spec[cat].get(key)
        if sid is None or val in (None, ""): return
        cur.execute("""insert into claim(model_id,spec_id,value,raw_value,source_id,source_url,license_code,trust,check_status)
                       select %s,%s,%s,%s,%s,%s,'US-PD','B','ok'
                       where not exists(select 1 from claim where model_id=%s and spec_id=%s and source_id=%s and superseded_by is null)""",
                    (mid, sid, json.dumps(val), str(raw), src, url, mid, sid, src))
        stats["claims"] += cur.rowcount

    for (make, bm), rs in groups.items():
        cat = "vans" if all(TRUCK.search(r.get("VClass", "")) and "van" in r.get("VClass", "").lower() for r in rs) else "cars"
        c = cat_id[cat]; b = brand(make)
        y0 = min(int(r["year"]) for r in rs)
        key = (c, b, norm(bm)); mid = mods.get(key)
        if mid:
            cur.execute("update model set year_start=least(coalesce(year_start,%s),%s) where id=%s", (y0, y0, mid)); stats["linked"] += 1
        else:
            slug = slugify(bm) or "model"; base = slug; i = 2
            while (c, b, slug) in mslugs: slug = f"{base}-{i}"; i += 1
            mslugs.add((c, b, slug))
            mid = cur.execute("insert into model(category_id,brand_id,slug,name,year_start,status) values(%s,%s,%s,%s,%s,'candidate') returning id",
                              (c, b, slug, bm, y0)).fetchone()[0]
            mods[key] = mid; stats["added"] += 1
        first = min(rs, key=lambda r: (int(r["year"]), r.get("model", "")))
        url = REC.format(id=first.get("id"))
        cur.execute("""insert into model_source(model_id,source_id,external_key,source_url,source_verified) values(%s,%s,%s,%s,true)
                       on conflict (source_id,external_key) do nothing""", (mid, src, f"{make}|{bm}", url))
        # модификации: полные названия EPA (по годам)
        for vname in sorted({r["model"].strip() for r in rs if r.get("model")}):
            vs = slugify(vname) or "v"
            cur.execute("""insert into variant(model_id,slug,name,market) select %s,%s,%s,'us'
                           where not exists(select 1 from variant where model_id=%s and slug=%s)""", (mid, vs, vname, mid, vs))
        # характеристики базовой (первой) конфигурации
        ev = (first.get("atvType") or "").strip() == "EV"
        claim(mid, cat, "manufacturer", make, make, url)
        claim(mid, cat, "markets", ["us"], "US EPA", url)
        claim(mid, cat, "production_start", f"{y0}", y0, url)
        claim(mid, cat, "fuel_type", first.get("fuelType1") or first.get("fuelType"), first.get("fuelType"), url)
        claim(mid, cat, "drive", first.get("drive"), first.get("drive"), url)
        claim(mid, cat, "transmission", first.get("trany"), first.get("trany"), url)
        claim(mid, cat, "vehicle_class", first.get("VClass"), first.get("VClass"), url)
        if ev:
            claim(mid, cat, "engine", (first.get("evMotor") or "").strip() or None, first.get("evMotor"), url)
            r_mi = num(first.get("range"))
            if r_mi: claim(mid, cat, "electric_range_km", round(r_mi * 1.609344), r_mi, url)
        else:
            d, cy = num(first.get("displ")), num(first.get("cylinders"))
            if d: claim(mid, cat, "engine", f"{d:.1f} L" + (f", {int(cy)} cyl." if cy else ""), f"{d} {cy}", url)
            mpg = num(first.get("comb08"))
            if mpg: claim(mid, cat, "consumption_l100km", round(235.215 / mpg, 1), mpg, url)
            g = num(first.get("co2TailpipeGpm"))
            if g: claim(mid, cat, "co2_gkm", round(g / 1.609344), g, url)
    cur.execute("insert into audit_log(actor,action,entity,entity_id,new) values('importer','epa','import',0,%s)", (json.dumps(stats),))
    (db.rollback if os.environ.get("DRY") else db.commit)()
    print(dict(stats))

if __name__ == "__main__":
    main(sys.argv[1])
