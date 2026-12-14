#!/bin/bash
# Полная пересборка данных сайта из БД: export → merged → pack → фото брендов → видео → даты выхода. Корни фото — аргументы.
set -e
cd "$(dirname "$0")/.."
python3 tools/export2.py v2/data | tail -1
python3 -c "
import psycopg,json
db=psycopg.connect('postgresql://atlas:atlas@localhost:5432/atlas')
m={str(a):str(b) for a,b in db.execute('select id,merged_into from model where merged_into is not null').fetchall()}
for k in list(m):
  v=m[k];i=0
  while v in m and i<10:v=m[v];i+=1
  m[k]=v
json.dump(m,open('v2/merged.json','w'))"
rm -rf v5/data.new
TILE=400 FULL_BYTES_MAX=$((30*1024*1024)) FULL_FILES_MAX=330 python3 tools/pack_v4.py v2/data v5/data.new /home/claude/m2f/{0..7} /home/claude/m3 /home/claude/m4/{0..7} | tail -1
mkdir -p /tmp/pp_site && rm -rf /tmp/pp_site/data && ln -s "$(pwd)/v5/data.new" /tmp/pp_site/data
MERGED=v2/merged.json python3 ../../tools/media/press_pack.py /tmp/pp_site "$@"
python3 - <<'PY'
import json,gzip,base64
m=json.load(open('v2/merged.json')); v=json.load(open('../../media/videos/videos.json')); o={}
for k,x in v.items():
    L=o.setdefault(m.get(k,k),[]); ids={y['video_id'] for y in L}; L.extend([y for y in x if y['video_id'] not in ids])
open('v5/data.new/videos.txt','w').write(base64.b64encode(gzip.compress(json.dumps(o,separators=(',',':'),ensure_ascii=False).encode(),9)).decode())
PY
python3 tools/rel_map.py v5/data.new/rel.txt
rm -rf v5/data.old && mv v5/data v5/data.old && mv v5/data.new v5/data
echo rebuilt
