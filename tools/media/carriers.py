"""Официальные рендеры Apple из магазинов операторов США (прозрачные PNG, много ракурсов):
- T-Mobile: <Цвет>/…-front|back|left|right image.png — каждый цвет с 4 сторон;
- Verizon: наборы Scene7 *_IMAGESETS (спереди+сзади, сбоку, под углом), формат png-alpha.
Фото подготовлены Apple для продавцов; источник (магазин и ссылка) пишется у каждого кадра.
Запуск: python tools/media/carriers.py MANIFEST.json MODELS.json OUTDIR  → OUTDIR/carriers.json {id:{код_цвета:[{f,src,who,angle}]}}"""
import io, json, os, re, sys, time, urllib.request
import numpy as np, cv2
from PIL import Image
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36"
S7 = "https://ss7.vzw.com/is/image/VerizonWireless/"

def get(u, tries=3):
    for i in range(tries):
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=40)
            return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404, 410): return None
        except Exception:
            pass
        time.sleep(3 * (i + 1))
    return None

def norm(s): return re.sub(r"[^a-z0-9]", "", s.lower())

SLUG = {"iPhone SE (3rd generation)": "apple-iphone-se-3rd-gen", "iPhone SE (2nd generation)": "apple-iphone-se"}
def slug(n, brand="Apple"):
    if n in SLUG: return SLUG[n]
    if brand != "Apple":
        n = re.sub(r"\s+20\d\d$", "", n).replace("+", " plus")
        return re.sub(r"-+", "-", (brand + " " + n).lower().replace(" ", "-")).strip("-")
    n = n.lower().replace("(2nd generation)", "2020").replace("(3rd generation)", "2022")
    return "apple-" + re.sub(r"-+", "-", n.replace(" ", "-")).strip("-")

def colour_code(word, cols):
    """word (из имени файла магазина) → код цвета модели или None (если цвета модели неизвестны — код из названия цвета)."""
    w = norm(word)
    if cols.get("_open"):
        cols.setdefault(w, {"name": word.strip().title(), "_new": True}); return w
    for k, v in cols.items():
        if w in (norm(k), norm(v.get("name", ""))): return k
    for k, v in cols.items():          # «blacktitanium» ~ «black-titanium», «productred» ~ «red»
        nk, nn = norm(k), norm(v.get("name", ""))
        if w and (w in nn or nn in w or w in nk or nk in w) and min(len(w), len(nn or nk)) >= 3: return k
    return None

def good_cutout(im):
    """Прозрачный PNG: 1–2 аппарата целиком (не ряд цветов, не крупный план, не срезанный краем)."""
    a = np.array(im.convert("RGBA"))[..., 3]
    if a.min() > 10: return False
    m = cv2.morphologyEx((a > 40).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    comps = [st[i] for i in range(1, n)]
    if not comps: return False
    big = max(c[4] for c in comps); comps = [c for c in comps if c[4] > big * 0.10]
    if len(comps) > 2: return False
    return True        # срезанные краем крупные планы отсеет press_pack2 (у целого аппарата углы скруглены)

def save(im, path):
    im = im.convert("RGBA"); s = 1800 / max(im.size)
    if s < 1: im = im.resize((int(im.size[0] * s), int(im.size[1] * s)), Image.LANCZOS)
    p = int(max(im.size) * 0.04)        # Verizon обрезает впритык — добавляем прозрачные поля
    c = Image.new("RGBA", (im.size[0] + 2 * p, im.size[1] + 2 * p), (0, 0, 0, 0)); c.paste(im, (p, p)); im = c
    im.save(path, "WEBP", lossless=True)

def tmobile(m, cols, out, res):
    page = f"https://www.t-mobile.com/cell-phone/{slug(m['name'], m.get('brand', 'Apple'))}"
    h = get(page)
    if not h: return 0
    h = h.decode("utf8", "ignore")
    urls = sorted(set(re.findall(r"https://cdn\.tmobile\.com/content/dam/t-mobile/en-p/cell-phones/[a-z-]+/[^\"'\s]+?-(?:front|back|left|right)image\.png", h)))
    if not urls:
        urls = ["https://cdn.tmobile.com" + u for u in sorted(set(re.findall(r"/content/dam/t-mobile/en-p/cell-phones/[a-z-]+/[^\"'\s]+?-(?:front|back|left|right)image\.png", h)))]
    known = {}
    for u in urls:
        mm = re.search(r"/cell-phones/([a-z-]+/[^/]+)/([^/]+)/([^/]+?)-(front|back|left|right)image\.png", u)
        if mm: known[(mm.group(1), mm.group(2))] = mm.group(3)
    n = 0
    folders = {k[0] for k in known}
    tried = set()
    for (fold, col), pre in list(known.items()):
        tried.add(norm(col))
    # цвета, которых нет на странице: пробуем папки по названию цвета (Midnight, Space-Black, PRODUCT-RED…)
    for fold in folders:
        sample = next(v for (f, c), v in known.items() if f == fold)
        mprefix = sample.rsplit("-", 1)[0] if False else None
        for k, v in list(cols.items()):
            if k == "_open" or v.get("_new"): continue
            nm = v.get("name", k)
            for c in {nm.replace(" ", "-"), nm.replace(" ", ""), nm.title().replace(" ", "-"), "PRODUCT-RED" if "red" in nm.lower() else nm}:
                if norm(c) in tried: continue
                u = f"https://cdn.tmobile.com/content/dam/t-mobile/en-p/cell-phones/{fold}/{c}/{fold.split("/")[-1]}-{c}-frontimage.png"
                if get(u):
                    known[(fold, c)] = f"{fold}-{c}"; tried.add(norm(c)); break
    for (fold, col), pre in known.items():
        code = colour_code(col.replace("-", " "), cols)
        if not code: print("  tm: цвет не узнан", m["name"], col); continue
        for side in ("front", "back", "left", "right"):
            u = f"https://cdn.tmobile.com/content/dam/t-mobile/en-p/cell-phones/{fold}/{col}/{pre}-{side}image.png"
            b = get(u)
            if not b: continue
            try: im = Image.open(io.BytesIO(b))
            except Exception: continue
            if not good_cutout(im): continue
            f = f"{out}/{m['id']}/{code}-tm-{side}.webp"; save(im, f)
            res.setdefault(str(m["id"]), {}).setdefault(code, []).append({"f": f, "src": u, "who": "T-Mobile (рендер Apple)", "page": page, "angle": side})
            n += 1
    return n

def verizon(m, cols, out, res):
    page = f"https://www.verizon.com/smartphones/{slug(m['name'], m.get('brand', 'Apple'))}/"
    h = get(page)
    if not h: return 0
    h = h.decode("utf8", "ignore")
    sets = sorted(set(re.findall(r"VerizonWireless/([a-z0-9-]+)_IMAGESETS", h)))
    n = 0
    base = slug(m["name"], m.get("brand", "Apple"))
    for s in sets:
        if not s.startswith(base + "-"): continue
        rest = s[len(base) + 1:]
        if re.match(r"(pro|max|plus|mini|e)\b", rest) and not base.endswith(rest.split("-")[0]): continue   # чужая модель (17 → 17-pro)
        rest = re.sub(r"^\d+(gb|tb)-", "", rest); rest = re.sub(r"-(prepaid|cpo|certified.*)", "", rest)
        rest = re.sub(r"-[a-z0-9]{5,}ll-a.*$|-[a-z]$", "", rest)
        rest = re.sub(r"-?sm-?[a-z]?\d{3}.*$|-?sms?\d{3}.*$|-?sm[a-z]\d{3}.*$", "", rest).strip("-")
        if not rest or rest in ("eco", "prepaid", "cpo", "a", "b") or re.search(r"\d", rest): continue
        code = colour_code(rest.replace("-", " "), cols)
        if not code: print("  vz: цвет не узнан", m["name"], rest); continue
        js = get(S7 + s + "_IMAGESETS?req=set,json")
        if not js: continue
        names = re.findall(r'"i":\{"n":"VerizonWireless/([^"]+)"', js.decode("utf8", "ignore"))
        for nm in names:
            u = S7 + nm + "?fmt=png-alpha&hei=1800"
            b = get(u)
            if not b: continue
            try: im = Image.open(io.BytesIO(b))
            except Exception: continue
            if not good_cutout(im): continue
            f = f"{out}/{m['id']}/{code}-vz-{nm[-1]}.webp"
            if os.path.exists(f): continue
            save(im, f)
            res.setdefault(str(m["id"]), {}).setdefault(code, []).append({"f": f, "src": S7 + nm, "who": "Verizon (рендер Apple)", "page": page, "angle": "vz-" + nm[-1]})
            n += 1
    return n

NEWC = {}
def main():
    man, models, out = sys.argv[1:4]
    M = json.load(open(man)); L = json.load(open(models))
    only = set(os.environ.get("ONLY", "").split()) - {""}
    res = {}
    for m in L:
        k = str(m["id"])
        if only and k not in only: continue
        cols = (M.get(k) or {}).get("colors") or {}
        cols = {c: v for c, v in cols.items() if not v.get("press")}
        if not cols: cols = {"_open": True}
        os.makedirs(f"{out}/{k}", exist_ok=True)
        a = tmobile(m, cols, out, res); b = verizon(m, cols, out, res)
        if cols.get("_open"): NEWC[k] = {c: v["name"] for c, v in cols.items() if c != "_open"}
        print(k, m["name"], "T-Mobile", a, "Verizon", b, {c: len(v) for c, v in res.get(k, {}).items()}, flush=True)
    old = json.load(open(f"{out}/carriers.json")) if os.path.exists(f"{out}/carriers.json") else {}
    old.update(res)
    json.dump(NEWC, open(f"{out}/colours_new.json", "w"), ensure_ascii=False, indent=1)
    json.dump(old, open(f"{out}/carriers.json", "w"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
