"""Дополнительные видео: 1) ролики, присланные владельцем (media/video_manual.json) — привязка по названию модели в заголовке;
2) для моделей без официального ролика — качественный обзор (канал от 300k подписчиков, в заголовке полное название модели), тип 'review'.
Встраивание YouTube: просмотры засчитываются автору. Вход: wanted, prev-папка (ветка videos). Выход: out/videos.json"""
import json, os, re, sys, urllib.parse, urllib.request, datetime
KEY = os.environ["YOUTUBE_API_KEY"]; API = "https://www.googleapis.com/youtube/v3/"
def get(ep, **p):
    p["key"] = KEY
    with urllib.request.urlopen(API + ep + "?" + urllib.parse.urlencode(p), timeout=30) as r: return json.load(r)
norm = lambda s: re.sub(r"[^a-z0-9+]+", " ", (s or "").lower().replace("+", " plus ")).split()
VAR = {"pro","max","plus","ultra","mini","air","fe","lite","fold","flip","se","e","neo","s","x","xl","edge"}
def match(mt, tt):
    n = len(mt)
    return any(tt[i:i+n] == mt and (i + n == len(tt) or tt[i+n] not in VAR) for i in range(len(tt) - n + 1))
wanted = json.load(open(sys.argv[1])); prev = sys.argv[2]
out = json.load(open(f"{prev}/videos.json")) if os.path.exists(f"{prev}/videos.json") else {}
today = datetime.date.today().isoformat()
man = json.load(open("media/video_manual.json"))
if man:
    r = get("videos", part="snippet,status", id=",".join(x["video_id"] for x in man))
    for it in r.get("items", []):
        sn = it["snippet"]; tt = norm(sn["title"])
        for w in wanted:
            mt = [t for t in norm(w["name"]) if t != "5g"]
            if norm(w["brand"])[0] in tt and match(mt, tt):
                L = out.setdefault(str(w["id"]), [])
                if it["id"] not in {x["video_id"] for x in L}:
                    L.insert(0, {"video_id": it["id"], "title": sn["title"], "channel": sn["channelTitle"], "channel_id": sn["channelId"], "published_at": sn["publishedAt"], "source_type": "owner", "verified_at": today})
                print("manual ->", w["name"], sn["title"])
budget = int(os.environ.get("REVIEW_SEARCHES", "80")); used = 0
for w in wanted:
    if used >= budget: break
    if out.get(str(w["id"])) or w.get("cat") != "phones": continue
    try: r = get("search", part="snippet", q=f'{w["brand"]} {w["name"]} review', type="video", maxResults=10, videoEmbeddable="true", relevanceLanguage="en")
    except Exception as e: print("stop", e); break
    used += 1; mt = [t for t in norm(w["name"]) if t != "5g"]
    cand = [it for it in r.get("items", []) if match(mt, norm(it["snippet"]["title"]))]
    if not cand: continue
    st = get("channels", part="statistics", id=",".join({c["snippet"]["channelId"] for c in cand}))
    subs = {c["id"]: int(c["statistics"].get("subscriberCount", 0) or 0) for c in st.get("items", [])}
    cand = [c for c in cand if subs.get(c["snippet"]["channelId"], 0) >= 300000]
    if cand:
        c = cand[0]; sn = c["snippet"]
        out[str(w["id"])] = [{"video_id": c["id"]["videoId"], "title": sn["title"], "channel": sn["channelTitle"], "channel_id": sn["channelId"], "published_at": sn["publishedAt"], "source_type": "review", "verified_at": today}]
        print("review ->", w["name"], sn["channelTitle"], sn["title"], flush=True)
os.makedirs("out", exist_ok=True); json.dump(out, open("out/videos.json", "w"), ensure_ascii=False, indent=1)
for f in ("checked.json", "channels.json"):
    if os.path.exists(f"{prev}/{f}"): open(f"out/{f}", "w").write(open(f"{prev}/{f}").read())
print("models with video:", len(out))
