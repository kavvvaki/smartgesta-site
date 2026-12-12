"""Настоящие фото моделей из Wikidata + Wikimedia Commons (только свободные лицензии, с автором).

Вход:  media/wanted.json  — [{id, cat, brand, name, year}]
Выход: out/media.json     — {model_id: {qid, label, images:[{file, author, license, license_url, page, w, h}]}}
       out/card/<id>.webp — 420 px, для карточек
       out/full/<id>_<n>.webp — 1000 px, для витрины (главное фото + до 4 из категории Commons)
Работает в GitHub Actions (из чата сеть к Wikimedia закрыта).
"""
import json, re, time, io, sys, os, html, concurrent.futures as cf
import requests
from PIL import Image

UA = {"User-Agent": "SmartgestaBot/0.1 (https://github.com/soavtorapp-art/smartgesta; encyclopedia of technology) requests"}
WD = "https://www.wikidata.org/w/api.php"
CM = "https://commons.wikimedia.org/w/api.php"
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
LIMIT_MIN = float(os.environ.get("LIMIT_MIN", "80"))
T0 = time.time()
os.makedirs(f"{OUT}/card", exist_ok=True); os.makedirs(f"{OUT}/full", exist_ok=True)
S = requests.Session(); S.headers.update(UA)

KW = {
 "phones": r"phone|smartphone|mobile", "tablets": r"tablet", "smartwatches": r"watch", "laptops": r"laptop|notebook|computer|macbook|chromebook",
 "gpus": r"graphics|gpu|video card|graphics card", "cpus": r"processor|cpu|microprocessor|apu", "mobile-chips": r"system on a chip|soc|processor|chip",
 "monitors": r"monitor|display", "cars": r"car|automobile|vehicle|suv|sedan|hatchback|roadster|coupe|crossover|pickup|model",
 "motorcycles": r"motorcycle|motorbike|scooter|bike", "trucks": r"truck|lorry|vehicle", "buses": r"bus|coach", "vans": r"van|vehicle|minibus",
 "aircraft": r"aircraft|airliner|airplane|aeroplane|plane|jet|fighter|trainer", "helicopters": r"helicopter", "drones": r"drone|unmanned|uav|quadcopter",
 "boats-yachts": r"boat|yacht|ship|vessel|catamaran", "rail": r"locomotive|train|railcar|multiple unit|tram", "tractors": r"tractor",
 "excavators": r"excavator", "cameras": r"camera", "mining-trucks": r"truck|dump|hauler", "combines": r"combine|harvester",
}
BRAND_FIX = {"LG Electronics": "LG", "Alcatel Mobile": "Alcatel", "Tecno Mobile": "Tecno", "itel Mobile": "itel", "BLU Products": "BLU"}
FREE = re.compile(r"^(cc0|public domain|pd|cc[ -]by(-sa)?[ -]?\d|cc by(-sa)? \d|cc-by|attribution|gfdl|fal|free art)", re.I)
BAD_FILE = re.compile(r"\.(svg|gif|tif|tiff|pdf|webm|ogv|ogg|djvu)$|logo|icon|diagram|map|chart|screenshot|interface|box|packaging", re.I)

def norm(s): return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()

def get(url, params, tries=4):
    for i in range(tries):
        try:
            r = S.get(url, params=params, timeout=30)
            if r.status_code == 429 or r.status_code >= 500: time.sleep(2 + i * 3); continue
            return r.json()
        except Exception:
            time.sleep(2 + i * 2)
    return {}

def find_item(w):
    brand = BRAND_FIX.get(w["brand"], w["brand"])
    name = w["name"]
    full = name if norm(name).startswith(norm(brand)) else f"{brand} {name}"
    targets = {norm(full), norm(f"{brand} {name}")}
    if w["cat"] in ("cars", "motorcycles", "trucks", "buses", "vans", "gpus", "cpus"): targets.add(norm(name)) if len(norm(name)) > 5 else None
    kw = re.compile(KW.get(w["cat"], r"."), re.I)
    for query in (full, name):
        d = get(WD, dict(action="wbsearchentities", search=query, language="en", uselang="en", type="item", limit=7, format="json"))
        for hit in d.get("search", []):
            mt = norm((hit.get("match") or {}).get("text", "")); lb = norm(hit.get("label", ""))
            desc = hit.get("description", "") or ""
            if (mt in targets or lb in targets) and kw.search(desc):
                return hit["id"], hit.get("label", ""), desc
    return None

def claims(qid):
    d = get(WD, dict(action="wbgetentities", ids=qid, props="claims", format="json"))
    c = d.get("entities", {}).get(qid, {}).get("claims", {})
    val = lambda p: [x["mainsnak"]["datavalue"]["value"] for x in c.get(p, []) if x.get("mainsnak", {}).get("datavalue")]
    return val("P18"), (val("P373") or [None])[0]

def cat_files(category, n):
    d = get(CM, dict(action="query", list="categorymembers", cmtitle="Category:" + category, cmtype="file", cmlimit=40, format="json"))
    files = [m["title"][5:] for m in d.get("query", {}).get("categorymembers", []) if not BAD_FILE.search(m["title"])]
    return files[:n]

def strip(s): return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()

def info(files, width):
    out = {}
    for i in range(0, len(files), 40):
        chunk = files[i:i + 40]
        d = get(CM, dict(action="query", titles="|".join("File:" + f for f in chunk), prop="imageinfo",
                         iiprop="url|extmetadata|size|mime", iiurlwidth=width, format="json"))
        norm_map = {x["to"]: x["from"] for x in d.get("query", {}).get("normalized", [])}
        for p in d.get("query", {}).get("pages", {}).values():
            ii = (p.get("imageinfo") or [None])[0]
            if not ii or ii.get("mime") not in ("image/jpeg", "image/png", "image/webp"): continue
            em = ii.get("extmetadata", {})
            lic = strip(em.get("LicenseShortName", {}).get("value", ""))
            if not FREE.search(lic): continue
            title = norm_map.get(p["title"], p["title"])[5:]
            out[title] = dict(file=title, thumb=ii.get("thumburl"), author=strip(em.get("Artist", {}).get("value", ""))[:120] or "неизвестен",
                              license=lic, license_url=em.get("LicenseUrl", {}).get("value", ""), page=ii.get("descriptionurl"), w=ii.get("width"), h=ii.get("height"))
    return out

def save(url, path, width, q):
    try:
        r = S.get(url, timeout=60)
        if r.status_code != 200: return False
        im = Image.open(io.BytesIO(r.content)).convert("RGB")
        if im.width > width: im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
        im.save(path, "WEBP", quality=q, method=5)
        return True
    except Exception:
        return False

def work(w):
    if (time.time() - T0) / 60 > LIMIT_MIN: return None
    hit = find_item(w)
    if not hit: return None
    qid, label, desc = hit
    p18, ccat = claims(qid)
    files = [f for f in p18 if not BAD_FILE.search(f)][:1]
    extra_n = 4 if (w.get("year") or 0) >= 2012 or w["cat"] in ("cars", "motorcycles", "aircraft", "helicopters", "boats-yachts", "rail") else 2
    if ccat: files += [f for f in cat_files(ccat, extra_n + 3) if f not in files]
    if not files: return None
    meta = info(files[:extra_n + 1], 1000)
    imgs = [meta[f] for f in files if f in meta][:extra_n + 1]
    if not imgs: return None
    ok = []
    for n, im in enumerate(imgs):
        if save(im["thumb"], f"{OUT}/full/{w['id']}_{n}.webp", 1000, 70):
            if n == 0: save(im["thumb"], f"{OUT}/card/{w['id']}.webp", 420, 66)
            im.pop("thumb"); ok.append(im)
    if not ok: return None
    return str(w["id"]), dict(qid=qid, label=label, desc=desc, cat=w["cat"], images=ok)

def main():
    wanted = json.load(open("media/wanted.json"))
    res = {}
    done = 0
    with cf.ThreadPoolExecutor(6) as ex:
        for r in ex.map(work, wanted):
            done += 1
            if r: res[r[0]] = r[1]
            if done % 200 == 0:
                print(f"{done}/{len(wanted)} found {len(res)} t={int(time.time()-T0)}s", flush=True)
                json.dump(res, open(f"{OUT}/media.json", "w"), ensure_ascii=False)
    json.dump(res, open(f"{OUT}/media.json", "w"), ensure_ascii=False)
    print("done", len(res))

if __name__ == "__main__":
    main()
