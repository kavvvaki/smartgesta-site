"""Характеристики из инфобокса англ. Википедии + свободные фото Wikimedia Commons для моделей из сидов data/seed/vehicles/*.json.
Работает в GitHub Actions (нужен доступ к en.wikipedia.org и commons.wikimedia.org).
  python tools/vehicles/wp_infobox.py OUT_DIR [CAT ...]
Выход:
  OUT/wp_specs.json   {key: {"title","url","specs":{...},"raw":{...}}}  key = "<cat>|<brand>|<name>"
  OUT/manifest.json   формат веток presskit-*: {key: {name, brand, found, page, colors:{"commons":{name,imgs:[{f,src,author,license,file}]}}, rights}}
  OUT/<brand>/<slug>/c-<n>.webp
Фото: только файлы с Commons (свободные лицензии), автор и лицензия на каждом; пропускаем салон, двигатель, логотипы, SVG.
Характеристики берём только из статей о конкретной модели/поколении (basis=introduced из списка «Cars introduced in»)."""
import glob, io, json, os, re, sys, time, urllib.parse, urllib.request
from PIL import Image
UA = {"User-Agent": "SmartgestaBot/1.0 (https://github.com/kavvvaki/smartgesta-site; catalog research)"}
WP = "https://en.wikipedia.org/w/api.php"; CM = "https://commons.wikimedia.org/w/api.php"
OUT = sys.argv[1]; CATS = set(sys.argv[2:]) or {"cars", "vans"}
MAXIMG = int(os.environ.get("MAXIMG", "6"))
BAD = re.compile(r"interior|innenraum|cockpit|dashboard|engine|motor\b|logo|badge|emblem|wheel|seat|trunk|boot|\.svg$|map|diagram|plant|factory|"
                 r"steering|console|display|screen|headlight|taillight|rim|charging port|grille|detail|concept|prototype|race|rally", re.I)

def api(url, **p):
    p.update(format="json", formatversion="2")
    for i in range(5):
        try:
            req = urllib.request.Request(url + "?" + urllib.parse.urlencode(p), headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r: return json.load(r)
        except Exception as e:
            print("retry", e); time.sleep(3 * (i + 1))
    return {}

def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60] or "x"

def clean(v):
    v = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", "", v, flags=re.S)
    v = re.sub(r"<br\s*/?>", "; ", v)
    v = re.sub(r"\{\{(?:ubl|unbulleted list|plainlist|flatlist)\s*\|", "", v, flags=re.I)
    v = re.sub(r"\{\{convert\|([\d.,]+)\|([a-z]+)[^}]*\}\}", r"\1 \2", v, flags=re.I)
    v = re.sub(r"\{\{(?:nowrap|nobr)\|([^}]*)\}\}", r"\1", v, flags=re.I)
    v = re.sub(r"\{\{[^{}]*\}\}", "", v)
    v = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", v)
    v = re.sub(r"'''?|<[^>]+>|\}\}|\{\{", "", v)
    v = re.sub(r"\s*\*\s*", "; ", v)
    v = re.sub(r"(;\s*)+", "; ", v).strip(" ;|\n")
    return v[:400]

def infobox(text):
    m = re.search(r"\{\{\s*Infobox (automobile|truck|motorcycle|bus|vehicle)", text, re.I)
    if not m: return {}
    i, depth, start = m.start(), 0, m.start()
    while i < len(text):
        if text.startswith("{{", i): depth += 1; i += 2; continue
        if text.startswith("}}", i):
            depth -= 1; i += 2
            if depth == 0: break
            continue
        i += 1
    body = text[start + 2:i - 2]
    fields, cur, d, buf = {}, None, 0, ""
    for part in re.split(r"(\{\{|\}\}|\[\[|\]\]|\|)", body):
        if part in ("{{", "[["): d += 1
        elif part in ("}}", "]]"): d -= 1
        if part == "|" and d == 0:
            if "=" in buf:
                k, v = buf.split("=", 1); fields[k.strip().lower()] = v.strip()
            buf = ""; continue
        buf += part
    if "=" in buf:
        k, v = buf.split("=", 1); fields[k.strip().lower()] = v.strip()
    return fields

def num(raw, unit):
    for m in re.finditer(r"\{\{convert\|([\d.,]+)\|([a-z]+)", raw, re.I):
        n, u = float(m.group(1).replace(",", "")), m.group(2).lower()
        if unit == "mm":
            k = {"mm": 1, "cm": 10, "m": 1000, "in": 25.4}.get(u)
        elif unit == "kg":
            k = {"kg": 1, "t": 1000, "lb": .4536}.get(u)
        elif unit == "km":
            k = {"km": 1, "mi": 1.609344}.get(u)
        else: k = None
        if k: return round(n * k)
    m = re.search(r"([\d][\d,.]*)\s*(mm|kg|km)\b", raw)
    if m and m.group(2) == unit: return round(float(m.group(1).replace(",", "")))
    return None

def main():
    models = []
    for p in sorted(glob.glob("data/seed/vehicles/*.json")):
        for m in json.load(open(p)).get("models", []):
            if m["cat"] in CATS and "en.wikipedia.org/wiki/" in m["url"]:
                models.append(m)
    os.makedirs(OUT, exist_ok=True)
    specs = json.load(open(f"{OUT}/wp_specs.json")) if os.path.exists(f"{OUT}/wp_specs.json") else {}
    man = json.load(open(f"{OUT}/manifest.json")) if os.path.exists(f"{OUT}/manifest.json") else {}
    todo = [m for m in models if f"{m['cat']}|{m['brand']}|{m['name']}" not in specs]
    print(len(models), "models,", len(todo), "to do")
    for i in range(0, len(todo), 40):
        batch = todo[i:i + 40]
        titles = {urllib.parse.unquote(m["url"].split("/wiki/", 1)[1]).replace("_", " "): m for m in batch}
        r = api(WP, action="query", prop="revisions|pageimages|images", rvprop="content", rvslots="main", rvsection="0",
                piprop="name", imlimit="max", redirects="1", titles="|".join(titles))
        q = r.get("query", {}); red = {x["from"]: x["to"] for x in q.get("redirects", []) + q.get("normalized", [])}
        pages = {p["title"]: p for p in q.get("pages", [])}
        for t, m in titles.items():
            key = f"{m['cat']}|{m['brand']}|{m['name']}"
            p = pages.get(red.get(red.get(t, t), red.get(t, t)), {})
            if not p or p.get("missing"):
                specs[key] = {"title": t, "url": m["url"], "missing": True}; continue
            text = p.get("revisions", [{}])[0].get("slots", {}).get("main", {}).get("content", "")
            f = infobox(text); s = {}
            if m.get("basis", "introduced") == "introduced" or "(" in t:
                for k, u in (("length", "mm"), ("width", "mm"), ("height", "mm"), ("wheelbase", "mm")):
                    if f.get(k): v = num(f[k], "mm"); s[f"{k}_mm"] = v if v else None
                w = f.get("weight") or f.get("curb_weight") or f.get("kerb_weight")
                if w: s["mass_kg"] = num(w, "kg")
                er = f.get("electric_range") or f.get("range")
                if er: s["range_km"] = num(er, "km")
                for k, sk in (("engine", "engine"), ("transmission", "transmission"), ("layout", "layout"), ("body_style", "body_style"),
                              ("production", "production"), ("assembly", "assembly"), ("class", "vehicle_class"), ("battery", "battery"),
                              ("motor", "electric_motor"), ("platform", "platform"), ("designer", "designer")):
                    if f.get(k): s[sk] = clean(f[k])
            s = {k: v for k, v in s.items() if v not in (None, "")}
            specs[key] = {"title": p["title"], "url": "https://en.wikipedia.org/wiki/" + urllib.parse.quote(p["title"].replace(" ", "_")), "specs": s}
            # фото
            main = p.get("pageimage"); files = [main] if main else []
            toks = [w.lower() for w in re.findall(r"[A-Za-z0-9]+", m["name"]) if len(w) > 1]
            for im in p.get("images", []):
                fn = im["title"].split(":", 1)[1]
                if fn not in files and toks and all(tk in fn.lower() for tk in toks[:2]): files.append(fn)
            files = [x for x in files if x and not BAD.search(x)][:MAXIMG * 2]
            if not files:
                man[key] = {"name": m["name"], "brand": m["brand"], "found": False}; continue
            ii = api(CM, action="query", prop="imageinfo", iiprop="url|extmetadata|size", iiurlwidth="1600",
                     titles="|".join("File:" + x for x in files)).get("query", {}).get("pages", [])
            imgs = []
            for fp in ii:
                if fp.get("missing") or not fp.get("imageinfo"): continue
                inf = fp["imageinfo"][0]; md = inf.get("extmetadata", {})
                lic = md.get("LicenseShortName", {}).get("value", "")
                author = re.sub(r"<[^>]+>", "", md.get("Artist", {}).get("value", "")).strip()[:120]
                if not lic or "fair use" in lic.lower() or inf.get("width", 0) < 900: continue
                n = len(imgs); rel = f"{slug(m['brand'])}/{slug(m['name'])}/c-{n}.webp"
                try:
                    req = urllib.request.Request(inf.get("thumburl") or inf["url"], headers=UA)
                    with urllib.request.urlopen(req, timeout=60) as r: im = Image.open(io.BytesIO(r.read())).convert("RGB")
                    os.makedirs(os.path.dirname(f"{OUT}/{rel}"), exist_ok=True)
                    im.save(f"{OUT}/{rel}", "WEBP", quality=86)
                except Exception as e:
                    print("img err", fp["title"], e); continue
                imgs.append({"f": rel, "src": inf.get("descriptionurl", ""), "file": fp["title"], "author": author, "license": lic,
                             "w": im.width, "h": im.height, "main": fp["title"].split(":", 1)[1] == main})
                if len(imgs) >= MAXIMG: break
                time.sleep(.3)
            imgs.sort(key=lambda x: not x["main"])
            man[key] = {"name": m["name"], "brand": m["brand"], "year": m["year"], "found": bool(imgs), "page": specs[key]["url"],
                        "colors": {"commons": {"name": "Wikimedia Commons", "imgs": imgs}} if imgs else {},
                        "rights": "Wikimedia Commons (автор и лицензия у каждого снимка)", "source_type": "commons"}
        json.dump(specs, open(f"{OUT}/wp_specs.json", "w"), ensure_ascii=False, indent=1)
        json.dump(man, open(f"{OUT}/manifest.json", "w"), ensure_ascii=False, indent=1)
        print(i + len(batch), "/", len(todo), "photos:", sum(1 for v in man.values() if v.get("found")))
        time.sleep(1)

if __name__ == "__main__":
    main()
