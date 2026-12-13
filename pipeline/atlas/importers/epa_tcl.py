"""EPA Test Car List (www.epa.gov, общественное достояние США): легковые модели США с 2020 модельного года.
Вход: папка с tcl_<год>.xlsx (2018…2026), качает workflow .github/workflows/epa-tcl.yml в ветку epa-tcl.
Модель = марка + семейство EPA (первое слово названия, например «ROGUE FWD DARK ARMOR» → «Rogue»).
Новые модели: семейство впервые появляется в 2020+ и его НЕТ в списках 2018–2019 (иначе старая модель — пропуск; осторожно, лучше пропустить новую, чем выдать старую за новую).
Характеристики первой (самой ранней) конфигурации: мощность, двигатель, коробка, привод, топливо, CO2.
Модификации = полные названия EPA. Ничего не выдумываем: пусто = пусто.
Запуск: python -m atlas.importers.epa_tcl ../.cache/tcl   (DRY=1 — без записи)."""
import collections, glob, json, os, re, sys
import pandas as pd, psycopg
from atlas.normalize import slugify
from atlas.importers.wd_catalog import norm, bkey

DB = "postgresql://atlas:atlas@localhost:5432/atlas"
MIN_YEAR = int(os.environ.get("MIN_YEAR", "2020"))
PAGE = "https://www.epa.gov/compliance-and-fuel-economy-data/data-cars-used-testing-fuel-economy"
NEW_SPECS = [
    ("fuel_type", "text", None, "Fuel type", "Тип топлива", "powertrain"),
    ("drive", "text", None, "Drive", "Привод", "powertrain"),
    ("transmission", "text", None, "Transmission", "Коробка передач", "powertrain"),
    ("co2_gkm", "number", "g/km", "CO2 emissions (test)", "Выбросы CO2 (испытание)", "powertrain"),
]
# хвосты названий, которые означают привод/кузов, а не другую модель
TAIL = re.compile(r"\s+(x?drive|s?awd|4wd|2wd|fwd|rwd|4x4|4x2|4matic\+?|quattro|sedan|coupe|gran coupe|convertible|cabriolet|roadster|"
                  r"spyder|spider|hatchback|wagon|sportback|volante|ffv|pzev|phev|hybrid awd)$", re.I)
VAN = re.compile(r"\b(van|transit|sprinter|promaster|express|savana|metris|e-transit)\b", re.I)
CO = {"electricity": "Electric", "gasoline": "Gasoline", "diesel": "Diesel", "hydrogen": "Hydrogen", "e85": "E85"}

TWO = {"model", "grand", "new", "range", "land", "santa", "id.", "e-tron", "the", "all", "rs", "amg", "gr", "mx-", "cx-"}

def _case(w):
    return w.capitalize() if w.isalpha() and w.isupper() and len(w) >= 4 else w

def base(name, make=""):
    """Семейство модели: первое слово (или два, если первое — общее слово/марка). «ROGUE FWD DARK ARMOR» → «Rogue»."""
    ws = re.sub(r"[()\[\]\"]", " ", str(name)).split()
    if not ws: return ""
    if ws[0].lower() == str(make).lower() and len(ws) > 1: ws = ws[1:] if ws[1].lower() not in TWO else ws
    n = 2 if (ws[0].lower() in TWO or ws[0].lower() == str(make).lower()) and len(ws) > 1 else 1
    return " ".join(_case(w) for w in ws[:n])

def num(x):
    try:
        v = float(x); return v if v == v and v > 0 else None
    except Exception: return None

def fuel(desc):
    d = str(desc or "").lower()
    for k, v in CO.items():
        if k in d: return v
    return None

def load(folder):
    rows = []
    for p in sorted(glob.glob(os.path.join(folder, "tcl_*.xlsx"))):
        y = int(re.search(r"(\d{4})", os.path.basename(p)).group(1))
        d = pd.read_excel(p)
        d.columns = [c.strip() for c in d.columns]
        d = d.rename(columns={"Represented Test Veh Make": "make", "Represented Test Veh Model": "model"})
        d["file_year"] = y
        rows.append(d)
    return pd.concat(rows, ignore_index=True)

def main(folder):
    d = load(folder)
    d = d[d["make"].notna() & d["model"].notna()]
    d["make"] = d["make"].astype(str).str.strip(); d["model"] = d["model"].astype(str).str.strip()
    d["base"] = [base(m, mk) for m, mk in zip(d["model"], d["make"])]
    d["key"] = d["make"].map(norm) + "|" + d["base"].map(norm)
    old = set(d.loc[d["file_year"] < MIN_YEAR, "key"])
    new = d[(d["file_year"] >= MIN_YEAR) & ~d["key"].isin(old)]
    print("групп всего", d["key"].nunique(), "старых (2018–2019)", len(old), "новых", new["key"].nunique())

    db = psycopg.connect(DB); cur = db.cursor()
    cur.execute("insert into source(code,name,url,kind,license_code,trust) values('epa-tcl','U.S. EPA Test Car List',%s,'dataset','US-PD','B') on conflict (code) do nothing", (PAGE,))
    src = cur.execute("select id from source where code='epa-tcl'").fetchone()[0]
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
    st = collections.Counter()
    bname = dict(cur.execute("select id,name from brand").fetchall())

    def brand(make):
        for k in (norm(make), bkey(make)):
            if k in by_name: return by_name[k]
        slug = slugify(make); b0 = slug; i = 2
        while slug in slugs: slug = f"{b0}-{i}"; i += 1
        slugs.add(slug); st["new_brands"] += 1
        bid = cur.execute("insert into brand(slug,name) values(%s,%s) returning id", (slug, make)).fetchone()[0]
        by_name[norm(make)] = bid; return bid

    def claim(mid, cat, key, val, raw, url):
        sid = spec[cat].get(key)
        if sid is None or val in (None, "", []): return
        cur.execute("""insert into claim(model_id,spec_id,value,raw_value,source_id,source_url,license_code,trust,check_status)
                       select %s,%s,%s,%s,%s,%s,'US-PD','B','ok'
                       where not exists(select 1 from claim where model_id=%s and spec_id=%s and source_id=%s and superseded_by is null)""",
                    (mid, sid, json.dumps(val), str(raw), src, url, mid, sid, src))
        st["claims"] += cur.rowcount

    # Только ДОПОЛНЯЕМ характеристиками модели, которые уже есть в каталоге (год у них из других источников).
    # Новых моделей и смены года нет: названия EPA слишком шумные (опечатки, коды, комплектации).
    cur2 = d[d["file_year"] >= MIN_YEAR].copy()
    cur2["full"] = cur2["model"].map(norm)
    targets = []
    for (mk, full), g in cur2.groupby([cur2["make"].map(norm), "full"]):
        targets.append((g, mk, full))
    for (mk, bkn), g in cur2.groupby([cur2["make"].map(norm), cur2["base"].map(norm)]):
        targets.append((g, mk, bkn))
    done = set()
    for g, mk, nm in targets:
        b = by_name.get(mk)
        if b is None: continue
        mid = cat = None
        for cs in ("cars", "vans"):
            if (cat_id[cs], b, nm) in mods: mid, cat = mods[(cat_id[cs], b, nm)], cs; break
        if mid is None or mid in done: continue
        done.add(mid); st["matched"] += 1
        g = g.sort_values(["file_year", "model"])
        first = g.iloc[0]; make = first["make"]; key = f"{mk}|{nm}"
        y0 = int(first["file_year"])
        url = PAGE
        cur.execute("""insert into model_source(model_id,source_id,external_key,source_url,source_verified) values(%s,%s,%s,%s,true)
                       on conflict (source_id,external_key) do nothing""", (mid, src, key, url))
        for vname in sorted(set(g["model"])):
            vs = slugify(vname) or "v"
            cur.execute("""insert into variant(model_id,slug,name,market) select %s,%s,%s,'us'
                           where not exists(select 1 from variant where model_id=%s and slug=%s)""", (mid, vs, vname, mid, vs))
        ev = fuel(first.get("Test Fuel Type Description")) == "Electric"
        claim(mid, cat, "manufacturer", bname.get(b, make), make, url)
        claim(mid, cat, "markets", ["us"], "US EPA", url)
        hp = num(first.get("Rated Horsepower"))
        if hp: claim(mid, cat, "power_kw", round(hp * 0.7457), f"{hp} hp", url)
        if not ev:
            dl, cy = num(first.get("Test Veh Displacement (L)")), num(first.get("# of Cylinders and Rotors"))
            if dl: claim(mid, cat, "engine", f"{dl:.1f} L" + (f", {int(cy)} cyl." if cy else ""), f"{dl} {cy}", url)
            co2 = num(first.get("CO2 (g/mi)"))
            if co2: claim(mid, cat, "co2_gkm", round(co2 / 1.609344), f"{co2} g/mi", url)
        claim(mid, cat, "fuel_type", fuel(first.get("Test Fuel Type Description")), first.get("Test Fuel Type Description"), url)
        claim(mid, cat, "drive", first.get("Drive System Description"), first.get("Drive System Description"), url)
        tr = first.get("Tested Transmission Type"); ng = num(first.get("# of Gears"))
        if isinstance(tr, str) and tr.strip():
            claim(mid, cat, "transmission", tr.strip() + (f", {int(ng)} gears" if ng and not ev else ""), f"{tr} {ng}", url)
    cur.execute("insert into audit_log(actor,action,entity,entity_id,new) values('importer','epa-tcl','import',0,%s)", (json.dumps(st),))
    (db.rollback if os.environ.get("DRY") else db.commit)()
    print(dict(st))

if __name__ == "__main__":
    main(sys.argv[1])
