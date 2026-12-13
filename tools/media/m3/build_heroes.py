import json, os
from PIL import Image
SRC='/home/claude/m3/hero'; DST='/home/claude/smartgesta/web/prototype/v5/assets/cathero'
BAD=set(json.load(open('/home/claude/tools_m3/hero_bad.json')))
os.makedirs(DST, exist_ok=True)
m=json.load(open(f'{SRC}/meta.json')); out={}
for cat,info in m.items():
    if cat in BAD: continue
    c='tablets' if cat=='tablets2' and 'tablets' not in m else cat
    if c=='tablets2': continue
    im=Image.open(f'{SRC}/{cat}.webp').convert('RGB'); im.thumbnail((900,900)); im.save(f'{DST}/{c}.webp',quality=78)
    out[c]=[info['author'][:60],info['license'],info['page']]
open(f'{DST}/../cathero.js','w').write('const CATH='+json.dumps(out,ensure_ascii=False)+';\n')
print(len(out),sorted(out))
