"""Видео для моделей бренда через YouTube Data API (ключ — секрет YOUTUBE_API_KEY, запуск в GitHub Actions).
1) Официальные: все загрузки официальных каналов бренда (почти бесплатно по квоте), сопоставление с моделью по точному названию.
2) Если официального нет — обзоры через поиск (100 единиц квоты за запрос, не больше LIMIT в день): английский/без слов, высокое качество,
   полное название модели в заголовке, канал с большим числом просмотров; перезаливы рекламы не берём.
python tools/media/yt_brand.py MODELS_JSON OUT_JSON   (MODELS_JSON: [{id, name}]); переменные: BRAND, HANDLES, LIMIT"""
import json, os, re, sys, time, urllib.parse, urllib.request, datetime
KEY = os.environ["YOUTUBE_API_KEY"]
BRAND = os.environ.get("BRAND", "Samsung")
HANDLES = (os.environ.get("HANDLES") or "@samsung,@SamsungIndia,@SamsungUS,@SamsungUK,@SamsungMobile,@SamsungAustralia,@SamsungCanada,@SamsungSingapore,@SamsungPhilippines,@SamsungMalaysia,@SamsungKazakhstan,@SamsungRussia").split(",")
LIMIT = int(os.environ.get("LIMIT", "60"))
API = "https://www.googleapis.com/youtube/v3/"
def get(ep, **p):
    p["key"] = KEY
    for t in range(3):
        try: return json.load(urllib.request.urlopen(API + ep + "?" + urllib.parse.urlencode(p), timeout=60))
        except urllib.error.HTTPError as e:
            if e.code in (403, 404): print("API", ep, e.code, e.read()[:200]); return {}
            time.sleep(3)
    return {}
VAR = {"pro", "max", "plus", "mini", "e", "air", "ultra", "duo", "fold", "flip", "fe", "lite", "s", "edge", "5g", "4g", "core", "prime", "special"}
def toks(s): return re.sub(r"[^a-z0-9+]+", " ", (s or "").lower().replace("+", " plus ")).split()
def exact(name, title):
    mt = [t for t in toks(re.sub(r"\(.*?\)", "", name)) if t not in ("5g", "4g")]
    tt = toks(title)
    for i in range(len(tt) - len(mt) + 1):
        if tt[i:i + len(mt)] == mt:
            nxt = tt[i + len(mt)] if i + len(mt) < len(tt) else ""
            if nxt in ("5g", "4g"):
                nxt = tt[i + len(mt) + 1] if i + len(mt) + 1 < len(tt) else ""
            if nxt not in VAR: return True
    return False
def want5(name, title):  # «A16 5G» и «A16 (4G)» — разные модели
    n5, t = "5G" in name, toks(title)
    if n5: return "4g" not in t
    return "5g" not in t or name.endswith("5G")
OFFICIAL_WORDS = ("official", "introduction", "introducing", "unboxing", "trailer", "film", "launch", "unpacked", "design", "highlights", "commercial")
def main():
    models = json.load(open(sys.argv[1])); out = {}
    vids = {}
    for h in HANDLES:
        ch = get("channels", part="contentDetails,snippet", forHandle=h.strip())
        for it in ch.get("items", []):
            up, cname, cid = it["contentDetails"]["relatedPlaylists"]["uploads"], it["snippet"]["title"], it["id"]
            tok, n = None, 0
            while True:
                r = get("playlistItems", part="snippet", playlistId=up, maxResults=50, **({"pageToken": tok} if tok else {}))
                for x in r.get("items", []):
                    sn = x["snippet"]; vid = sn["resourceId"]["videoId"]
                    vids[vid] = dict(video_id=vid, title=sn["title"], channel=cname, channel_id=cid, published_at=sn.get("publishedAt", ""))
                    n += 1
                tok = r.get("nextPageToken")
                if not tok or n > 20000: break
            print("канал", h, cname, n, flush=True)
    # статистика и разрешение встраивания
    ids = list(vids)
    for i in range(0, len(ids), 50):
        r = get("videos", part="status,statistics,contentDetails", id=",".join(ids[i:i + 50]))
        for x in r.get("items", []):
            v = vids[x["id"]]; v["embed_allowed"] = x["status"].get("embeddable", False)
            v["views"] = int(x.get("statistics", {}).get("viewCount", 0)); v["hd"] = x["contentDetails"].get("definition") == "hd"
    today = datetime.date.today().isoformat(); used = 0
    for m in models:
        name = m["name"]; full = f"{BRAND} {name}" if not name.lower().startswith(BRAND.lower()) else name
        got = [v for v in vids.values() if v.get("embed_allowed") and exact(name, v["title"]) and want5(name, v["title"])]
        got.sort(key=lambda v: (-any(w in v["title"].lower() for w in OFFICIAL_WORDS), -v.get("views", 0)))
        res = [dict(video_id=v["video_id"], title=v["title"], channel=v["channel"], channel_id=v["channel_id"], published_at=v["published_at"],
                    source_type="manufacturer", embed_allowed=True, verified_at=today) for v in got[:4]]
        if len(res) < 2 and used < LIMIT:
            used += 1
            r = get("search", part="snippet", q=f"{full} review", type="video", maxResults=15, relevanceLanguage="en", videoDefinition="high", videoEmbeddable="true", safeSearch="strict")
            cand = [x for x in r.get("items", []) if exact(name, x["snippet"]["title"]) and want5(name, x["snippet"]["title"])]
            if cand:
                st = get("videos", part="statistics,snippet", id=",".join(x["id"]["videoId"] for x in cand))
                info = {x["id"]: x for x in st.get("items", [])}
                good = []
                for x in cand:
                    i = info.get(x["id"]["videoId"]);
                    if not i: continue
                    lang = (i["snippet"].get("defaultAudioLanguage") or i["snippet"].get("defaultLanguage") or "en").lower()
                    if not (lang.startswith("en") or lang == "zxx"): continue
                    vw = int(i.get("statistics", {}).get("viewCount", 0))
                    if vw < 20000: continue
                    good.append((vw, x))
                good.sort(key=lambda t: -t[0])
                for vw, x in good[:3]:
                    sn = x["snippet"]
                    res.append(dict(video_id=x["id"]["videoId"], title=sn["title"], channel=sn["channelTitle"], channel_id=sn["channelId"], published_at=sn.get("publishedAt", ""),
                                    source_type="review", embed_allowed=True, verified_at=today))
        if res: out[str(m["id"])] = res
        print(m["id"], name, len(res), flush=True)
    os.makedirs(os.path.dirname(sys.argv[2]) or ".", exist_ok=True)
    json.dump(out, open(sys.argv[2], "w"), ensure_ascii=False, indent=0)
    print("моделей с видео", len(out), "из", len(models), "поисков", used)
if __name__ == "__main__": main()
