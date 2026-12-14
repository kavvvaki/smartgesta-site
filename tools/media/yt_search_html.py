"""Поиск роликов YouTube без API-квоты (страница результатов, данные ytInitialData). Возвращает id, заголовок, канал, длительность, просмотры, бейдж «проверенный канал»."""
import json, re, urllib.parse, urllib.request
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36", "Accept-Language": "en-US,en;q=0.9"}
def search(q, sp=None):
    u = "https://www.youtube.com/results?search_query=" + urllib.parse.quote(q) + (f"&sp={sp}" if sp else "")
    h = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30).read().decode("utf-8", "replace")
    m = re.search(r"var ytInitialData = (\{.*?\});</script>", h)
    if not m: return []
    d = json.loads(m.group(1)); out = []
    def walk(x):
        if isinstance(x, dict):
            if "videoRenderer" in x:
                v = x["videoRenderer"]
                badges = json.dumps(v.get("ownerBadges", []))
                out.append({"video_id": v.get("videoId"), "title": "".join(r.get("text", "") for r in v.get("title", {}).get("runs", [])),
                            "channel": "".join(r.get("text", "") for r in v.get("ownerText", {}).get("runs", [])),
                            "channel_id": (v.get("ownerText", {}).get("runs", [{}])[0].get("navigationEndpoint", {}).get("browseEndpoint", {}) or {}).get("browseId"),
                            "length": v.get("lengthText", {}).get("simpleText", ""), "views": v.get("viewCountText", {}).get("simpleText", ""),
                            "published": v.get("publishedTimeText", {}).get("simpleText", ""), "verified": "VERIFIED" in badges or "CHECK" in badges,
                            "hd4k": "4K" in json.dumps(v.get("badges", []))})
            for y in x.values(): walk(y)
        elif isinstance(x, list):
            for y in x: walk(y)
    walk(d); return out
if __name__ == "__main__":
    import sys
    for v in search(" ".join(sys.argv[1:]))[:10]: print(v)
