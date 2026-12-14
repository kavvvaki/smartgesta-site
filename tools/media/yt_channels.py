"""Видео со ВСЕХ загрузок официальных каналов брендов (дёшево: 1 единица квоты на 50 роликов вместо 100 за поиск).
Вход: media/video_wanted.json, prev-папка (ветка videos). Выход: out/videos.json (дописывает), out/channels.json.
Ролик привязывается к модели, если в заголовке есть название модели целиком и сразу за ним нет слова-варианта
(чтобы «iPhone 17» не получил ролик «iPhone 17 Pro»)."""
import json, os, re, sys, time, urllib.parse, urllib.request, datetime
KEY = os.environ["YOUTUBE_API_KEY"]; API = "https://www.googleapis.com/youtube/v3/"
HANDLES = {"apple": ["@Apple"], "samsung": ["@Samsung", "@SamsungUS"], "google": ["@madebygoogle"], "xiaomi": ["@Xiaomi"],
 "huawei": ["@HuaweiMobile"], "oneplus": ["@OnePlus"], "oppo": ["@oppo"], "vivo": ["@vivo"], "honor": ["@honorglobal"],
 "motorola": ["@motorola"], "nothing": ["@NothingTechnology"], "realme": ["@realme"], "sony": ["@SonyXperia", "@sonyalpha"],
 "asus": ["@ASUS", "@ROGGlobal"], "lenovo": ["@Lenovo", "@LenovoLegion"], "dell": ["@Dell", "@Alienware"], "hp": ["@HP"],
 "microsoft": ["@MicrosoftSurface"], "nvidia": ["@NVIDIAGeForce"], "amd": ["@AMD"], "intel": ["@intel"], "msi": ["@MSIGaming"],
 "acer": ["@Acer"], "dji": ["@DJI"], "garmin": ["@Garmin"], "canon": ["@CanonUSA"], "nikon": ["@NikonUSA"], "fujifilm": ["@FUJIFILMXseries"],
 "tesla": ["@Tesla"], "bmw": ["@BMW"], "porsche": ["@Porsche"], "mercedes benz": ["@MercedesBenz"], "audi": ["@Audi"],
 "volkswagen": ["@Volkswagen"], "toyota": ["@Toyota"], "hyundai": ["@Hyundai"], "kia": ["@Kia"], "ford": ["@Ford"], "volvo": ["@VolvoCars"],
 "ferrari": ["@Ferrari"], "lamborghini": ["@Lamborghini"], "byd": ["@BYD"], "kawasaki": ["@KawasakiMotorsCorpUSA"], "ducati": ["@Ducati"],
 "yamaha": ["@YamahaMotorEurope"], "honda": ["@Honda"], "harley davidson": ["@harleydavidson"], "ktm": ["@KTMFactoryRacing"],
 "bmw motorrad": ["@BMWMotorrad"], "airbus": ["@Airbus"], "boeing": ["@Boeing"], "caterpillar": ["@CatProducts"], "john deere": ["@JohnDeere"]}
VAR = {"pro","max","plus","ultra","mini","air","fe","lite","fold","flip","se","e","neo","s","x","xl","edge","prime","note","5g","4g"}
norm = lambda s: re.sub(r"[^a-z0-9+]+", " ", (s or "").lower().replace("+", " plus ")).split()
def get(ep, **p):
    p["key"] = KEY
    with urllib.request.urlopen(API + ep + "?" + urllib.parse.urlencode(p), timeout=30) as r: return json.load(r)
wanted = json.load(open(sys.argv[1])); prev = sys.argv[2] if len(sys.argv) > 2 else None
out = json.load(open(f"{prev}/videos.json")) if prev and os.path.exists(f"{prev}/videos.json") else {}
used = 0; PAGES = int(os.environ.get("PAGES", "40")); chans = {}
by = {}
for w in wanted: by.setdefault(" ".join(norm(w["brand"])), []).append(w)
def match(mt, tt):
    n = len(mt)
    for i in range(len(tt) - n + 1):
        if tt[i:i+n] == mt and (i + n == len(tt) or tt[i+n] not in VAR or tt[i+n] in mt): return True
    return False
for b, hs in HANDLES.items():
    models = by.get(b, [])
    if not models: continue
    vids = []
    for h in hs:
        try:
            r = get("channels", part="contentDetails,snippet", forHandle=h); used += 1
            if not r.get("items"):
                sr = get("search", part="snippet", q=b, type="channel", maxResults=10); used += 100
                ids = [x["snippet"]["channelId"] for x in sr.get("items", []) if norm(x["snippet"]["channelTitle"])[:len(norm(b))] == norm(b)]
                if not ids: print("no channel", h); continue
                r = get("channels", part="contentDetails,snippet,statistics", id=",".join(ids[:5])); used += 1
                r["items"] = sorted(r.get("items", []), key=lambda it: -int(it.get("statistics", {}).get("subscriberCount", 0) or 0))[:1]
                if not r["items"]: print("no channel", h); continue
                print("found by search", h, r["items"][0]["snippet"]["title"])
            it = r["items"][0]; up = it["contentDetails"]["relatedPlaylists"]["uploads"]; chans[h] = {"id": it["id"], "title": it["snippet"]["title"]}
            tok = None
            for _ in range(PAGES):
                q = dict(part="snippet", playlistId=up, maxResults=50)
                if tok: q["pageToken"] = tok
                pr = get("playlistItems", **q); used += 1
                for x in pr.get("items", []):
                    sn = x["snippet"]; vid = sn.get("resourceId", {}).get("videoId")
                    if vid and sn.get("title") not in ("Private video", "Deleted video"):
                        vids.append({"video_id": vid, "title": sn["title"], "channel": it["snippet"]["title"], "channel_id": it["id"], "published_at": sn.get("publishedAt", "")})
                tok = pr.get("nextPageToken")
                if not tok: break
        except Exception as e: print("err", h, e)
    print(b, "videos:", len(vids), flush=True)
    for w in models:
        mt = norm(w["name"]); mt = [t for t in mt if t != "5g"] or mt
        hits = [v for v in vids if match(mt, norm(v["title"]))]
        if not hits: continue
        hits.sort(key=lambda v: (0 if re.search(r"introduc|official|launch|trailer|film|meet|reveal", v["title"], re.I) else 1, v["published_at"]))
        have = {x["video_id"] for x in out.get(str(w["id"]), [])}
        new = [dict(v, source_type="manufacturer", embed_allowed=True, verified_at=datetime.date.today().isoformat()) for v in hits if v["video_id"] not in have]
        out[str(w["id"])] = (out.get(str(w["id"]), []) + new)[:4]
os.makedirs("out", exist_ok=True)
json.dump(out, open("out/videos.json", "w"), ensure_ascii=False, indent=1)
json.dump(chans, open("out/channels.json", "w"), ensure_ascii=False, indent=1)
if prev and os.path.exists(f"{prev}/checked.json"): open("out/checked.json", "w").write(open(f"{prev}/checked.json").read())
print("models with video:", len(out), "quota used ~", used)
