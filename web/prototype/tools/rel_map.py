"""Месяц выхода каждой модели (YYYYMM) из характеристики release_date → v5/data/rel.txt (для сортировки «сначала новые»)."""
import psycopg, json, gzip, base64, collections, sys
db = psycopg.connect("postgresql://atlas:atlas@localhost:5432/atlas")
rows = db.execute("""select c.model_id, substring(c.value::text from 2 for 7) from claim c join spec_def sd on sd.id=c.spec_id
 where sd.key='release_date' and c.superseded_by is null and c.check_status='ok' and c.value::text ~ '^"[0-9]{4}-[0-9]{2}'""").fetchall()
cnt = collections.defaultdict(collections.Counter)
for mid, ym in rows: cnt[mid][ym] += 1
merged = dict(db.execute("select id, merged_into from model where merged_into is not null").fetchall())
rel = {}
for mid, c in cnt.items():
    k = merged.get(mid, mid); v = int(c.most_common(1)[0][0].replace("-", ""))
    rel[str(k)] = max(rel.get(str(k), 0), v) if str(k) != str(mid) else v
open(sys.argv[1], "w").write(base64.b64encode(gzip.compress(json.dumps(rel, separators=(",", ":")).encode(), 9)).decode())
print(len(rel))
