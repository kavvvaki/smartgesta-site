import re
"""Сборка данных прототипа 3.0: сжатые данные (.txt = base64(gzip(json))) + фото (атласы карточек и полные снимки).

python pack_v3.py <json_dir(v2/data)> <media_dir(ветка media)> <out_dir(v3/data)>
"""
import base64, gzip, json, os, sys, shutil, collections
from PIL import Image

src, out = sys.argv[1], sys.argv[2]
medias = sys.argv[3:]
EXCL = {"home-appliances"}
CARD_MAX = int(os.environ.get("CARD_MAX", "2600"))
FULL_FILES_MAX = int(os.environ.get("FULL_FILES_MAX", "330"))
FULL_BYTES_MAX = int(os.environ.get("FULL_BYTES_MAX", str(16 * 1024 * 1024)))
T, G = int(os.environ.get("TILE", "288")), 7
shutil.rmtree(out, ignore_errors=True)
for d in ("c", "d", "img", "full"): os.makedirs(f"{out}/{d}", exist_ok=True)

def put(rel, obj):
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()
    open(f"{out}/{rel}", "w").write(base64.b64encode(gzip.compress(raw, 9)).decode())

dm = collections.defaultdict(dict)
bnames = json.load(open(f"{src}/meta.json"))["brands"]
for root, _, files in os.walk(src):
    for f in files:
        if not f.endswith(".json") or f.rsplit("-", 1)[0].replace(".json", "") in EXCL or f[:-5] in EXCL: continue
        rel = os.path.relpath(os.path.join(root, f), src)
        if rel.startswith("d/"):
            dm[f.rsplit("-", 1)[0]].update(json.load(open(os.path.join(root, f))))
        else:
            put(rel[:-5] + ".txt", json.load(open(os.path.join(root, f))))
for c, v in dm.items(): put(f"d/{c}.txt", v)

wanted = {w["id"]: w for w in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../media/wanted.json")))}
md, mdir, msrc = {}, {}, {}
_mp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../v2/merged.json")
merged = json.load(open(_mp)) if os.path.exists(_mp) else {}   # слитые варианты отдают фото базовой модели
for media in medias:
    if os.path.exists(f"{media}/media.json"):
        for k0, v in json.load(open(f"{media}/media.json")).items():
            k = merged.get(k0, k0)
            _y = [int(y) for y in re.findall(r"\b(19[5-9]\d|20[01]\d)\b", (v.get("desc") or "") + " " + (v.get("label") or ""))]
            if _y or re.search(r"\b(1st|2nd|3rd|[4-9]th) generation\b", v.get("label") or "", re.I): continue  # фото старой модели — не показываем
            if k not in md or len(v["images"]) > len(md[k]["images"]): md[k] = v; mdir[k] = media; msrc[k] = k0
in_export = set()
for f in os.listdir(f"{src}/c"):
    for r in json.load(open(f"{src}/c/{f}"))["rows"]: in_export.add(r[0])
ready = set()
for f in os.listdir(f"{src}/c"):
    for r in json.load(open(f"{src}/c/{f}"))["rows"]:
        if r[4]: ready.add(r[0])
items = []
for k, v in md.items():
    mid = int(k)
    media = mdir[k]
    if v["cat"] in EXCL or not os.path.exists(f"{media}/card/{msrc[k]}.webp"): continue
    if mid not in in_export: continue  # только модели, которые есть в каталоге (с 2020 года)
    w = wanted.get(mid, {})
    import re
    tok = lambda x: set(t for t in re.sub(r"[^a-z0-9]+", " ", str(x).lower()).split() if t)
    nt, lt = tok(w.get("name", "")), tok(v.get("label", ""))
    if nt and not nt <= lt | tok(w.get("brand", "")): continue
    if re.search(r"alert|screenshot|screen shot|interface|test message", v["images"][0]["file"], re.I): continue
    items.append((v["cat"], mid, w.get("year") or 0, mid in ready, v))
wanted.update({w["id"]: w for w in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../media/wanted2.json")))} if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../media/wanted2.json")) else {})
# порядок: готовые, новее, затем по категории
items.sort(key=lambda x: (not x[4]["images"][0].get("studio", False), not x[3], -x[2]))
by_cat = collections.defaultdict(list)
for it in items: by_cat[it[0]].append(it)
# равномерно по категориям, чтобы лимит не съели одни телефоны
order = []
while any(by_cat.values()) and len(order) < CARD_MAX:
    for c in list(by_cat):
        if by_cat[c]: order.append(by_cat[c].pop(0))
        if len(order) >= CARD_MAX: break

ids, top = {}, collections.defaultdict(list)
atlas = None; a_idx = -1; t_idx = G * G
for cat, mid, year, rd, v in order:
    if t_idx >= G * G:
        if atlas: atlas.save(f"{out}/img/a{a_idx}.webp", "WEBP", quality=64, method=5)
        a_idx += 1; t_idx = 0; atlas = Image.new("RGBA", (T * G, T * G), (0, 0, 0, 0))
    im = Image.open(f"{mdir[str(mid)]}/card/{msrc[str(mid)]}.webp").convert("RGBA"); im.thumbnail((T, T), Image.LANCZOS)
    x = (t_idx % G) * T + (T - im.width) // 2; y = (t_idx // G) * T + (T - im.height) // 2
    atlas.paste(im, (x, y))
    cr = [[i.get("author", ""), i.get("license", ""), i.get("page", "")] for i in v["images"]]
    ids[mid] = [a_idx, t_idx, 0, cr, -1, 0, [i.get("tag", "front") for i in v["images"]], 1 if v["images"][0].get("studio") else 0]; top[cat].append(mid); t_idx += 1
if atlas: atlas.save(f"{out}/img/a{a_idx}.webp", "WEBP", quality=64, method=5)

# полные снимки для витрины: по кругу из категорий, самые новые и проверенные
PRI = ["phones", "cars", "laptops", "motorcycles", "gpus", "tablets", "smartwatches", "aircraft", "trucks", "helicopters", "boats-yachts", "cpus", "drones", "buses", "rail", "tractors", "cameras"]
files = 0; size = 0; pos = collections.Counter()
FW, FH = 900, 675
strip_cur = None; strip_no = -1; pending = []
def flush():
    global strip_cur, strip_no, pending
    if not strip_cur: return
    strip_no += 1
    st = Image.new("RGBA", (FW, FH * len(strip_cur)), (0, 0, 0, 0))
    for k, fr in enumerate(strip_cur): st.paste(fr, (0, FH * k))
    st.save(f"{out}/full/s{strip_no}.webp", "WEBP", quality=66, method=5)
    for m in pending: ids[m][4] = strip_no
    strip_cur = []; pending = []
done = False
while not done:
    done = True
    for c in PRI:
        lst = top.get(c, [])
        if pos[c] >= len(lst): continue
        mid = lst[pos[c]]; pos[c] += 1; done = False
        n = 0; add = []
        for i in range(int(os.environ.get("PER_MODEL", "6"))):
            p = f"{mdir[str(mid)]}/full/{msrc[str(mid)]}_{i}.webp"
            if not os.path.exists(p): break
            add.append(p)
        if not add or files + len(add) > FULL_FILES_MAX or size + sum(os.path.getsize(p) for p in add) > FULL_BYTES_MAX: continue
        frames = []
        for p in add:
            im = Image.open(p).convert("RGBA"); im.thumbnail((FW, FH), Image.LANCZOS)
            fr = Image.new("RGBA", (FW, FH), (0, 0, 0, 0)); fr.paste(im, ((FW - im.width) // 2, (FH - im.height) // 2)); frames.append(fr)
        if strip_cur is None or len(strip_cur) + len(frames) > 12: flush(); strip_cur = []
        ids[mid][2] = len(frames); ids[mid][5] = len(strip_cur)
        pending.append(mid); strip_cur += frames; files += len(frames); size += 60000 * len(frames)
        if files >= FULL_FILES_MAX or size >= FULL_BYTES_MAX: done = True; break
flush()
# лента выходов
def fmt(k, v):
    if v is None: return None
    if k == "ram_gb" or k == "memory_gb": return (f"{v/1024:g} ТБ" if v >= 1024 else f"{v:g} ГБ") + (" ОЗУ" if k == "ram_gb" else " видеопамяти")
    if k == "battery_mah": return f"{int(v):,} mAh".replace(",", " ")
    if k == "display_size_in": return f"{v:g}″".replace(".", ",")
    if k == "weight_g": return f"{v:g} г" if v < 1000 else f"{v/1000:g} кг".replace(".", ",")
    if k == "cores": return f"{int(v)} ядер"
    if k == "boost_clock_ghz": return f"до {v:g} ГГц".replace(".", ",")
    if k == "fp32_tflops": return f"{v:g} TFLOPS"
    if k == "tdp_w": return f"{int(v)} Вт"
    if k == "refresh_hz": return f"{int(v)} Гц"
    if k == "charging_wired_w": return f"зарядка {v:g} Вт"
    return None
feed = []
for f in os.listdir(f"{src}/c"):
    cat = f[:-5]
    if cat in EXCL: continue
    C = json.load(open(f"{src}/c/{f}")); det = dm.get(cat, {})
    for r in C["rows"]:
        if not r[4]: continue
        dd = det.get(str(r[0]), {}).get("s", {}).get("release_date", [None])[0]
        if not isinstance(dd, str) or len(dd) != 10 or dd.endswith("-01-01") or dd > "2026-12-13" or dd < "2024-01-01": continue
        sp = [x for x in (fmt(k, r[8 + j]) for j, k in enumerate(C["nums"])) if x][:4]
        feed.append(dict(c=cat, i=r[0], b=bnames[r[1]], n=r[2], d=dd, s=sp))
feed.sort(key=lambda x: (x["d"], len(x["s"])), reverse=True)
cnt = collections.Counter(); f2 = []
for x in feed:
    k = (x["d"][:7], x["b"], x["c"])
    if len(x["s"]) < 2 or cnt[k] >= 3: continue
    cnt[k] += 1; f2.append(x)
put("feed.txt", f2[:900])
put("media.txt", dict(ids=ids, top=top, t=T, g=G, fw=FW, fh=FH))
tot = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(out) for f in fs)
print(f"cards {len(ids)} atlases {a_idx + 1} full files {files} ({size // 1024} KB) total {tot // 1024 // 1024} MB")
