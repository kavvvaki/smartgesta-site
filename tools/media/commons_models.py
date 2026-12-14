"""Фото моделей с Wikimedia Commons (третий источник после сайта производителя и пресс-центров).
Категория модели + подкатегории 1 уровня; только CC0/PD/CC BY/CC BY-SA; автор и лицензия сохраняются.
Сцены (магазины, улицы, витрины, скриншоты, логотипы) отбрасываются по названию; остальное потом строго режет press_pack2 (только ровный фон, целиком).
  python tools/media/commons_models.py MODELS_JSON OUT_DIR   (MODELS_JSON: [{id, name, cats:[...]}])"""
import json, os, re, sys, time, urllib.parse, urllib.request, html
UA = {"User-Agent": "SmartgestaBot/1.0 (https://github.com/kavvvaki/smartgesta-site)"}
API = "https://commons.wikimedia.org/w/api.php?"
def api(**p):
    p["format"] = "json"
    for i in range(4):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(API + urllib.parse.urlencode(p), headers=UA), timeout=40))
        except Exception: time.sleep(3 * (i + 1))
    return {}
BAD = re.compile(r"shop|store|mall|street|display|market|kiosk|wordmark|logo|screenshot|screen ?shot|\.svg|\.gif|\.pdf|\.webm|\.ogv|box|packag|"
                 r"keynote|event|launch|queue|crowd|case|cover|teardown|disassembl|inside|board|logic|chip|camera ?sample|shot on|taken with|"
                 r"comparison|vs\.?|collage|HK |廣場|商場|ad\b|billboard|poster", re.I)
OKLIC = re.compile(r"^(CC0|Public domain|PD|CC BY(-SA)? [0-9.]+|CC BY(-SA)?)", re.I)
def members(cat, depth=1):
    out, sub = [], []
    cont = {}
    while True:
        r = api(action="query", list="categorymembers", cmtitle="Category:" + cat, cmlimit=500, cmtype="file|subcat", **cont)
        for m in r.get("query", {}).get("categorymembers", []):
            (sub if m["ns"] == 14 else out).append(m["title"])
        if "continue" not in r: break
        cont = {"cmcontinue": r["continue"]["cmcontinue"]}
    if depth:
        for s in sub:
            if BAD.search(s): continue
            out += members(s.split(":", 1)[1], depth - 1)
    return out
def main():
    models = json.load(open(sys.argv[1])); od = sys.argv[2]; os.makedirs(od, exist_ok=True)
    man = {}
    for m in models:
        titles = []
        for c in m["cats"]: titles += members(c)
        titles = [t for t in dict.fromkeys(titles) if not BAD.search(t)]
        d = os.path.join(od, str(m["id"])); os.makedirs(d, exist_ok=True); imgs = []
        for i in range(0, len(titles), 40):
            r = api(action="query", titles="|".join(titles[i:i + 40]), prop="imageinfo", iiprop="url|size|extmetadata|mime", iiurlwidth=2000)
            for p in r.get("query", {}).get("pages", {}).values():
                ii = (p.get("imageinfo") or [{}])[0]; em = ii.get("extmetadata", {})
                lic = em.get("LicenseShortName", {}).get("value", "")
                if not OKLIC.search(lic) or ii.get("mime") not in ("image/jpeg", "image/png", "image/webp"): continue
                if min(ii.get("width", 0), ii.get("height", 0)) < 700: continue
                artist = re.sub(r"<[^>]+>", "", html.unescape(em.get("Artist", {}).get("value", ""))).strip()[:80]
                fn = f"c{len(imgs)}." + ("png" if ii["mime"] == "image/png" else "jpg")
                try:
                    data = urllib.request.urlopen(urllib.request.Request(ii.get("thumburl") or ii["url"], headers=UA), timeout=60).read()
                except Exception as e: print("dl fail", p["title"], e); continue
                open(os.path.join(d, fn), "wb").write(data)
                imgs.append({"f": f"{m['id']}/{fn}", "src": ii["descriptionurl"], "author": artist, "lic": lic, "title": p["title"], "angle": "commons"})
                time.sleep(0.5)
        man[str(m["id"])] = imgs
        print(m["name"], len(titles), "→", len(imgs), flush=True)
    json.dump(man, open(os.path.join(od, "manifest.json"), "w"), ensure_ascii=False, indent=1)
if __name__ == "__main__":
    main()
