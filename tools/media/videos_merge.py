"""Видео бренда (из yt_brand.py) → data/videos.txt сайта. Порядок: официальные на английском (глобальный, США, Великобритания, Индия…),
затем официальные других стран, затем обзоры. Строгое соответствие варианта: у модели «5G» в названии ролика должно быть 5G, если есть и 4G-модель.
python tools/media/videos_merge.py SITE yt.json MODELS.json"""
import base64, gzip, html, json, re, sys
site, yt, models = sys.argv[1], json.load(open(sys.argv[2])), json.load(open(sys.argv[3]))
def L(p): return json.loads(gzip.decompress(base64.b64decode(open(p).read())))
def S(p, d): open(p, "w").write(base64.b64encode(gzip.compress(json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode(), 9)).decode())
V = L(f"{site}/data/videos.txt")
names = {str(m["id"]): m["name"] for m in models}
base = lambda n: re.sub(r"\s*5G$", "", n)
pairs = {base(n) for n in names.values() if n.endswith("5G")} & {n for n in names.values() if not n.endswith("5G")}
PRI = ["Samsung", "Samsung US", "Samsung UK", "Samsung India", "Samsung Australia", "Samsung Canada", "Samsung Singapore", "Samsung Philippines"]
def rank(v):
    if v["source_type"] != "manufacturer": return 100
    ch = v["channel"].strip()
    return PRI.index(ch) if ch in PRI else 50
n = 0
for k, lst in yt.items():
    nm = names.get(k, "")
    keep = []
    for v in lst:
        v["title"] = html.unescape(v["title"])
        t = v["title"].lower()
        if nm.endswith("5G") and base(nm) in pairs and "5g" not in t: continue
        keep.append(v)
    keep.sort(key=rank)
    seen = set(); keep = [x for x in keep if not (x['title'].strip().lower() in seen or seen.add(x['title'].strip().lower()))]  # один ролик, залитый дважды
    if keep: V[k] = keep[:5]; n += 1
S(f"{site}/data/videos.txt", V)
print("моделей с видео", n)
