"""Видео для телефонов без API-квоты: 1) официальная презентация на канале производителя (для Apple — Apple Event, где показали модель);
2) качественные обзоры: проверенный канал (галочка), полное название модели в заголовке (не «Pro» вместо «Pro Max»), английский, предпочтительно 4K,
от 200 тыс. просмотров; перезаливы рекламных роликов чужими каналами не берём.
  python tools/media/phone_videos.py MODELS_JSON OUT_JSON   (MODELS_JSON: [{id,brand,name,event?}])"""
import json, re, sys, time, datetime
sys.path.insert(0, __import__("os").path.dirname(__file__))
from yt_search_html import search
OFFICIAL = {"Apple": "UCE_M8A5yxnLfW0KghEeajjw"}
TOP = ["Marques Brownlee", "Mrwhosetheboss", "Unbox Therapy", "CNET", "The Verge", "Dave2D", "JerryRigEverything", "iJustine", "ShortCircuit",
       "Linus Tech Tips", "GSMArena Official", "Austin Evans", "Engadget", "Tom's Guide", "MobileReviewsEh", "Max Tech", "EverythingApplePro E A P",
       "Zollotech", "Sara Dietschy", "Mark Ellis Reviews", "Matt Talks Tech", "Brandon Butch", "SuperSaf", "Android Authority", "Tech Spurt", "PhoneBuff"]
VAR = {"pro", "max", "plus", "mini", "e", "air", "ultra", "duo", "fold", "flip", "fe", "lite", "s", "se"}
norm = lambda s: re.sub(r"[^a-z0-9+]+", " ", (s or "").lower().replace("+", " plus ")).split()
def exact(name, title):
    mt, tt = norm(re.sub(r"\s*\(.*?\)", "", name)), norm(title)
    for i in range(len(tt) - len(mt) + 1):
        if tt[i:i + len(mt)] == mt and (i + len(mt) == len(tt) or tt[i + len(mt)] not in VAR or tt[i + len(mt)] in mt): return True
    return False
def views(s):
    m = re.search(r"([\d,.]+)\s*([KMB])?", s.replace(",", ""))
    if not m: return 0
    return float(m.group(1)) * {"K": 1e3, "M": 1e6, "B": 1e9}.get(m.group(2), 1)
def main():
    models = json.load(open(sys.argv[1])); out = {}
    for m in models:
        got, seen = [], set()
        if m.get("event"):
            for v in search(m["event"] + " Apple"):
                if v["channel_id"] == OFFICIAL.get(m["brand"]) and v["video_id"] not in seen:
                    got.append(dict(v, source_type="manufacturer", note="Официальная презентация")); seen.add(v["video_id"]); break
        cands = []
        for q in (f"{m['brand']} {m['name']} review", f"{m['name']} review 4K", f"{m['name']} unboxing"):
            try: cands += search(q)
            except Exception as e: print("search fail", q, e)
            time.sleep(1.5)
        good = []
        for v in cands:
            if v["video_id"] in seen or not exact(m["name"], v["title"]): continue
            if re.search(r"leak|rumou?r|concept|trailer|commercial|ad\b|fake|clone|copy|vs\.? ?$|#shorts|ios \d+ ", v["title"], re.I): continue
            if not v["verified"] or views(v["views"]) < 200000: continue
            if re.search(r"[А-Яа-яЁёऀ-ॿ؀-ۿ぀-ヿ一-鿿]", v["title"]): continue   # английский или без слов
            sc = views(v["views"]) * (2 if v["channel"] in TOP else 1) * (1.5 if v["hd4k"] else 1)
            good.append((sc, v)); seen.add(v["video_id"])
        good.sort(key=lambda x: -x[0])
        got += [dict(v, source_type="review", note=f"Обзор · {v['channel']}") for _, v in good[:3]]
        out[str(m["id"])] = [{"video_id": v["video_id"], "title": v["title"], "channel": v["channel"], "channel_id": v["channel_id"],
                              "published_at": "", "published": v["published"], "source_type": v["source_type"], "embed_allowed": True,
                              "verified_at": datetime.date.today().isoformat()} for v in got]
        print(m["name"], [(v["channel"], v["title"][:40]) for v in got], flush=True)
    json.dump(out, open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
if __name__ == "__main__":
    main()
