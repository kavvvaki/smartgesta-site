"""Каталог моделей из Wikidata (CC0): добавляет недостающие бренды и модели, связывает существующие с Wikidata.
Вход: wd_catalog.json из ветки wd-catalog (tools/catalog/wd_catalog.py).
Правила: ничего не выдумываем — только название, производитель и год из Wikidata; новые модели получают статус candidate.
Запуск: python -m atlas.importers.wd_catalog путь/к/wd_catalog.json  (из каталога pipeline)."""
import json, re, sys, psycopg
from atlas.normalize import slugify

DB = "postgresql://atlas:atlas@localhost:5432/atlas"
SUFFIX = re.compile(r"\b(motor company|motor corporation|motors?|automobiles?|automotive|corporation|corp|company|co|ltd|limited|inc|incorporated|"
                    r"ag|gmbh|s\.?p\.?a|s\.?a|plc|group|holdings?|aktiengesellschaft|kabushiki kaisha|k\.k|llc|aircraft|aerospace|aviation|"
                    r"electronics|mobile|communications?|technologies|technology|industries|industrial|manufacturing)\b\.?", re.I)

def norm(s):
    return re.sub(r"[^\w+]+", " ", str(s).lower().replace("ё", "е")).strip()

STOP = {"general", "united", "national", "american", "international", "royal", "new", "standard", "british", "imperial", "universal", "first", "global", "china", "japan"}
def bkey(s):
    k = norm(SUFFIX.sub(" ", norm(s)))
    if not k or k in STOP or len(k) < 3: return "§" + norm(s)
    return k

def main(path):
    d = json.load(open(path))
    items, makers = d["items"], d["makers"]
    db = psycopg.connect(DB); cur = db.cursor()
    cur.execute("insert into source(code,name,url,kind,license_code,trust) values('wikidata','Wikidata','https://www.wikidata.org','api','CC0','C') on conflict (code) do nothing")
    src = cur.execute("select id from source where code='wikidata'").fetchone()[0]
    marine = cur.execute("select id from category where slug='marine'").fetchone()[0]
    cur.execute("""insert into category(parent_id,slug,name_en,name_ru,url_segment,sort) values(%s,'ships','Ships and vessels','Суда и корабли','ships',20)
                   on conflict (slug) do nothing""", (marine,))
    cat_id = dict(cur.execute("select slug,id from category").fetchall())

    # бренды: по Wikidata, по имени, по псевдонимам
    by_q, by_name = {}, {}
    amb = set()
    def put(k, bid):
        if k in by_name and by_name[k] != bid: amb.add(k)
        by_name.setdefault(k, bid)
    for bid, name, q in cur.execute("select id,name,wikidata_id from brand").fetchall():
        if q: by_q[q] = bid
        put(bkey(name), bid); put(norm(name), bid)
    for bid, alias in cur.execute("select brand_id,alias from brand_alias").fetchall():
        put(bkey(alias), bid); put(norm(alias), bid)
    for k in amb: by_name.pop(k, None)
    slugs = {r[0] for r in cur.execute("select slug from brand").fetchall()}
    bname = dict(cur.execute("select id,name from brand").fetchall())
    new_brands = 0

    def brand_for(q):
        nonlocal new_brands
        if q in by_q: return by_q[q]
        m = makers.get(q) or {}
        name = m.get("en") or m.get("ru")
        if not name or re.fullmatch(r"Q\d+", name): return None
        for k in [norm(name), bkey(name)] + [norm(a) for a in m.get("aka", [])] + [bkey(a) for a in m.get("aka", [])]:
            if k in by_name:
                bid = by_name[k]
                cur.execute("update brand set wikidata_id=%s where id=%s and wikidata_id is null and not exists(select 1 from brand where wikidata_id=%s)", (q, bid, q))
                by_q[q] = bid; return bid
        slug = slugify(name) or q.lower(); base = slug; i = 2
        while slug in slugs: slug = f"{base}-{i}"; i += 1
        slugs.add(slug)
        bid = cur.execute("insert into brand(slug,name,wikidata_id) values(%s,%s,%s) returning id", (slug, name, q)).fetchone()[0]
        if m.get("ru") and m["ru"] != name: cur.execute("insert into brand_alias(brand_id,alias) values(%s,%s) on conflict do nothing", (bid, m["ru"]))
        by_q[q] = bid; by_name[bkey(name)] = bid; bname[bid] = name; new_brands += 1
        return bid

    # существующие модели
    mods, mq = {}, {}
    for mid, c, b, name, q in cur.execute("select id,category_id,brand_id,name,wikidata_id from model where status not in ('merged','rejected')").fetchall():
        mods.setdefault((c, b, norm(name)), mid)
        if q: mq[q] = mid
    mslugs = {(r[0], r[1], r[2]) for r in cur.execute("select category_id,brand_id,slug from model").fetchall()}
    linked = added = skipped = 0
    for q, it in items.items():
        if it.get("cls") in ("ship type", "qid:Q29048322", "qid:Q15057021"): skipped += 1; continue
        c = cat_id.get(it["cat"]); label = it.get("en") or it.get("ru")
        if not c or not label or not it.get("mfr") or re.fullmatch(r"Q\d+", label): skipped += 1; continue
        if q in mq: linked += 1; continue
        b = brand_for(it["mfr"])
        if not b: skipped += 1; continue
        name = label.strip()
        bn = bname.get(b, "")
        for pref in {bn, bn.split()[0] if bn else ""}:
            if pref and norm(name).startswith(norm(pref) + " "): name = name[len(pref):].strip(" -–"); break
        if not name: skipped += 1; continue
        key = (c, b, norm(name))
        mid = mods.get(key)
        if mid:
            cur.execute("update model set wikidata_id=%s where id=%s and wikidata_id is null", (q, mid))
            cur.execute("update model set year_start=coalesce(year_start,%s) where id=%s", (it.get("year"), mid))
            linked += 1
        else:
            slug = slugify(name) or q.lower(); base = slug; i = 2
            while (c, b, slug) in mslugs: slug = f"{base}-{i}"; i += 1
            mslugs.add((c, b, slug))
            mid = cur.execute("""insert into model(category_id,brand_id,slug,name,year_start,status,wikidata_id) values(%s,%s,%s,%s,%s,'candidate',%s) returning id""",
                              (c, b, slug, name, it.get("year") if it.get("year") and 1800 <= it["year"] <= 2100 else None, q)).fetchone()[0]
            mods[key] = mid; added += 1
            if it.get("ru") and it["ru"] != label:
                pass  # русское название пойдёт в переводы на этапе локализации
        mq[q] = mid
        cur.execute("""insert into model_source(model_id,source_id,external_key,source_url,source_verified) values(%s,%s,%s,%s,false)
                       on conflict (source_id,external_key) do nothing""", (mid, src, q, f"https://www.wikidata.org/wiki/{q}"))
    cur.execute("insert into audit_log(actor,action,entity,entity_id,new) values('importer','wd_catalog','import',0,%s)",
                (json.dumps(dict(added=added, linked=linked, skipped=skipped, new_brands=new_brands)),))
    import os
    (db.rollback if os.environ.get("DRY") else db.commit)()
    print(f"моделей добавлено {added}, связано {linked}, пропущено {skipped}, новых брендов {new_brands}")

if __name__ == "__main__":
    main(sys.argv[1])
