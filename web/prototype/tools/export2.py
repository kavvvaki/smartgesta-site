import os
"""Выгрузка ВСЕЙ базы для прототипа 2.0 (статические файлы вместо будущего API).

out/meta.json        — итоги, миры, категории, определения характеристик, бренды
out/search.json      — все модели: [id, cat, brand, name, year, ready]
out/c/<cat>.json     — все модели категории с числовыми характеристиками и фасетами (для фильтров, подбора, процентилей)
out/d/<cat>-<n>.json — полные характеристики моделей (части по 800), грузятся по запросу
"""
import json, collections, re, sys, os, psycopg
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
os.makedirs(f"{OUT}/c", exist_ok=True); os.makedirs(f"{OUT}/d", exist_ok=True)
db = psycopg.connect("postgresql://atlas:atlas@localhost:5432/atlas")
q = lambda s, *a: db.execute(s, a).fetchall()
dump = lambda p, o: json.dump(o, open(f"{OUT}/{p}", "w"), ensure_ascii=False, separators=(",", ":"))
CHUNK = 800
FACET = {"phones": "os", "tablets": "os", "smartwatches": "os", "laptops": "os", "cpus": "socket", "gpus": "memory_type", "monitors": "panel_type"}

def facet_norm(key, v):
    if not isinstance(v, str): return None
    s = v.strip()
    if key == "os":
        low = s.lower()
        for k, n in [("ios", "iOS"), ("ipados", "iPadOS"), ("watchos", "watchOS"), ("macos", "macOS"), ("android", "Android"), ("harmony", "HarmonyOS"),
                     ("wear os", "Wear OS"), ("windows", "Windows"), ("chrome", "ChromeOS"), ("tizen", "Tizen"), ("linux", "Linux"), ("kaios", "KaiOS"),
                     ("symbian", "Symbian"), ("blackberry", "BlackBerry"), ("feature", "Feature OS")]:
            if k in low: return n
        return "Другая"
    return s[:24]

cats = q("""select c.id,c.slug,c.name_en,c.name_ru,p.slug from category c left join category p on p.id=c.parent_id order by c.sort,c.id""")
cat_by_id = {r[0]: r[1] for r in cats}
specs = collections.defaultdict(list)
for slug, key, unit, grp, iskey, vt, en, ru in q("select c.slug,s.key,s.unit,s.grp,s.is_key,s.value_type,s.name_en,s.name_ru from spec_def s join category c on c.id=s.category_id order by s.id"):
    specs[slug].append(dict(key=key, unit=unit, grp=grp, key_=iskey, type=vt, en=en, ru=ru))

ready = {r[0]: r[1] for r in q("select id,publishable from model_readiness")}
MIN_YEAR = int(os.environ.get("MIN_YEAR", "2020"))  # концепция: только техника, вышедшая с 2020 года
models = q("""with rd as (select cl.model_id, min(substring(cl.value::text from 2 for 4)) y from claim cl join spec_def sd on sd.id=cl.spec_id
                          where sd.key='release_date' and cl.superseded_by is null and cl.check_status='ok' and cl.value::text ~ '^"[0-9]{4}' group by 1)
              select m.id,m.category_id,b.name,m.name,coalesce(m.year_start, rd.y::int) yr,m.lifecycle from model m join brand b on b.id=m.brand_id
              left join rd on rd.model_id=m.id
              where m.status not in ('merged','rejected') and coalesce(m.year_start, rd.y::int) >= %s order by m.id""" % MIN_YEAR)
print("models", len(models))

# мода значения по каждой характеристике модели + число совпавших записей
vals = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
meta_src = collections.defaultdict(set); meta_lic = collections.defaultdict(set); meta_tr = {}
spec_key = {r[0]: r[1] for r in q("select id,key from spec_def")}
src_code = {r[0]: r[1] for r in q("select id,code from source")}
with db.cursor(name="cl") as cur:
    cur.itersize = 50000
    cur.execute("select model_id,spec_id,value::text,source_id,license_code,trust from claim where superseded_by is null and check_status='ok'")
    for mid, sid, v, so, lic, tr in cur:
        vals[mid][spec_key[sid]][v] += 1
        meta_src[mid].add(src_code[so]); meta_lic[mid].add(lic)
        if mid not in meta_tr or tr < meta_tr[mid]: meta_tr[mid] = tr
variants = collections.defaultdict(list)
for mid, name in q("select model_id,name from variant order by name"): variants[mid].append(name)

def best(mid):
    out = {}
    for k, c in vals[mid].items():
        v, n = c.most_common(1)[0]
        out[k] = [json.loads(v), n, sum(c.values())]
    return out

stem_re = re.compile(r"\d+")
by_cat = collections.defaultdict(list)
for mid, cid, brand, name, y, life in models:
    by_cat[cat_by_id[cid]].append((mid, brand, name, y, life))

search_rows = []; brand_ix = {}; brands_all = []
def bix(b):
    if b not in brand_ix: brand_ix[b] = len(brands_all); brands_all.append(b)
    return brand_ix[b]
cat_list = [r[1] for r in cats]
cat_meta = []; featured = {}; hist = {}; rels = {}; brand_cat = collections.Counter(); lines_total = 0
for cid, slug, en, ru, parent in cats:
    rows = by_cat.get(slug, [])
    nums = [d["key"] for d in specs[slug] if d["type"] in ("number", "integer")]
    fk = FACET.get(slug)
    out_rows = []; shard = []; shard_no = 0; stems = {}; stem_list = []
    rows.sort(key=lambda r: r[0])
    # одинаковые названия у одного бренда (напр. «MacBook Pro» разных лет) различаем годом, затем ключевой характеристикой
    dupn = collections.Counter((r[1], r[2].strip().lower()) for r in rows)
    disp = {}
    for (mid0, br0, nm0, y0, _l) in rows:
        if dupn[(br0, nm0.strip().lower())] > 1 and y0 and not re.search(r"\((?:19|20)\d\d\)", nm0): disp[mid0] = f"{nm0} ({y0})"
    dup2 = collections.Counter((r[1], disp.get(r[0], r[2]).lower()) for r in rows)
    for (mid0, br0, nm0, y0, _l) in rows:
        cur_n = disp.get(mid0, nm0)
        if dup2[(br0, cur_n.lower())] > 1:
            sp0 = best(mid0)
            for k in ("soc", "cpu_name", "cpu", "processor", "display_size_in", "screen_size_in"):
                if k in sp0 and sp0[k][0] not in (None, ""):
                    v = sp0[k][0]; v = f"{v}″" if k.endswith("_in") else str(v)
                    disp[mid0] = f"{cur_n} · {v}"; break
    for i, (mid, brand, name, y, life) in enumerate(rows):
        name = disp.get(mid, name)
        sp = best(mid)
        if isinstance(sp.get("release_date", [None])[0], str): rels[mid] = sp["release_date"][0]
        if y is None and isinstance(sp.get("release_date", [None])[0], str): y = int(sp["release_date"][0][:4])
        ok = 1 if ready.get(mid) else 0
        brand_cat[(slug, brand)] += 1
        base = re.sub(r"\s*\((?:19|20)\d\d\)|\s+(?:5G|4G|LTE|NFC|Dual SIM|UW)\b", "", name).strip()
        st = stem_re.sub("#", base, count=1) if stem_re.search(base) else None
        si = -1
        if st:
            key = brand + "|" + st
            if key not in stems: stems[key] = len(stem_list); stem_list.append(st)
            si = stems[key]
        num_vals = [sp[k][0] if k in sp and isinstance(sp[k][0], (int, float)) else None for k in nums]
        fv = facet_norm(fk, sp[fk][0]) if fk and fk in sp else None
        out_rows.append([mid, bix(brand), name, y, ok, si, i // CHUNK, fv, *num_vals])
        search_rows.append([mid, cat_list.index(slug), bix(brand), name, y, ok])
        shard.append((mid, dict(s=sp, src=sorted(meta_src[mid]), lic=sorted(meta_lic[mid]), tr=meta_tr.get(mid), v=variants[mid][:10], nv=len(variants[mid]), life=life)))
        if len(shard) == CHUNK: dump(f"d/{slug}-{shard_no}.json", dict(shard)); shard = []; shard_no += 1
    if shard: dump(f"d/{slug}-{shard_no}.json", dict(shard))
    if rows:
        # линейки: ≥3 моделей одного бренда с одним «стеблем» названия
        cnt = collections.Counter(r[5] for r in out_rows if r[5] >= 0)
        lines = {i for i, n in cnt.items() if n >= 3}; lines_total += len(lines)
        for r in out_rows:
            if r[5] not in lines: r[5] = -1
        dump(f"c/{slug}.json", dict(nums=nums, facet=fk, stems=stem_list, rows=out_rows))
        rd = sorted([r for r in out_rows if r[4]], key=lambda r: (r[3] or 0, rels.get(r[0], "")), reverse=True)[:12]
        featured[slug] = [[r[0], brands_all[r[1]], r[2], r[3], *r[8:]] for r in rd]
        yh = collections.Counter(r[3] for r in out_rows if r[3]); hist[slug] = sorted(yh.items())
    cat_meta.append(dict(slug=slug, en=en, ru=ru, parent=parent, models=len(rows), ready=sum(1 for r in out_rows if r[4]), nums=len(nums)))

dump("search.json", dict(cats=cat_list, brands=brands_all, rows=search_rows))
_ids = set(m[0] for m in models)
tot = dict(models=len(models), claims=sum(sum(sum(c.values()) for c in vals[i].values()) for i in _ids),
           brands=len(brands_all), ready=sum(1 for i in _ids if ready.get(i)),
           status={"ok": sum(sum(sum(c.values()) for c in vals[i].values()) for i in _ids)}, lines=lines_total, min_year=MIN_YEAR)
top_brands = collections.defaultdict(list)
for (c, b), n in brand_cat.most_common():
    if len(top_brands[c]) < 12: top_brands[c].append([b, n])
dump("meta.json", dict(totals=tot, categories=cat_meta, specs=specs, topBrands=top_brands, chunk=CHUNK, featured=featured, hist=hist, brands=brands_all))
print("ok", tot)
