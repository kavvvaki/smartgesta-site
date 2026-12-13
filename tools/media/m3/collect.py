"""Сборщик фото с Wikimedia Commons для моделей без фото.
Медленно и бережно: 1 запрос за раз, пауза, отступление при 429.
Выход: /home/claude/m3/{media.json, card/<id>.webp, full/<id>_<n>.webp}
"""
import json, os, re, sys, time, io, random, urllib.parse
import requests
from PIL import Image, ImageOps

OUT = '/home/claude/m3'
os.makedirs(f'{OUT}/card', exist_ok=True); os.makedirs(f'{OUT}/full', exist_ok=True)
UA = {'User-Agent': 'SmartgestaCatalog/0.1 (tech encyclopedia prototype)'}
API = 'https://commons.wikimedia.org/w/api.php'
S = requests.Session(); S.headers.update(UA)
STATE = f'{OUT}/state.json'
st = json.load(open(STATE)) if os.path.exists(STATE) else {'done': [], 'media': {}}
done = set(st['done'])

BAN = re.compile(r'interior|cockpit|dashboard|engine bay|badge|logo|emblem|detail|wheel|steering|seat|trunk|boot|tail ?light|headlight|rear|back view|grille|plate|screenshot|diagram|chart|graph|scheme|map|box|packaging|manual|keyboard|motherboard|teardown|disassembl|inside|cabin|interieur|innenraum|heck|hinten|museum label|sign|poster|advert|crash|wreck|accident|burn', re.I)
OKLIC = re.compile(r'^(CC0|CC BY|CC-BY|Public domain|PD|Attribution)', re.I)
PORTRAIT_OK = {'phones', 'tablets', 'smartwatches', 'fitness-trackers', 'e-readers', 'pdas', 'robots', 'power-tools', 'headphones'}

last = [0.0]
def get(params, tries=8):
    params = dict(params, format='json', formatversion=2, maxlag=5)
    back = 20
    for t in range(tries):
        w = 1.2 - (time.time() - last[0])
        if w > 0: time.sleep(w)
        last[0] = time.time()
        try:
            r = S.get(API, params=params, timeout=30)
        except Exception as e:
            time.sleep(back); back = min(back * 2, 300); continue
        if r.status_code == 200:
            try: return r.json()
            except Exception: pass
        ra = r.headers.get('retry-after')
        time.sleep(int(ra) if ra and ra.isdigit() else back); back = min(back * 2, 300)
    return None

def fetch(url, tries=6):
    back = 20
    for t in range(tries):
        w = 1.0 - (time.time() - last[0])
        if w > 0: time.sleep(w)
        last[0] = time.time()
        try:
            r = S.get(url, timeout=60)
            if r.status_code == 200 and len(r.content) > 5000: return r.content
        except Exception: pass
        time.sleep(back); back = min(back * 2, 300)
    return None

def strip(html):
    return re.sub(r'<[^>]+>', '', html or '').strip()

def toks(s):
    return [t for t in re.split(r'[^0-9a-zа-я]+', s.lower()) if t and t not in ('the', 'and', 'class', 'series', 'model', 'type')]

def score(cat, brand, name, p):
    ii = (p.get('imageinfo') or [{}])[0]
    title = p['title'][5:]
    if BAN.search(title): return None
    em = ii.get('extmetadata', {})
    lic = strip(em.get('LicenseShortName', {}).get('value'))
    if not OKLIC.match(lic): return None
    if em.get('Restrictions', {}).get('value'): return None
    w, h = ii.get('width', 0), ii.get('height', 0)
    if min(w, h) < 900: return None
    ar = w / h
    if cat in PORTRAIT_OK:
        if not 0.55 <= ar <= 2.0: return None
    elif not 1.15 <= ar <= 2.2: return None
    tl = title.lower()
    nt = toks(name)
    hit = sum(1 for t in nt if t in tl)
    if nt and hit < max(1, len(nt) - 1): return None
    if not any(c.isdigit() for c in name) or True:
        pass
    sc = hit * 10 + min(w, 4000) / 400 + (5 if toks(brand) and toks(brand)[0] in tl else 0)
    return sc, dict(file=title, author=strip(em.get('Artist', {}).get('value'))[:120] or 'unknown', license=lic,
                    license_url=strip(em.get('LicenseUrl', {}).get('value')),
                    page='https://commons.wikimedia.org/wiki/' + urllib.parse.quote(p['title'].replace(' ', '_')),
                    w=w, h=h, tag='front', studio=False, url=re.sub(r'\?.*$','',(ii.get('thumburl') or ii.get('url'))).replace('https://thumb.wikimedia.org/','https://upload.wikimedia.org/'))

def search(q, n=12):
    d = get(dict(action='query', generator='search', gsrsearch=q, gsrnamespace=6, gsrlimit=n,
                 prop='imageinfo', iiprop='url|size|extmetadata', iiurlwidth=1920,
                 iiextmetadatafilter='LicenseShortName|LicenseUrl|Artist|Restrictions'))
    if not d: return None
    return (d.get('query') or {}).get('pages', [])

def cover(im, W, H, ybias=0.5):
    im = ImageOps.exif_transpose(im).convert('RGB')
    return ImageOps.fit(im, (W, H), Image.LANCZOS, centering=(0.5, ybias))

def process(mid, cat, brand, name, qid):
    cands = []
    queries = []
    if qid: queries.append(f'haswbstatement:P180={qid} filetype:bitmap')
    queries.append(f'{brand} {name} filetype:bitmap' if brand.lower() not in name.lower() else f'{name} filetype:bitmap')
    for q in queries:
        pages = search(q)
        if pages is None: return 'err'
        for p in pages:
            r = score(cat, brand, name, p) if not q.startswith('haswb') else score(cat, brand, '', p)
            if r: cands.append(r)
        if len(cands) >= 1: break
    if not cands: return 'none'
    seen = set(); imgs = []
    for sc, info in sorted(cands, key=lambda x: -x[0]):
        if info['file'] in seen: continue
        seen.add(info['file'])
        raw = fetch(info['url'])
        if not raw: continue
        try: im = Image.open(io.BytesIO(raw)); im.load()
        except Exception: continue
        n = len(imgs)
        portrait = im.height > im.width
        if portrait:
            full = ImageOps.exif_transpose(im).convert('RGB'); full.thumbnail((1600, 1600), Image.LANCZOS)
        else:
            full = cover(im, 1600, 900, 0.55)
        full.save(f'{OUT}/full/{mid}_{n}.webp', quality=84)
        if n == 0: cover(im, 640, 360, 0.55 if not portrait else 0.45).save(f'{OUT}/card/{mid}.webp', quality=86)
        info.pop('url'); imgs.append(info)
        if len(imgs) >= 2: break
    if not imgs: return 'none'
    st['media'][mid] = dict(qid=qid, label=f'{brand} {name}', desc='', cat=cat, images=imgs)
    return 'ok'

def main():
    plan = json.load(open(sys.argv[1]))
    t0 = time.time(); stats = {'ok': 0, 'none': 0, 'err': 0}
    for i, (mid, cat, brand, name, qid) in enumerate(plan):
        if mid in done: continue
        r = process(mid, cat, brand, name, qid)
        stats[r] += 1
        print(r, cat, brand, name, flush=True)
        if r != 'err': done.add(mid); st['done'].append(mid)
        if i % 10 == 0:
            json.dump(st, open(STATE + '.tmp', 'w'), ensure_ascii=False); os.replace(STATE + '.tmp', STATE)
            print(time.strftime('%H:%M:%S'), i, len(plan), stats, flush=True)
    json.dump(st, open(STATE, 'w'), ensure_ascii=False)
    print('done', stats, flush=True)

if __name__ == '__main__':
    main()
