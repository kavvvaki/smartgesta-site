"""3D-модели телефонов с Sketchfab (запуск в GitHub Actions, токен в секрете SKETCHFAB_API_TOKEN).
Только модели, которые автор разрешил скачивать, с лицензиями CC0 / CC BY / CC BY-SA (без NC и ND).
Для каждой модели телефона — до 3 кандидатов, лучшие по лайкам и просмотрам; автор и лицензия сохраняются.
python tools/media/sketchfab_fetch.py MODELS.json OUT [--shard i/n]"""
import json, os, re, sys, time, urllib.parse, urllib.request
TOK = os.environ.get("SKETCHFAB_API_TOKEN", "")
OK_LIC = {"cc0", "by", "by-sa"}
API = "https://api.sketchfab.com/v3"
def req(u, auth=False):
    h = {"User-Agent": "SmartgestaBot/1.0"}
    if auth: h["Authorization"] = f"Token {TOK}"
    for i in range(4):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=60).read())
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(30 * (i + 1)); continue
            if e.code in (401, 403, 404): print("HTTP", e.code, u[:90]); return None
        except Exception: pass
        time.sleep(5)
    return None
def norm(s):
    s = re.sub(r"(?<=[a-z])(?=\d)|(?<=\d)(?=[a-z])", " ", s.lower().replace("+", " plus "))
    return re.sub(r"[^a-z0-9]+", " ", s).strip()
LIC = {"CC Attribution": "by", "CC Attribution-ShareAlike": "by-sa", "CC0 Public Domain": "cc0"}
BAD = re.compile(r"(?i)\b(and|collection|case|casing|cover|concept|lowpoly|low poly|broken|cracked|stand|charger|buds|watch|tab)\b")
OTHER = ["ultra", "plus", "fe", "edge", "lite", "core", "5 g", "pro", "mini", "special", "s", "a", "xl", "fold"]
def matches(model, title):
    m, t = norm(model.replace("Galaxy ", "")), " " + norm(title) + " "
    if f" {m} " not in t or BAD.search(title): return False
    for w in OTHER:  # «S25» не должен находить «S25 Ultra»
        if w not in m.split() and re.search(rf" {re.escape(m)} {w} ", t): return False
    return True
M = json.load(open(sys.argv[1])); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
if "--shard" in sys.argv:
    i, n = map(int, sys.argv[sys.argv.index("--shard") + 1].split("/")); M = M[i::n]
res = {}
for m in M:
    name = re.sub(r"\s*\(.*\)", "", m["name"]); q = urllib.parse.quote(f"Samsung {name}")
    rs, seen = [], set()
    for qq in (f"{os.environ.get('BRAND', 'Samsung')} {name}", name.replace("Galaxy ", "Samsung ")):
        r = req(f"{API}/search?type=models&q={urllib.parse.quote(qq)}&downloadable=true&count=24") or {}
        rs += [x for x in r.get("results", []) if x["uid"] not in seen and not seen.add(x["uid"])]
    cands = []
    for x in rs:
        lic = LIC.get((x.get("license") or {}).get("label", ""), "")
        if lic not in OK_LIC or not matches(name, x.get("name", "")): continue
        cands.append({"uid": x["uid"], "title": x["name"], "author": x["user"]["displayName"], "author_url": x["user"]["profileUrl"],
                      "license": lic, "url": x["viewerUrl"], "likes": x.get("likeCount", 0), "views": x.get("viewCount", 0), "faces": x.get("faceCount", 0)})
    cands.sort(key=lambda c: (c["likes"], c["views"]), reverse=True); got = []
    for c in cands[:3]:
        d = req(f"{API}/models/{c['uid']}/download", auth=True)
        g = (d or {}).get("glb")
        if not g or g.get("size", 0) > 80e6: continue
        fn = f"{OUT}/{m['id']}-{c['uid']}.glb"
        try: urllib.request.urlretrieve(g["url"], fn); c["file"] = os.path.basename(fn); got.append(c)
        except Exception as e: print("download fail", c["uid"], e)
        time.sleep(2)
    res[str(m["id"])] = {"name": m["name"], "found": len(cands), "models": got}
    print(m["id"], m["name"], "найдено", len(cands), "скачано", len(got), flush=True); time.sleep(1)
json.dump(res, open(f"{OUT}/sketchfab.json", "w"), ensure_ascii=False, indent=1)
