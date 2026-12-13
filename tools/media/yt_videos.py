"""Реестр проверенных видео: только официальные каналы производителей (YouTube Data API v3, ключ YOUTUBE_API_KEY).
Вход: media/video_wanted.json [{id,cat,brand,name}]. Выход: out/videos.json {model_id: [ {video_id,title,channel,channel_id,published_at,source_type,verified_at,embed_allowed} ]}.
Видео принимается, только если канал — официальный канал бренда (название канала начинается с бренда или есть в списке)
и в заголовке есть название модели. Иначе — ничего (лучше пусто, чем чужой ролик)."""
import json, os, re, sys, time, urllib.parse, urllib.request, datetime
KEY = os.environ["YOUTUBE_API_KEY"]
API = "https://www.googleapis.com/youtube/v3/"
OFFICIAL = {  # бренд → допустимые названия официальных каналов (нижний регистр)
 "apple": ["apple"], "samsung": ["samsung", "samsung mobile", "samsung us"], "google": ["made by google", "google"],
 "xiaomi": ["xiaomi"], "huawei": ["huawei mobile", "huawei"], "oneplus": ["oneplus"], "oppo": ["oppo"], "vivo": ["vivo", "vivo global"],
 "sony": ["sony", "sony | camera channel", "sony xperia"], "honor": ["honor"], "motorola": ["motorola"], "nothing": ["nothing"],
 "nvidia": ["nvidia geforce", "nvidia"], "amd": ["amd"], "intel": ["intel"], "asus": ["asus", "rog global"], "lenovo": ["lenovo", "legion"],
 "dell": ["dell", "dell technologies", "alienware"], "hp": ["hp"], "microsoft": ["microsoft", "microsoft surface"],
 "dji": ["dji"], "canon": ["canon"], "nikon": ["nikon"], "fujifilm": ["fujifilm", "fujifilm x series"], "garmin": ["garmin"],
 "tesla": ["tesla"], "bmw": ["bmw"], "porsche": ["porsche"], "ferrari": ["ferrari"], "toyota": ["toyota"], "kawasaki": ["kawasaki"],
 "yamaha": ["yamaha"], "ducati": ["ducati"], "airbus": ["airbus"], "boeing": ["boeing"], "caterpillar": ["cat products", "caterpillar"],
 "john deere": ["john deere"], "liebherr": ["liebherr"], "sea-doo": ["sea-doo"], "google pixel": ["made by google"]}
norm = lambda s: re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()
def get(ep, **p):
    p["key"] = KEY
    with urllib.request.urlopen(API + ep + "?" + urllib.parse.urlencode(p), timeout=30) as r: return json.load(r)
wanted = json.load(open(sys.argv[1])); used = 0
prev = sys.argv[2] if len(sys.argv) > 2 else None   # папка с прошлым результатом (ветка videos): дописываем, проверенные не повторяем
out = json.load(open(f"{prev}/videos.json")) if prev and os.path.exists(f"{prev}/videos.json") else {}
checked = set(json.load(open(f"{prev}/checked.json"))) if prev and os.path.exists(f"{prev}/checked.json") else set()
wanted = [w for w in wanted if str(w["id"]) not in checked]
for w in wanted:
    b = norm(w["brand"]); names = OFFICIAL.get(b)
    if not names: continue
    try:
        r = get("search", part="snippet", q=f'{w["brand"]} {w["name"]}', type="video", maxResults=15, order="relevance", videoEmbeddable="true")
    except Exception as e:
        print("stop:", e); break
    used += 100; mtoks = [t for t in norm(w["name"]).split() if t]
    hits = []
    for it in r.get("items", []):
        sn = it["snippet"]; ch = norm(sn["channelTitle"]); title = norm(sn["title"])
        REG = {"global","europe","india","indonesia","usa","us","uk","japan","korea","china","france","germany","italy","spain","mexico","brasil","brazil","malaysia","philippines","thailand","vietnam","arabia","mena","official","mobile"}
        rest = [ch[len(n):].strip(" |") for n in names if ch == n or ch.startswith(n + " ")]
        if not rest: continue
        if not any(r == "" or set(r.split()) <= REG or r in {"xperia", "camera channel", "geforce", "surface"} for r in rest): continue
        if not all(t in title.split() or t in title for t in mtoks): continue
        hits.append({"video_id": it["id"]["videoId"], "title": sn["title"], "channel": sn["channelTitle"], "channel_id": sn["channelId"],
                     "published_at": sn["publishedAt"], "source_type": "manufacturer", "embed_allowed": True,
                     "verified_at": datetime.date.today().isoformat()})
    checked.add(str(w["id"]))
    if hits: out[str(w["id"])] = hits[:3]
    print(w["brand"], w["name"], len(hits), flush=True)
    if used > 9000: break
    time.sleep(0.3)
os.makedirs("out", exist_ok=True); json.dump(out, open("out/videos.json", "w"), ensure_ascii=False, indent=1)
json.dump(sorted(checked), open("out/checked.json", "w"))
print("models with video:", len(out))
