"""Пресс-снимки Samsung Newsroom (news.samsung.com): страницы тегов моделей → статьи → картинки.
Берём только «предметные» снимки: однотонный светлый фон по краям (их потом вырезает BiRefNet). Баннеры с текстом и интерьеры отбрасываются.
python tools/media/newsroom.py MODELS.json OUTDIR   (MODELS = [{id, name}])"""
import io, json, os, re, sys, time, urllib.request
from PIL import Image
import numpy as np
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36"}
REG = ["in", "global", "uk", "my", "za", "ph", "sg", "au", "us"]
def get(u, binary=False):
    for i in range(2):
        try:
            b = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40).read()
            return b if binary else b.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (403, 404): return b"" if binary else ""
        except Exception: pass
        time.sleep(2)
    return b"" if binary else ""
def plain_bg(im):
    a = np.asarray(im.convert("RGB").resize((200, 200)), dtype=np.int16)
    edge = np.concatenate([a[:6].reshape(-1, 3), a[-6:].reshape(-1, 3), a[:, :6].reshape(-1, 3), a[:, -6:].reshape(-1, 3)])
    return edge.std(axis=0).max() < 10 and edge.mean() > 170
def slug(n): return re.sub(r"[^a-z0-9]+", "-", ("galaxy " + n.lower().replace("galaxy ", "").replace("+", " plus")).strip()).strip("-")
M = json.load(open(sys.argv[1])); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
man = json.load(open(f"{OUT}/manifest.json")) if os.path.exists(f"{OUT}/manifest.json") else {}
for m in M:
    mid = str(m["id"])
    if mid in man: continue
    sl = slug(re.sub(r"\s*\(.*\)", "", m["name"])); arts = []
    for r in REG:
        h = get(f"https://news.samsung.com/{r}/tag/{sl}")
        arts += [(r, a) for a in sorted(set(re.findall(rf"https://news\.samsung\.com/{r}/[a-z0-9-]{{25,}}", h))) if "/tag/" not in a]
        if len(arts) >= 6: break
    imgs = []; seen = set()
    for r, a in arts[:8]:
        h = get(a)
        for u in sorted(set(re.findall(r"https://img\.global\.news\.samsung\.com/[^\"'?\s]+\.(?:jpg|jpeg|png)", h))):
            base = re.sub(r"-\d+x\d+(?=\.\w+$)", "", u)
            if base in seen or re.search(r"(?i)(logo|banner|thumb|icon|kv|lifestyle|event|launch|offer|sale|ceo|interview)", base): continue
            seen.add(base); b = get(base, True)
            if len(b) < 20000: continue
            try: im = Image.open(io.BytesIO(b))
            except Exception: continue
            if min(im.size) < 700 or not plain_bg(im): continue
            os.makedirs(f"{OUT}/{mid}", exist_ok=True); fn = f"{OUT}/{mid}/{len(imgs):03d}.{base.rsplit('.', 1)[1]}"
            open(fn, "wb").write(b); imgs.append({"f": fn, "src": base, "page": a})
    man[mid] = {"name": m["name"], "tag": sl, "articles": [a for _, a in arts[:8]], "imgs": imgs}
    print(mid, m["name"], "статей", len(arts), "снимков", len(imgs), flush=True)
    json.dump(man, open(f"{OUT}/manifest.json", "w"), ensure_ascii=False, indent=1)
