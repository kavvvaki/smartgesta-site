"""Ручные подборки с официальных страниц (data/seed/*.json): модели + год + URL источника + несколько указанных там характеристик.
Источник — 'manual-web' (доверие B, лицензия «факты»: сами факты не охраняются, тексты не копируем). Запуск: python -m atlas.importers.manual_seed путь.json"""
import json, os, sys, collections, psycopg
from atlas.normalize import slugify
from atlas.importers.wd_catalog import norm, bkey
DB = "postgresql://atlas:atlas@localhost:5432/atlas"
def main(path):
    d = json.load(open(path)); db = psycopg.connect(DB); cur = db.cursor(); st = collections.Counter()
    cur.execute("""insert into license(code,name,commercial_ok,share_alike,attribution,api_resale_ok) values('FACTS','Фактические сведения с официальных страниц (факты не охраняются, тексты не копируются)',true,false,'Ссылка на страницу-источник',false) on conflict do nothing""")
    cur.execute("insert into source(code,name,url,kind,license_code,trust) values('manual-web','Официальные страницы производителей и справочные статьи (ручной сбор)','https://smartgesta.com/sources','manual','FACTS','B') on conflict (code) do nothing")
    src = cur.execute("select id from source where code='manual-web'").fetchone()[0]
    for c in d.get("categories", []):
        par = cur.execute("select id from category where slug=%s", (c["parent"],)).fetchone()[0]
        cur.execute("insert into category(parent_id,slug,name_en,name_ru,url_segment,sort) values(%s,%s,%s,%s,%s,%s) on conflict (slug) do nothing",
                    (par, c["slug"], c["en"], c["ru"], c["slug"], c.get("sort", 50)))
    cat = dict(cur.execute("select slug,id from category").fetchall())
    for cs, defs in d.get("specs", {}).items():
        for key, vt, unit, en, ru, grp in defs:
            cur.execute("""insert into spec_def(category_id,key,value_type,unit,name_en,name_ru,grp,is_key) select %s,%s,%s,%s,%s,%s,%s,true
                           where not exists(select 1 from spec_def where category_id=%s and key=%s)""", (cat[cs], key, vt, unit, en, ru, grp, cat[cs], key))
    by_name = {}
    for bid, name in cur.execute("select id,name from brand").fetchall(): by_name.setdefault(norm(name), bid); by_name.setdefault(bkey(name), bid)
    slugs = {r[0] for r in cur.execute("select slug from brand").fetchall()}
    for m in d["models"]:
        c = cat[m["cat"]]; b = by_name.get(norm(m["brand"])) or by_name.get(bkey(m["brand"]))
        if not b:
            s = slugify(m["brand"]); base = s; i = 2
            while s in slugs: s = f"{base}-{i}"; i += 1
            slugs.add(s); b = cur.execute("insert into brand(slug,name) values(%s,%s) returning id", (s, m["brand"])).fetchone()[0]
            by_name[norm(m["brand"])] = b; st["new_brands"] += 1
        row = cur.execute("select id from model where category_id=%s and brand_id=%s and lower(name)=lower(%s) and status not in ('merged','rejected')", (c, b, m["name"])).fetchone()
        if row:
            mid = row[0]; cur.execute("update model set year_start=least(coalesce(year_start,%s),%s) where id=%s", (m["year"], m["year"], mid)); st["linked"] += 1
        else:
            s = slugify(m["name"]); base = s; i = 2
            while cur.execute("select 1 from model where category_id=%s and brand_id=%s and slug=%s", (c, b, s)).fetchone(): s = f"{base}-{i}"; i += 1
            mid = cur.execute("insert into model(category_id,brand_id,slug,name,year_start,status) values(%s,%s,%s,%s,%s,'candidate') returning id", (c, b, s, m["name"], m["year"])).fetchone()[0]
            st["added"] += 1
        cur.execute("""insert into model_source(model_id,source_id,external_key,source_url,source_verified) values(%s,%s,%s,%s,true)
                       on conflict (source_id,external_key) do nothing""", (mid, src, f"{m['cat']}|{m['brand']}|{m['name']}", m["url"]))
        sd = dict(cur.execute("select key,id from spec_def where category_id=%s", (c,)).fetchall())
        specs = dict(m.get("specs", {})); specs.setdefault("manufacturer", m["brand"])
        for k, v in specs.items():
            if k not in sd: continue
            cur.execute("""insert into claim(model_id,spec_id,value,raw_value,source_id,source_url,license_code,trust,check_status)
                           select %s,%s,%s,%s,%s,%s,'FACTS','B','ok' where not exists(select 1 from claim where model_id=%s and spec_id=%s and source_id=%s and superseded_by is null)""",
                        (mid, sd[k], json.dumps(v), str(v), src, m["url"], mid, sd[k], src)); st["claims"] += cur.rowcount
    cur.execute("insert into audit_log(actor,action,entity,entity_id,new) values('importer','manual_seed','import',0,%s)", (json.dumps({"file": os.path.basename(path), **st}),))
    (db.rollback if os.environ.get("DRY") else db.commit)(); print(dict(st))
if __name__ == "__main__":
    main(sys.argv[1])
