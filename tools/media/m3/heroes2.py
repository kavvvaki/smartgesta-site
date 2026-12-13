import json, os, io, sys, re
sys.path.insert(0, '/home/claude/tools_m3')
import collect as C
from PIL import Image
# категория: (запрос, слово, которое обязано быть в имени файла)
H = {
 'helicopters': [('Airbus H145 helicopter', 'h145'), ('Airbus H160', 'h160'), ('Bell 429 helicopter', '429')],
 'boats-yachts': [('Sunseeker yacht', 'sunseeker'), ('motor yacht at sea', 'yacht')],
 'combines': [('combine harvester field', 'harvest'), ('Claas Lexion harvesting', 'lexion')],
 'monitors': [('computer monitor on desk', 'monitor'), ('Dell UltraSharp monitor', 'ultrasharp')],
 'e-bikes': [('pedelec electric bicycle', 'bike'), ('e-bike Bosch drive', 'bike')],
 'networking': [('wireless router', 'router'), ('network switch rack', 'switch')],
 'pc-components': [('graphics card and motherboard', 'motherboard'), ('computer motherboard', 'motherboard')],
 'headphones': [('Sony WH-1000XM4 headphones', '1000xm'), ('over-ear headphones', 'headphone')],
 '3d-printers': [('3D printer printing', 'printer'), ('Prusa 3D printer', 'prusa')],
 'desktops': [('desktop computer setup', 'desktop'), ('iMac 24', 'imac')],
 'tablets': [('iPad Pro', 'ipad'), ('Samsung Galaxy Tab S9', 'tab')],
}
meta = json.load(open(f'{C.OUT}/hero/meta.json'))
for cat, qs in H.items():
    got = False
    for q, kw in qs:
        pages = C.search(f'{q} filetype:bitmap', 20)
        if not pages: continue
        pages.sort(key=lambda p: p.get('index', 99))
        for p in pages:
            if kw not in p['title'].lower(): continue
            r = C.score('cars', '', '', p)
            if not r: continue
            raw = C.fetch(r[1]['url'])
            if not raw: continue
            im = Image.open(io.BytesIO(raw)); im.load()
            C.cover(im, 1600, 1000, 0.55).save(f'{C.OUT}/hero/{cat}.webp', quality=84)
            r[1].pop('url'); meta[cat] = r[1]; got = True; break
        if got: break
    print(cat, 'ok' if got else 'none', flush=True)
    json.dump(meta, open(f'{C.OUT}/hero/meta.json', 'w'), ensure_ascii=False)
