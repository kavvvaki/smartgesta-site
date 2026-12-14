"""Apple Newsroom (пресс-материалы для СМИ): из статей о выходе iPhone берём все пресс-фото (_big/_inline, large_2x),
модель определяем по имени файла (Apple-iPhone-13-Pro-…). Выход: out/apple-nr/<id>/<n>.webp + manifest (цвет 'press')."""
import json, re, sys, os, io, time, urllib.request
from PIL import Image
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36 SmartgestaPressBot"
ART = ["2020/10/apple-introduces-iphone-12-pro-and-iphone-12-pro-max-with-5g/", "2020/10/apple-announces-iphone-12-and-iphone-12-mini-a-new-era-for-iphone-with-5g/",
 "2021/04/apple-introduces-iphone-12-and-iphone-12-mini-in-stunning-purple/", "2021/09/apple-unveils-iphone-13-pro-and-iphone-13-pro-max-more-pro-than-ever-before/",
 "2021/09/apple-introduces-iphone-13-and-iphone-13-mini/", "2022/03/apple-introduces-the-new-iphone-se/", "2022/03/apple-unveils-a-new-green-finish-for-iphone-13-and-iphone-13-pro/",
 "2022/09/apple-debuts-iphone-14-pro-and-iphone-14-pro-max/", "2022/09/apple-unveils-iphone-14-and-iphone-14-plus/", "2023/03/apple-introduces-the-new-iphone-14-and-iphone-14-plus-in-yellow/",
 "2023/09/apple-unveils-iphone-15-pro-and-iphone-15-pro-max/", "2023/09/apple-debuts-iphone-15-and-iphone-15-plus/",
 "2024/09/apple-debuts-iphone-16-pro-and-iphone-16-pro-max/", "2024/09/apple-introduces-iphone-16-and-iphone-16-plus/", "2025/02/apple-debuts-iphone-16e-a-powerful-new-member-of-the-iphone-16-family/",
 "2025/09/apple-unveils-iphone-17-pro-and-iphone-17-pro-max/", "2025/09/apple-debuts-iphone-17/", "2025/09/introducing-iphone-air-a-powerful-new-iphone-with-a-breakthrough-design/"]
IDS = {"iphone-12-pro-max": 18119, "iphone-12-pro": 18120, "iphone-12-mini": 18112, "iphone-12": 18121, "iphone-13-pro-max": 18145, "iphone-13-pro": 18146,
 "iphone-13-mini": 18136, "iphone-13": 18147, "iphone-se": 18170, "iphone-14-pro-max": 18165, "iphone-14-pro": 18166, "iphone-14-plus": 18156, "iphone-14": 18167,
 "iphone-15-pro-max": 18187, "iphone-15-pro": 18188, "iphone-15-plus": 18189, "iphone-15": 18190, "iphone-16-pro-max": 18204, "iphone-16-pro": 18205,
 "iphone-16-plus": 18197, "iphone-16e": 18227, "iphone-16": 18206, "iphone-17-pro-max": 18229, "iphone-17-pro": 18228, "iphone-17": 18230, "iphone-air": 18231}
out = sys.argv[1]; os.makedirs(out, exist_ok=True); man = {}
def get(u, t=60):
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=t) as f: return f.read()
def model_of(name, article):
    n = name.lower()
    for k in sorted(IDS, key=len, reverse=True):
        if k in n: return IDS[k]
    a = article.lower()
    for k in sorted(IDS, key=len, reverse=True):
        if k in a: return IDS[k]
for a in ART:
    u = "https://www.apple.com/newsroom/" + a
    try: h = get(u).decode("utf-8", "replace")
    except Exception as e: print("miss article", a, e); continue
    imgs = list(dict.fromkeys(re.findall(r"/newsroom/images/[^\"' ,]+?_(?:big|inline)\.jpg\.large_2x\.jpg", h)))
    print(a, len(imgs), flush=True)
    for im_url in imgs:
        name = im_url.split("/")[-1]; mid = model_of(name, a)
        if not mid: continue
        try:
            im = Image.open(io.BytesIO(get("https://www.apple.com" + im_url))); im.load()
        except Exception: continue
        if min(im.size) < 700: continue
        e = man.setdefault(str(mid), {"name": str(mid), "brand": "Apple", "found": True, "page": u, "colors": {"press": {"name": "press", "imgs": []}}, "rights": "Apple Newsroom press image (for media use)"})
        L = e["colors"]["press"]["imgs"]; f = f"apple-nr/{mid}/{len(L)}.webp"; os.makedirs(f"{out}/apple-nr/{mid}", exist_ok=True)
        im = im.convert("RGB"); im.thumbnail((1600, 1600)); im.save(f"{out}/{f}", "WEBP", quality=86)
        L.append({"f": f, "src": "https://www.apple.com" + im_url, "name": name})
        time.sleep(0.3)
json.dump(man, open(f"{out}/manifest.json", "w"), ensure_ascii=False, indent=1)
print({k: len(v["colors"]["press"]["imgs"]) for k, v in man.items()})
