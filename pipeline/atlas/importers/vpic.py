"""Импорт NHTSA vPIC (US-PD): модели с модельным годом ≥ MIN_YEAR. Только название, марка и год (рынок США).
Мусорные марки (прицепы, кузовные ателье) отсекаются: берём марку, если она уже есть в базе или у неё ≥ 3 моделей.
Запуск: python -m atlas.importers.vpic out/vpic.json  (DRY=1 — без записи)."""
import json, os, sys, collections, psycopg
from atlas.normalize import slugify
from atlas.importers.wd_catalog import norm, bkey
DB = "postgresql://atlas:atlas@localhost:5432/atlas"
CAT = {"Motorcycle": "motorcycles", "Truck": "trucks", "Bus": "buses", "Passenger Car": "cars", "Multipurpose Passenger Vehicle (MPV)": "cars"}
def main(path):
    D = json.load(open(path)); prev = set(D.get("prev", []))
    # модель уже продавалась до MIN_YEAR — это не новинка 2020+, пропускаем
    items = [i for i in D["items"] if f"{i['type']}|{i['make_id']}|{i['model_id']}" not in prev]
    per_make = collections.Counter((i["type"], i["make"]) for i in items)
    db = psycopg.connect(DB); cur = db.cursor()
    cur.execute("insert into source(code,name,url,kind,license_code,trust) values('nhtsa-vpic','NHTSA vPIC','https://vpic.nhtsa.dot.gov','api','US-PD','B') on conflict (code) do nothing")
    src = cur.execute("select id from source where code='nhtsa-vpic'").fetchone()[0]
    cat_id = dict(cur.execute("select slug,id from category").fetchall())
    by_name = {}
    for bid, name in cur.execute("select id,name from brand").fetchall(): by_name.setdefault(norm(name), bid); by_name.setdefault(bkey(name), bid)
    slugs = {r[0] for r in cur.execute("select slug from brand").fetchall()}
    mods = {}
    for mid, c, b, name in cur.execute("select id,category_id,brand_id,name from model where status not in ('merged','rejected')").fetchall():
        mods.setdefault((c, b, norm(name)), mid)
    mslugs = {(r[0], r[1], r[2]) for r in cur.execute("select category_id,brand_id,slug from model").fetchall()}
    st = collections.Counter()
    first = {}
    for i in items:
        k = (i["type"], i["make"], i["model"]); first[k] = min(first.get(k, 9999), i["year"])
    for (t, make, model), y in first.items():
        if not model: continue
        known = norm(make) in by_name or bkey(make) in by_name
        if not known and per_make[(t, make)] < 3: st["skipped_make"] += 1; continue
        b = by_name.get(norm(make)) or by_name.get(bkey(make))
        if not b:
            nm = make.title() if make.isupper() and len(make) > 4 else make
            slug = slugify(nm); base = slug; j = 2
            while slug in slugs: slug = f"{base}-{j}"; j += 1
            slugs.add(slug); b = cur.execute("insert into brand(slug,name) values(%s,%s) returning id", (slug, nm)).fetchone()[0]
            by_name[norm(make)] = b; st["new_brands"] += 1
        c = cat_id[CAT[t]]; key = (c, b, norm(model)); mid = mods.get(key)
        if mid:
            cur.execute("update model set year_start=least(coalesce(year_start,%s),%s) where id=%s", (y, y, mid)); st["linked"] += 1
        else:
            slug = slugify(model) or "model"; base = slug; j = 2
            while (c, b, slug) in mslugs: slug = f"{base}-{j}"; j += 1
            mslugs.add((c, b, slug))
            mid = cur.execute("insert into model(category_id,brand_id,slug,name,year_start,status) values(%s,%s,%s,%s,%s,'candidate') returning id", (c, b, slug, model, y)).fetchone()[0]
            mods[key] = mid; st["added"] += 1
        cur.execute("""insert into model_source(model_id,source_id,external_key,source_url,source_verified) values(%s,%s,%s,%s,true)
                       on conflict (source_id,external_key) do nothing""", (mid, src, f"{t}|{make}|{model}", f"https://vpic.nhtsa.dot.gov/api/vehicles/GetModelsForMake/{make}?format=json"))
    cur.execute("insert into audit_log(actor,action,entity,entity_id,new) values('importer','vpic','import',0,%s)", (json.dumps(st),))
    (db.rollback if os.environ.get("DRY") else db.commit)()
    print(dict(st))
if __name__ == "__main__":
    main(sys.argv[1])
