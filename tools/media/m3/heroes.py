"""Фото-обложки категорий: одна хорошая свободная фотография на категорию."""
import json, os, io, sys
sys.path.insert(0, '/home/claude/tools_m3')
import collect as C
from PIL import Image
H = {
 'aircraft': 'Airbus A350-1000', 'helicopters': 'Airbus H160', 'drones': 'DJI Mavic 3', 'aircraft-engines': 'GE9X engine',
 'ships': 'Icon of the Seas', 'boats-yachts': 'superyacht', 'trucks': 'Mercedes-Benz Actros 2019', 'buses': 'Mercedes-Benz eCitaro',
 'vans': 'Ford E-Transit', 'rail': 'Siemens Velaro', 'mopeds-scooters': 'Vespa GTS', 'e-bikes': 'electric bicycle',
 'tractors': 'Fendt 1050 Vario', 'combines': 'Claas Lexion', 'excavators': 'Liebherr R 9800', 'loaders': 'Caterpillar D11',
 'cranes': 'Liebherr LTM 1300', 'mining-trucks': 'Caterpillar 797F', 'compact-equipment': 'Bobcat skid steer loader',
 'robots': 'Boston Dynamics Spot', '3d-printers': 'Prusa i3 MK3', 'power-tools': 'Makita cordless drill',
 'cameras': 'Sony Alpha 7 IV', 'tvs': 'OLED television', 'headphones': 'Sony WH-1000XM4', 'laptops': 'MacBook Pro M1',
 'tablets': 'iPad Pro 2020', 'monitors': 'Apple Pro Display XDR', 'desktops': 'iMac M1', 'servers': 'server rack datacenter',
 'networking': 'Wi-Fi router', 'pc-components': 'DDR5 memory module', 'e-readers': 'Kindle Paperwhite', 'fitness-trackers': 'Fitbit Charge',
 'smartwatches': 'Apple Watch Ultra', 'tablets2': 'Samsung Galaxy Tab S9', 'cars': 'Porsche Taycan', 'motorcycles': 'Ducati Panigale V4',
}
os.makedirs(f'{C.OUT}/hero', exist_ok=True)
meta = json.load(open(f'{C.OUT}/hero/meta.json')) if os.path.exists(f'{C.OUT}/hero/meta.json') else {}
for cat, q in H.items():
    if cat in meta: continue
    pages = C.search(f'{q} filetype:bitmap', 15)
    if pages is None: print('err', cat, flush=True); continue
    cands = [r for p in pages if (r := C.score('cars', '', '', p))]  # альбомная, лицензия, без «мусорных» слов
    cands.sort(key=lambda x: -x[0])
    for sc, info in cands[:3]:
        raw = C.fetch(info['url'])
        if not raw: continue
        im = Image.open(io.BytesIO(raw)); im.load()
        C.cover(im, 1600, 1000, 0.55).save(f'{C.OUT}/hero/{cat}.webp', quality=84)
        info.pop('url'); meta[cat] = info; break
    print(cat, 'ok' if cat in meta else 'none', flush=True)
    json.dump(meta, open(f'{C.OUT}/hero/meta.json', 'w'), ensure_ascii=False)
