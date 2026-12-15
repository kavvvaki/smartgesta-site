"""Сырые статьи Википедии (англ.) по каждой модели — для характеристик из инфобокса. Запуск в GitHub Actions.
python tools/site/wiki_models_fetch.py MODELS.json OUTDIR   (MODELS = [{id, name}])"""
import json, os, re, sys, time, urllib.request, urllib.parse
BOT = {"User-Agent": "SmartgestaBot/1.0 (https://github.com/kavvvaki/smartgesta-site; catalog of devices since 2020)"}
M = json.load(open(sys.argv[1])); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
def raw(t):
    u = f"https://en.wikipedia.org/w/index.php?title={urllib.parse.quote(t.replace(' ', '_'))}&action=raw"
    for i in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=BOT), timeout=60).read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404: return ""
        except Exception: pass
        time.sleep(5 * (i + 1))
    return ""
idx = {}
for m in M:
    israw = m["name"].startswith("WIKI:")
    name = m["name"][5:] if israw else re.sub(r"\s*\(.*\)$", "", m["name"])
    pre = "" if israw or name.startswith("Google ") else "Samsung "
    for t in [f"{pre}{name}", f"{pre}{name if israw else name.replace(' 5G', '')}"]:
        txt = raw(t); hops = 0
        while txt and txt.lstrip().upper().startswith("#REDIRECT") and hops < 2:
            mm = re.search(r"\[\[([^\]|#]+)", txt); t = mm.group(1) if mm else ""; txt = raw(t) if t else ""; hops += 1
        time.sleep(1.5)
        if txt:
            fn = re.sub(r"[^A-Za-z0-9]+", "_", t) + ".txt"
            open(os.path.join(OUT, fn), "w").write(txt); idx[str(m["id"])] = {"name": m["name"], "title": t, "file": fn}
            print("OK", m["name"], "->", t, flush=True); break
    else: print("нет", m["name"], flush=True)
json.dump(idx, open(os.path.join(OUT, "index.json"), "w"), ensure_ascii=False, indent=1)
