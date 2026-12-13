"""Чистка каталога: региональные варианты (« 5G», « 5G A3519», « SM-S948U»…) сливаются в базовую модель как модификации,
iPad'ы из категории телефонов переносятся в планшеты, год в названии «(2024)» исправляет заведомо неверный год.
Ничего не удаляется: слитые модели получают status='merged' и merged_into, всё пишется в audit_log.
Запуск: python -m atlas.validators.dedupe_variants  (DRY=1 — только посчитать)."""
import os, re, json, collections, psycopg
from atlas.normalize import slugify
DB = "postgresql://atlas:atlas@localhost:5432/atlas"
CODE = r"[A-Z]{1,4}-?[A-Z]?[0-9]{3,}[0-9A-Z/-]*"
TAIL = re.compile(r"^(?P<base>.+?)(?:\s+" + CODE + r")+$")          # «iPhone 8 Plus A1864», «LG G5 H831»
HEAD = re.compile(r"^(?:[A-Z]{2,4}-[A-Z]?[0-9]{3,}[0-9A-Z/-]*|LM[A-Z0-9]{5,}|[A-Z]{1,2}[0-9]{4,}[A-Z]?)\s+(?P<base>[A-Za-z][^/]*\S\s+\S.*)$")  # «SM-A716U Galaxy A71 5G», «LMG710EM G7 ThinQ»
NET5G = re.compile(r"^(?P<base>.+?)\s+5G$")                          # только для марок, где «5G» — не отдельная модель
BRANDS_5G_SAME = {"apple", "google"}
def base_of(name, brand):
    n = name.strip(); out = []
    m = HEAD.match(n)
    if m: n = m.group("base"); out.append(n)
    m = TAIL.match(n)
    if m and (re.search(r"\d", m.group("base")) or len(m.group("base").split()) >= 2): n = m.group("base").strip(); out.append(n)
    if brand.lower() in BRANDS_5G_SAME or out:   # с кодом модели «5G» — тот же аппарат
        m = NET5G.match(n)
        if m: n = m.group("base"); out.append(n)
    return out[::-1]   # от самой короткой базы к длинной
SUF = TAIL
def main():
    db = psycopg.connect(DB); cur = db.cursor()
    cat = dict(cur.execute("select slug,id from category").fetchall())
    rows = cur.execute("""select m.id,m.category_id,m.brand_id,m.name,m.year_start,(select name from brand where id=m.brand_id) from model m
                          where m.status not in ('merged','rejected') and m.category_id = any(%s)""",
                       ([cat[c] for c in ('phones','tablets','smartwatches','laptops') if c in cat],)).fetchall()
    by = {}
    for mid, c, b, n, y, bn in rows: by.setdefault((c, b, n.strip().lower()), (mid, y))
    st = collections.Counter()
    def merge(src, dst, why):
        cur.execute("update model set status='merged', merged_into=%s where id=%s", (dst, src))
        cur.execute("insert into audit_log(actor,action,entity,entity_id,new) values('validator','merge','model',%s,%s)",
                    (src, json.dumps({"into": dst, "why": why})))
        st["merged"] += 1
    # 1) региональные варианты и коды моделей
    for mid, c, b, n, y, bn in rows:
        tgt = None
        for base in base_of(n, bn):
            t = by.get((c, b, base.lower()))
            if t and t[0] != mid: tgt = (t, base); break
        if not tgt: continue
        (tid, _), base = tgt
        vs = slugify(n) or "v"
        cur.execute("insert into variant(model_id,slug,name) select %s,%s,%s where not exists(select 1 from variant where model_id=%s and slug=%s)",
                    (tid, vs, n, tid, vs))
        merge(mid, tid, f"вариант «{n}» → «{base}»")
    # 1б) модели только с кодом в начале («SM-S948W Galaxy S26 Ultra 5G»), без базовой: одна становится базовой с чистым названием,
    #     остальные с тем же названием сливаются в неё
    rows2 = cur.execute("""select m.id,m.category_id,m.brand_id,m.name from model m where m.status not in ('merged','rejected') and m.category_id = any(%s)""",
                        ([cat[c] for c in ('phones','tablets','smartwatches') if c in cat],)).fetchall()
    names = {(c, b, n.strip().lower()) for _, c, b, n in rows2}
    grp = collections.defaultdict(list)
    for mid, c, b, n in rows2:
        m = HEAD.match(n.strip())
        if m:
            clean = re.sub(r"\s+5G$", "", m.group("base").strip())
            if (c, b, clean.lower()) not in names: grp[(c, b, clean)].append((mid, n))
    for (c, b, clean), lst in grp.items():
        lst.sort(); keep = lst[0][0]
        cur.execute("update model set name=%s where id=%s", (clean, keep))
        cur.execute("insert into audit_log(actor,action,entity,entity_id,old,new) values('validator','rename','model',%s,%s,%s)",
                    (keep, json.dumps({"name": lst[0][1]}), json.dumps({"name": clean, "why": "код модели вынесен в модификации"})))
        st["renamed"] += 1
        for mid, n in lst:
            vs = slugify(n) or "v"
            cur.execute("insert into variant(model_id,slug,name) select %s,%s,%s where not exists(select 1 from variant where model_id=%s and slug=%s)", (keep, vs, n, keep, vs))
            if mid != keep: merge(mid, keep, f"вариант «{n}» → «{clean}»")
    # 2) iPad в телефонах → планшеты
    if 'tablets' in cat:
        for mid, c, b, n, y, bn in rows:
            if c != cat['phones'] or not n.lower().startswith('ipad'): continue
            tgt = by.get((cat['tablets'], b, n.strip().lower()))
            if tgt: merge(mid, tgt[0], "дубль iPad из категории телефонов")
            else:
                cur.execute("update model set category_id=%s where id=%s", (cat['tablets'], mid)); st["moved"] += 1
                cur.execute("insert into audit_log(actor,action,entity,entity_id,new) values('validator','move','model',%s,%s)", (mid, json.dumps({"to": "tablets"})))
    # 3) год в скобках названия, а year_start заметно раньше
    for mid, c, b, n, y, bn in rows:
        m = re.search(r"\((20[0-3][0-9])\)\s*$", n)
        if m and y and int(m.group(1)) > y:
            cur.execute("update model set year_start=%s where id=%s", (int(m.group(1)), mid)); st["year_fixed"] += 1
            cur.execute("insert into audit_log(actor,action,entity,entity_id,old,new) values('validator','year','model',%s,%s,%s)",
                        (mid, json.dumps({"year_start": y}), json.dumps({"year_start": int(m.group(1)), "why": "год в официальном названии"})))
    (db.rollback if os.environ.get("DRY") else db.commit)()
    print(dict(st))
if __name__ == "__main__":
    main()
