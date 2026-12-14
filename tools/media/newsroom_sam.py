"""Samsung Newsroom (news.samsung.com, региональные пресс-центры): пресс-изображения моделей, которых нет на Samsung Mobile Press.
Ищем статьи через RSS-ленты тегов (/<регион>/tag/<тег>/feed), берём картинки статьи в полном размере.
Цвет — из имени файла (…_Black…), иначе снимок идёт в общую галерею пресс-фото.
python tools/media/newsroom_sam.py MODELS.json OUTDIR  → OUTDIR/manifest.json (формат presskit)"""
import io, json, os, re, sys, time, urllib.request
from PIL import Image
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36"
REG = ["uk", "in", "global", "africa_en", "my", "sg", "ph", "au", "ca", "za", "ie", "nz", "levant", "id", "vn", "th", "us"]
COL = ["black", "white", "blue", "red", "green", "violet", "purple", "pink", "gold", "silver", "gray", "grey", "orange", "yellow",
       "mint", "lavender", "navy", "graphite", "cream", "brown", "bronze", "copper", "peach", "lime", "lilac", "beige", "teal", "olive"]
VAR = {"plus", "ultra", "fe", "lite", "pro", "prime", "core", "s", "e", "edge", "5g", "4g", "neo", "max", "edition"}

def get(u, tries=2):
    for i in range(tries):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404, 410): return None
        except Exception: pass
        time.sleep(3)
    return None

def toks(s): return re.findall(r"[a-z0-9]+", s.lower().replace("+", " plus "))

def model_toks(name):
    t = toks(re.sub(r"\s+20\d\d$", "", name))
    t = [x for x in t if x not in ("5g", "4g", "lte")]
    return t if t[:1] == ["galaxy"] else ["galaxy"] + t

def title_match(mt, title):
    tt = [x for x in toks(title)]
    n = len(mt)
    for i in range(len(tt) - n + 1):
        if tt[i:i + n] == mt:
            nxt = tt[i + n] if i + n < len(tt) else ""
            if nxt in VAR - {"5g", "4g"}: continue
            return True
    return False

def tags(name):
    mt = model_toks(name)
    core = "-".join(mt)                                   # galaxy-m31
    short = "-".join(mt[1:]) if mt and mt[0] == "galaxy" else core
    return list(dict.fromkeys([core, short, core + "-5g", short + "-5g", core.replace("galaxy-", "galaxy"), short.replace("-", "")]))

def full(u):
    return re.sub(r"-\d{2,4}x\d{2,4}(\.\w+)$", r"\1", u)

def article_imgs(h):
    s = h.decode("utf8", "ignore")
    urls = re.findall(r"https://img\.global\.news\.samsung\.com/[a-z_]+/wp-content/uploads/\d{4}/\d{2}/[^\"'\s<>?]+?\.(?:png|jpe?g)", s)
    out = []
    for u in urls:
        u = full(u)
        if re.search(r"logo|banner|qr|icon|thumb|_kv|-kv|keyvisual|infographic|lifestyle|livestream|event|ceo|interview|people", u, re.I): continue
        if u not in out: out.append(u)
    return out

def colour_of(u):
    f = os.path.basename(u).lower()
    for c in COL:
        if re.search(r"(^|[^a-z])" + c + r"([^a-z]|$)", f): return "gray" if c == "grey" else c
    return None

def main():
    models, out = sys.argv[1:3]
    L = json.load(open(models)); only = set(os.environ.get("ONLY", "").split()) - {""}
    man = json.load(open(f"{out}/manifest.json")) if os.path.exists(f"{out}/manifest.json") else {}
    seen_art = {}
    for m in L:
        mid = str(m["id"])
        if only and mid not in only: continue
        if mid in man: continue
        mt = model_toks(m["name"]); arts = []
        for reg in REG:
            for tg in tags(m["name"]):
                h = get(f"https://news.samsung.com/{reg}/tag/{tg}/feed")
                if not h: continue
                for it in re.findall(r"<item>(.*?)</item>", h.decode("utf8", "ignore"), re.S):
                    t = re.search(r"<title>(.*?)</title>", it, re.S); l = re.search(r"<link>(.*?)</link>", it, re.S)
                    if t and l and title_match(mt, re.sub(r"&#\d+;|&amp;", " ", t.group(1))):
                        link = l.group(1).split("?")[0]
                        if link not in arts: arts.append(link)
            if len(arts) >= 6: break
        imgs = []
        for a in arts[:8]:
            if a not in seen_art:
                h = get(a); seen_art[a] = article_imgs(h) if h else []
            for u in seen_art[a]:
                if u not in [x[0] for x in imgs]: imgs.append((u, a))
        d = f"{out}/samsung/{mid}"; cols = {}; n = 0
        for u, a in imgs[:40]:
            b = get(u)
            if not b: continue
            try:
                im = Image.open(io.BytesIO(b)); im.load()
                if min(im.size) < 500: continue
                im = im.convert("RGBA") if im.mode in ("RGBA", "LA", "P") else im.convert("RGB"); im.thumbnail((2400, 2400))
            except Exception: continue
            os.makedirs(d, exist_ok=True)
            c = colour_of(u) or "_press"
            f = f"samsung/{mid}/nr-{n}.{'png' if im.mode == 'RGBA' else 'jpg'}"; n += 1
            im.save(f"{out}/{f}")
            cols.setdefault(c, {"name": c.title() if c != "_press" else "Пресс-фото", "imgs": [], **({"press": True} if c == "_press" else {})})["imgs"].append(
                {"f": f, "src": a, "who": "Samsung Newsroom", "file": u})
        man[mid] = {"name": m["name"], "brand": "Samsung", "found": bool(cols), "page": arts[0] if arts else None, "colors": cols,
                    "rights": "Samsung Newsroom — пресс-материалы Samsung"}
        print(mid, m["name"], len(arts), "статей", {c: len(v["imgs"]) for c, v in cols.items()}, flush=True)
        json.dump(man, open(f"{out}/manifest.json", "w"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
