"""Собирает список кадров для pack_cutouts.py: вырезки BiRefNet из снимков Samsung Mobile Press + прозрачные рендеры T-Mobile/Verizon.
python tools/media/samsung_items.py OUT.json --smp DIR[,DIR...] --cut DIR --car DIR [--models MODELS.json]"""
import json, os, re, sys, glob
a = sys.argv; out = a[1]
smp = a[a.index("--smp") + 1].split(",") if "--smp" in a else []
cut = a[a.index("--cut") + 1] if "--cut" in a else None
car = a[a.index("--car") + 1] if "--car" in a else None
names = {str(m["id"]): m["name"] for m in json.load(open(a[a.index("--models") + 1]))} if "--models" in a else {}
def ccode(c):
    c = re.sub(r"(fronttable|sidetable|table|closedr|closed|wide|left|right|front|back|side|top|bottom|open|folded|unfolded)+$", "", c.lower())
    return re.sub(r"[^a-z]", "", c)
def pretty(code):
    try:
        import wordninja; return " ".join(w.capitalize() for w in wordninja.split(code))
    except Exception: return code.capitalize()
cuts = {}
if cut:
    for f in glob.glob(f"{cut}/**/*.png", recursive=True):
        mid, fn = f.split("/")[-2], os.path.basename(f)[:-4]
        cuts[(mid, fn)] = f
items = {}
for d in smp:
    man = json.load(open(f"{d}/manifest.json"))
    for mid, m in man.items():
        if not m.get("found"): continue
        it = items.setdefault(mid, {"name": names.get(mid, m["name"]), "brand": "Samsung", "page": m.get("page", ""), "colors": {}})
        for col, c in m["colors"].items():
            code = ccode(col)
            if code in ("", "eco", "box", "package", "packaging"): continue
            for im in c["imgs"]:
                fn = os.path.basename(im["f"])[:-4]
                f = cuts.get((mid, fn))
                if not f: continue
                it["colors"].setdefault(code, {"name": pretty(code), "imgs": []})["imgs"].append(
                    {"f": f, "who": "Samsung Mobile Press", "src": m.get("page", ""), "lic": "© Samsung, пресс-материалы"})
if car and os.path.exists(f"{car}/carriers.json"):
    cj = json.load(open(f"{car}/carriers.json"))
    for mid, cols in cj.items():
        it = items.setdefault(mid, {"name": names.get(mid, mid), "brand": "Samsung", "page": "", "colors": {}})
        for col, lst in cols.items():
            code = ccode(col)
            nm = it["name"].lower()
            if code in ("", "eco", "box", "package", "packaging"): continue
            if (code.startswith("ult") and "ultra" not in nm) or (code.startswith("plus") and "+" not in nm): continue
            code = next((c for c in it["colors"] if c != code and (c.endswith(code) or code.endswith(c))), code)
            dst = it["colors"].setdefault(code, {"name": pretty(code), "imgs": []})["imgs"]
            for x in lst:
                u = (x.get("src", "") + " " + x.get("page", "")).lower()
                if any(w in u and w not in it["name"].lower() for w in ("ultra", "plus", "-fe", "edge", "flip", "fold")): continue
                f = x["f"] if os.path.isabs(x["f"]) else os.path.join(os.path.dirname(car.rstrip("/")), x["f"])
                if not os.path.exists(f): f = x["f"]
                dst.append({"f": f, "who": re.sub(r"\s*\(.*\)", "", x.get("who", "")), "src": x.get("page") or x.get("src", ""), "lic": "© Samsung (рендер для продавцов)"})
items = {k: v for k, v in items.items() if any(c["imgs"] for c in v["colors"].values())}
json.dump(items, open(out, "w"), ensure_ascii=False, indent=0)
print("моделей", len(items), "кадров", sum(len(c["imgs"]) for v in items.values() for c in v["colors"].values()))
