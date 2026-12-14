"""iPhone 2020+ — максимум официальных кадров: магазин Apple (все цвета, включая цвета середины цикла, все ракурсы _AV1.._AV8)
+ Apple Newsroom (только снимки самих устройств: hero, lineup, цвета, дизайн). Работает в GitHub Actions.
  python tools/media/iphone_full.py OUT
Выход: OUT/apple/<id>/<цвет>-<n>.webp, OUT/apple/<id>/press-<n>.webp, OUT/manifest.json (формат presskit-*), OUT/log.json."""
import concurrent.futures as cf, io, json, os, re, sys, time, urllib.request
from PIL import Image
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36 SmartgestaPressBot"
BASE = "https://store.storeimages.cdn-apple.com/1/as-images.apple.com/is/"
NR = "https://www.apple.com/newsroom/"
# id, имя, slug, месяц выхода, размер, [(цвет-код, офиц. название, месяц выхода цвета или None)]
M = [
 (18235, "iPhone Duo", "duo", "202609", "7-6inch", [("night-sky", "Night Sky", None), ("star-white", "Star White", None)]),
 (18234, "iPhone 18 Pro", "18-pro", "202609", "6-3inch", [("silver", "Silver", None), ("burgundy", "Burgundy", None), ("glacier", "Glacier", None), ("black", "Black", None)]),
 (18233, "iPhone 18 Pro Max", "18-pro-max", "202609", "6-9inch", [("silver", "Silver", None), ("burgundy", "Burgundy", None), ("glacier", "Glacier", None), ("black", "Black", None)]),
 (18232, "iPhone 17e", "17e", "202602", "6-1inch", [("black", "Black", None), ("white", "White", None), ("softpink", "Soft Pink", None)]),
 (18230, "iPhone 17", "17", "202509", "6-3inch", [("black", "Black", None), ("white", "White", None), ("mistblue", "Mist Blue", None), ("sage", "Sage", None), ("lavender", "Lavender", None)]),
 (18231, "iPhone Air", "air", "202509", "6-5inch", [("spaceblack", "Space Black", None), ("cloudwhite", "Cloud White", None), ("lightgold", "Light Gold", None), ("skyblue", "Sky Blue", None)]),
 (18228, "iPhone 17 Pro", "17-pro", "202509", "6-3inch", [("silver", "Silver", None), ("cosmicorange", "Cosmic Orange", None), ("deepblue", "Deep Blue", None)]),
 (18229, "iPhone 17 Pro Max", "17-pro-max", "202509", "6-9inch", [("silver", "Silver", None), ("cosmicorange", "Cosmic Orange", None), ("deepblue", "Deep Blue", None)]),
 (18227, "iPhone 16e", "16e", "202502", "6-1inch", [("black", "Black", None), ("white", "White", None)]),
 (18205, "iPhone 16 Pro", "16-pro", "202409", "6-3inch", [("blacktitanium", "Black Titanium", None), ("whitetitanium", "White Titanium", None), ("naturaltitanium", "Natural Titanium", None), ("deserttitanium", "Desert Titanium", None)]),
 (18204, "iPhone 16 Pro Max", "16-pro-max", "202409", "6-9inch", [("blacktitanium", "Black Titanium", None), ("whitetitanium", "White Titanium", None), ("naturaltitanium", "Natural Titanium", None), ("deserttitanium", "Desert Titanium", None)]),
 (18206, "iPhone 16", "16", "202409", "6-1inch", [("black", "Black", None), ("white", "White", None), ("pink", "Pink", None), ("teal", "Teal", None), ("ultramarine", "Ultramarine", None)]),
 (18197, "iPhone 16 Plus", "16-plus", "202409", "6-7inch", [("black", "Black", None), ("white", "White", None), ("pink", "Pink", None), ("teal", "Teal", None), ("ultramarine", "Ultramarine", None)]),
 (18188, "iPhone 15 Pro", "15-pro", "202309", "6-1inch", [("blacktitanium", "Black Titanium", None), ("whitetitanium", "White Titanium", None), ("bluetitanium", "Blue Titanium", None), ("naturaltitanium", "Natural Titanium", None)]),
 (18187, "iPhone 15 Pro Max", "15-pro-max", "202309", "6-7inch", [("blacktitanium", "Black Titanium", None), ("whitetitanium", "White Titanium", None), ("bluetitanium", "Blue Titanium", None), ("naturaltitanium", "Natural Titanium", None)]),
 (18190, "iPhone 15", "15", "202309", "6-1inch", [("black", "Black", None), ("blue", "Blue", None), ("green", "Green", None), ("yellow", "Yellow", None), ("pink", "Pink", None)]),
 (18189, "iPhone 15 Plus", "15-plus", "202309", "6-7inch", [("black", "Black", None), ("blue", "Blue", None), ("green", "Green", None), ("yellow", "Yellow", None), ("pink", "Pink", None)]),
 (18166, "iPhone 14 Pro", "14-pro", "202209", "6-1inch", [("spaceblack", "Space Black", None), ("silver", "Silver", None), ("gold", "Gold", None), ("deeppurple", "Deep Purple", None)]),
 (18165, "iPhone 14 Pro Max", "14-pro-max", "202209", "6-7inch", [("spaceblack", "Space Black", None), ("silver", "Silver", None), ("gold", "Gold", None), ("deeppurple", "Deep Purple", None)]),
 (18167, "iPhone 14", "14", "202209", "6-1inch", [("midnight", "Midnight", None), ("starlight", "Starlight", None), ("purple", "Purple", None), ("blue", "Blue", None), ("red", "(PRODUCT)RED", None), ("yellow", "Yellow", "202303")]),
 (18156, "iPhone 14 Plus", "14-plus", "202209", "6-7inch", [("midnight", "Midnight", None), ("starlight", "Starlight", None), ("purple", "Purple", None), ("blue", "Blue", None), ("red", "(PRODUCT)RED", None), ("yellow", "Yellow", "202303")]),
 (18146, "iPhone 13 Pro", "13-pro", "202109", "6-1inch", [("graphite", "Graphite", None), ("gold", "Gold", None), ("silver", "Silver", None), ("sierrablue", "Sierra Blue", None), ("alpinegreen", "Alpine Green", "202203")]),
 (18145, "iPhone 13 Pro Max", "13-pro-max", "202109", "6-7inch", [("graphite", "Graphite", None), ("gold", "Gold", None), ("silver", "Silver", None), ("sierrablue", "Sierra Blue", None), ("alpinegreen", "Alpine Green", "202203")]),
 (18147, "iPhone 13", "13", "202109", "6-1inch", [("midnight", "Midnight", None), ("starlight", "Starlight", None), ("pink", "Pink", None), ("blue", "Blue", None), ("red", "(PRODUCT)RED", None), ("green", "Green", "202203")]),
 (18136, "iPhone 13 mini", "13-mini", "202109", "5-4inch", [("midnight", "Midnight", None), ("starlight", "Starlight", None), ("pink", "Pink", None), ("blue", "Blue", None), ("red", "(PRODUCT)RED", None), ("green", "Green", "202203")]),
 (18170, "iPhone SE (3rd generation)", "se", "202203", "4-7inch", [("midnight", "Midnight", None), ("starlight", "Starlight", None), ("red", "(PRODUCT)RED", None)]),
 (18120, "iPhone 12 Pro", "12-pro", "202010", "6-1inch", [("graphite", "Graphite", None), ("silver", "Silver", None), ("gold", "Gold", None), ("pacificblue", "Pacific Blue", None)]),
 (18119, "iPhone 12 Pro Max", "12-pro-max", "202010", "6-7inch", [("graphite", "Graphite", None), ("silver", "Silver", None), ("gold", "Gold", None), ("pacificblue", "Pacific Blue", None)]),
 (18121, "iPhone 12", "12", "202010", "6-1inch", [("black", "Black", None), ("white", "White", None), ("red", "(PRODUCT)RED", None), ("green", "Green", None), ("blue", "Blue", None), ("purple", "Purple", "202104")]),
 (18112, "iPhone 12 mini", "12-mini", "202010", "5-4inch", [("black", "Black", None), ("white", "White", None), ("red", "(PRODUCT)RED", None), ("green", "Green", None), ("blue", "Blue", None), ("purple", "Purple", "202104")]),
 (18127, "iPhone SE (2nd generation)", "se", "202004", "4-7inch", [("black", "Black", None), ("white", "White", None), ("red", "(PRODUCT)RED", None)]),
]
ALT = {"red": ["red", "productred", "product-red"], "pacificblue": ["pacificblue", "pacific-blue", "blue"], "sierrablue": ["sierrablue", "sierra-blue", "blue"],
       "alpinegreen": ["alpinegreen", "alpine-green", "green"], "deeppurple": ["deeppurple", "deep-purple", "purple"], "spaceblack": ["spaceblack", "space-black"],
       "blacktitanium": ["blacktitanium", "black-titanium"], "whitetitanium": ["whitetitanium", "white-titanium"], "bluetitanium": ["bluetitanium", "blue-titanium"],
       "naturaltitanium": ["naturaltitanium", "natural-titanium"], "deserttitanium": ["deserttitanium", "desert-titanium"]}
DEV = re.compile(r"hero|lineup|line-up|colou?r|finish|design|back|front|titanium|silver|gold|black|white|blue|green|purple|pink|red|yellow|midnight|starlight|"
                 r"graphite|teal|ultramarine|orange|sage|lavender|burgundy|glacier|night-sky|star-white|sky-blue|cloud-white|light-gold|family|group|"
                 r"camera-control|action-button|ceramic-shield|aluminum|aluminium|fold", re.I)
NOT = re.compile(r"photograph|photo-|SOiP|shot-on|App-Store|-apps|iOS|Apple-Intelligence|Siri|Genmoji|Fitness|SOS|Crash|Find-My|screen|Lock-Screen|Live-Text|"
                 r"Visual-Look|Maps|Messages|Wallet|game|gaming|Camera-app|Cinematic|video|chart|perf|chip|A1\d|battery|environment|recycl|packag|"
                 r"carbon|Mail|Notes|Safari|Photos|Music|Health|Weather|CarPlay|satellite|Roadside|StandBy|portrait-mode|macro|lowlight|ProRAW|bw-|"
                 r"telephoto|ultra-wide|Fusion|Vibrant|Ethereal|Stark|Darkroom|Writing-Tools|personal-context|ChatGPT|ProRes|Dolby|spatial", re.I)
ART = {  # статьи Newsroom о выходе моделей и новых цветах
 18120: ["2020/10/apple-introduces-iphone-12-pro-and-iphone-12-pro-max-with-5g/"], 18119: ["2020/10/apple-introduces-iphone-12-pro-and-iphone-12-pro-max-with-5g/"],
 18121: ["2020/10/apple-announces-iphone-12-and-iphone-12-mini-a-new-era-for-iphone-with-5g/", "2021/04/apple-introduces-iphone-12-and-iphone-12-mini-in-stunning-purple/"],
 18112: ["2020/10/apple-announces-iphone-12-and-iphone-12-mini-a-new-era-for-iphone-with-5g/", "2021/04/apple-introduces-iphone-12-and-iphone-12-mini-in-stunning-purple/"],
 18127: ["2020/04/iphone-se-a-powerful-new-smartphone-in-a-popular-design/"],
 18146: ["2021/09/apple-unveils-iphone-13-pro-and-iphone-13-pro-max-more-pro-than-ever-before/", "2022/03/apple-unveils-a-new-green-finish-for-iphone-13-and-iphone-13-pro/"],
 18145: ["2021/09/apple-unveils-iphone-13-pro-and-iphone-13-pro-max-more-pro-than-ever-before/", "2022/03/apple-unveils-a-new-green-finish-for-iphone-13-and-iphone-13-pro/"],
 18147: ["2021/09/apple-introduces-iphone-13-and-iphone-13-mini/", "2022/03/apple-unveils-a-new-green-finish-for-iphone-13-and-iphone-13-pro/"],
 18136: ["2021/09/apple-introduces-iphone-13-and-iphone-13-mini/", "2022/03/apple-unveils-a-new-green-finish-for-iphone-13-and-iphone-13-pro/"],
 18170: ["2022/03/apple-introduces-the-new-iphone-se/"],
 18166: ["2022/09/apple-debuts-iphone-14-pro-and-iphone-14-pro-max/"], 18165: ["2022/09/apple-debuts-iphone-14-pro-and-iphone-14-pro-max/"],
 18167: ["2022/09/apple-unveils-iphone-14-and-iphone-14-plus/", "2023/03/apple-introduces-the-new-iphone-14-and-iphone-14-plus-in-yellow/"],
 18156: ["2022/09/apple-unveils-iphone-14-and-iphone-14-plus/", "2023/03/apple-introduces-the-new-iphone-14-and-iphone-14-plus-in-yellow/"],
 18188: ["2023/09/apple-unveils-iphone-15-pro-and-iphone-15-pro-max/"], 18187: ["2023/09/apple-unveils-iphone-15-pro-and-iphone-15-pro-max/"],
 18190: ["2023/09/apple-debuts-iphone-15-and-iphone-15-plus/"], 18189: ["2023/09/apple-debuts-iphone-15-and-iphone-15-plus/"],
 18205: ["2024/09/apple-debuts-iphone-16-pro-and-iphone-16-pro-max/"], 18204: ["2024/09/apple-debuts-iphone-16-pro-and-iphone-16-pro-max/"],
 18206: ["2024/09/apple-introduces-iphone-16-and-iphone-16-plus/"], 18197: ["2024/09/apple-introduces-iphone-16-and-iphone-16-plus/"],
 18227: ["2025/02/apple-debuts-iphone-16e-a-powerful-new-member-of-the-iphone-16-family/"],
 18228: ["2025/09/apple-unveils-iphone-17-pro-and-iphone-17-pro-max/"], 18229: ["2025/09/apple-unveils-iphone-17-pro-and-iphone-17-pro-max/"],
 18230: ["2025/09/apple-debuts-iphone-17/"], 18235: ["2026/09/apple-unveils-iphone-duo/"],
 18234: ["2026/09/apple-debuts-iphone-18-pro-and-iphone-18-pro-max/"], 18233: ["2026/09/apple-debuts-iphone-18-pro-and-iphone-18-pro-max/"],
 18232: ["2026/03/apple-introduces-iphone-17e/"], 18231: ["2025/09/introducing-iphone-air-a-powerful-new-iphone-with-a-breakthrough-design/"],
}
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
log = {}

def get(u, t=40):
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=t) as f: return f.read()

def img(name):
    try:
        b = get(BASE + name + "?wid=2400&hei=2400&fmt=jpeg&qlt=95")
        if len(b) < 8000: return None
        im = Image.open(io.BytesIO(b)); im.load()
        return None if min(im.size) < 400 else im
    except Exception:
        return None

def months(start, n):
    y, m = int(start[:4]), int(start[4:])
    for _ in range(n):
        yield f"{y}{m:02d}"; m += 1
        if m > 12: y, m = y + 1, 1

def bases(slug, ym, size, c):
    L = [f"iphone-{slug}-finish-select-{ym}-{size}-{c}", f"iphone-{slug}-finish-select-{c}-{ym}", f"iphone-{slug}-{c}-select-{ym}",
         f"iphone-{slug}-{c}-select-{ym[:4]}", f"iphone-{slug}-{c}-select", f"refurb-iphone-{slug}-{c}-{ym}"]
    return L

def find_base(slug, ym, size, code, cym):
    first = cym or ym
    for c in ALT.get(code, [code]):
        for n in bases(slug, first, size, c):
            im = img(n)
            if im: return n, im
    for c in ALT.get(code, [code]):
        for mo in months(first, 40):
            for n in (f"refurb-iphone-{slug}-{c}-{mo}", f"iphone-{slug}-{c}-select-{mo}", f"iphone-{slug}-finish-select-{mo}-{size}-{c}"):
                im = img(n)
                if im: return n, im
    return None, None

def save(im, rel):
    im = im.convert("RGB"); im.thumbnail((2000, 2000)); os.makedirs(os.path.dirname(f"{OUT}/{rel}"), exist_ok=True)
    im.save(f"{OUT}/{rel}", "WEBP", quality=90)
    return im.size

def color_job(mid, slug, ym, size, code, cname, cym):
    n, im = find_base(slug, ym, size, code, cym)
    if not n: return code, cname, []
    got = []
    for k, (nn, ii) in enumerate([(n, im)] + [(n + f"_AV{k}", img(n + f"_AV{k}")) for k in range(1, 9)]):
        if ii is None: continue
        rel = f"apple/{mid}/{code}-{k}.webp"; w, h = save(ii, rel); got.append({"f": rel, "src": BASE + nn, "w": w, "h": h, "angle": "AV%d" % k if k else "main"})
    return code, cname, got

def newsroom(mid, name):
    out, seen = [], set()
    for a in ART.get(mid, []):
        try: h = get(NR + a).decode("utf-8", "replace")
        except Exception as e: log.setdefault(str(mid), []).append(f"newsroom miss {a}: {e}"); continue
        for u in re.findall(r"(?:https://www\.apple\.com)?(/newsroom/images/[^\"'\s)]+?\.(?:jpg|png))", h):
            fn = u.rsplit("/", 1)[1]; base = re.sub(r"(_big|_inline|_full)?\.(jpg|png).*$", "", fn)
            if base in seen or NOT.search(fn) or not DEV.search(fn): continue
            short = name.lower().replace("iphone ", "iphone-").replace(" ", "-")
            if short not in fn.lower().replace("_", "-") and len(ART.get(mid, [])) and "lineup" not in fn.lower() and "hero" not in fn.lower():
                if not re.search(r"colou?r|finish|design", fn, re.I): continue
            seen.add(base)
            for cand in (re.sub(r"_inline|_full", "_big", u) + ".large_2x.jpg" if not u.endswith("large_2x.jpg") else u, u):
                try:
                    b = get("https://www.apple.com" + cand); im = Image.open(io.BytesIO(b)); im.load()
                    if min(im.size) < 600: continue
                    rel = f"apple/{mid}/press-{len(out)}.webp"; w, hh = save(im, rel)
                    out.append({"f": rel, "src": "https://www.apple.com" + cand, "w": w, "h": hh, "article": NR + a}); break
                except Exception:
                    continue
            time.sleep(.2)
    return out

def main():
    man = {}
    for mid, name, slug, ym, size, cols in M:
        with cf.ThreadPoolExecutor(6) as ex:
            res = list(ex.map(lambda c: color_job(mid, slug, ym, size, *c), cols))
        colors = {code: {"name": cname, "imgs": got} for code, cname, got in res if got}
        miss = [cname for code, cname, got in res if not got]
        if miss: log.setdefault(str(mid), []).append("нет в магазине Apple: " + ", ".join(miss))
        pr = newsroom(mid, name)
        if pr: colors["press"] = {"name": "Пресс-фото Apple Newsroom", "imgs": pr, "press": True}
        man[str(mid)] = {"name": name, "brand": "Apple", "found": bool(colors), "page": "https://www.apple.com/shop/buy-iphone",
                         "colors": colors, "rights": "Official Apple product image (apple.com / Apple Newsroom)", "missing_colors": miss}
        print(name, {c: len(v["imgs"]) for c, v in colors.items()}, "miss:", miss, flush=True)
        json.dump(man, open(f"{OUT}/manifest.json", "w"), ensure_ascii=False, indent=1)
    json.dump(log, open(f"{OUT}/log.json", "w"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
