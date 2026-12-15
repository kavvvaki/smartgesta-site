"""Фото моделей с Wikimedia Commons (запуск в GitHub Actions). Только свободные лицензии (CC0, PD, CC BY, CC BY-SA),
с автором и ссылкой на страницу файла. Ищем категорию «Samsung Galaxy <модель>» и её подкатегории (1 уровень).
python tools/media/commons_models.py MODELS.json OUT"""
import json, os, re, sys, time, urllib.parse, urllib.request
UA = {"User-Agent": "SmartgestaBot/1.0 (https://github.com/kavvvaki/smartgesta-site; device encyclopedia)"}
API = "https://commons.wikimedia.org/w/api.php?format=json&"
def q(params):
    for i in range(4):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(API + urllib.parse.urlencode(params), headers=UA), timeout=60).read())
        except Exception: time.sleep(5 * (i + 1))
    return {}
OK = re.compile(r"(?i)^(cc0|public domain|pd|cc by(-sa)? [1-4]\.0|cc by(-sa)? 2\.5|cc by(-sa)? 3\.0)")
M = json.load(open(sys.argv[1])); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True); res = {}
for m in M:
    name = re.sub(r"\s*\(.*\)", "", m["name"]); cats = [f"Category:Samsung {name}"]
    sub = q({"action": "query", "list": "categorymembers", "cmtitle": cats[0], "cmtype": "subcat", "cmlimit": 50})
    cats += [c["title"] for c in sub.get("query", {}).get("categorymembers", [])][:6]
    files = []
    for c in cats:
        r = q({"action": "query", "generator": "categorymembers", "gcmtitle": c, "gcmtype": "file", "gcmlimit": 50,
               "prop": "imageinfo", "iiprop": "url|extmetadata|size|mime", "iiurlwidth": 2000})
        for p in r.get("query", {}).get("pages", {}).values():
            ii = (p.get("imageinfo") or [{}])[0]; md = ii.get("extmetadata", {})
            lic = re.sub("<[^>]+>", "", md.get("LicenseShortName", {}).get("value", ""))
            if ii.get("mime") not in ("image/jpeg", "image/png") or not OK.match(lic) or min(ii.get("width", 0), ii.get("height", 0)) < 800: continue
            files.append({"title": p["title"], "url": ii.get("thumburl") or ii["url"], "page": ii.get("descriptionurl"), "license": lic,
                          "ext": "png" if ii.get("mime") == "image/png" else "jpg", "author": re.sub("<[^>]+>", "", md.get("Artist", {}).get("value", "")).strip()[:120], "cat": c})
        time.sleep(1)
    got = []
    for k, f in enumerate(files[:20]):
        fn = f"{OUT}/{m['id']}/{k:03d}.{f['ext']}"; os.makedirs(os.path.dirname(fn), exist_ok=True)
        try:
            open(fn, "wb").write(urllib.request.urlopen(urllib.request.Request(f["url"], headers=UA), timeout=60).read())
            f["f"] = fn; got.append(f)
        except Exception as e: print("fail", f["url"], e)
        time.sleep(1)
    res[str(m["id"])] = {"name": m["name"], "files": got}
    print(m["id"], m["name"], "файлов", len(got), flush=True)
json.dump(res, open(f"{OUT}/commons.json", "w"), ensure_ascii=False, indent=1)
