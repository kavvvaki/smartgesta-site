"""Технические характеристики Samsung с официального пресс-центра Samsung Mobile Press (вкладка Tech Specs).
Берём только то, что однозначно извлекается; значения переводим на русский.
  python tools/site/smp_specs.py tools/media/samsung_models.json [--patch-site SITE]
Выход: data/seed/samsung_smp_specs_<дата>.json (manual_seed), с --patch-site — значения в SITE/data/d/phones.txt."""
import base64, datetime, gzip, html, json, os, re, sys, time, urllib.request
sys.path.insert(0, "tools/media")
from smp import slugs, key, SL
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36"}
SITE = "https://www.samsungmobilepress.com"

def get(u):
    for i in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404: return ""
        except Exception: pass
        time.sleep(3 * (i + 1))
    return ""

LABELS = ["Display", "Dimensions & Weight", "Camera", "Memory & Storage", "Battery", "Charging", "OS", "Network & Connectivity",
          "Water Resistance", "Processor", "AP", "Payment", "Sensors", "Authentication", "Audio", "Video", "S Pen", "Durability",
          "Color", "Colors", "Material", "Main Display", "Cover Screen", "Cover Display", "Dimensions", "Weight"]

def blocks(h):
    """Таблица характеристик лежит HTML-строкой внутри данных страницы (RSC): раскодируем и читаем строки «название — значение»."""
    from bs4 import BeautifulSoup
    t = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), h)
    t = t.replace('\\"', '"').replace("\\r", " ").replace("\\n", "\n").replace("\\t", " ")
    i = t.find("<table")
    if i < 0: return []
    soup = BeautifulSoup(t[i:t.find("</table>", i) + 8], "lxml"); res = []
    for tr in soup.find_all("tr"):
        td = tr.find_all(["td", "th"])
        if len(td) < 2: continue
        lab = td[0].get_text(" ", strip=True).replace("\xa0", " ")
        lines = [x.strip().replace("\xa0", " ") for x in td[1].get_text("\n").split("\n") if x.strip() and x.strip() not in ("·",)]
        res.append([lab, [re.sub(r"^·\s*", "", x) for x in lines]])
    return res

def models_on_page(bl, k):
    """Страница серии (S24 + S24+) — значения через «/» или по модели; берём только общие или явно наши."""
    return bl

def num(s): return float(s.replace(",", ""))

def parse(bl, name):
    sp = {}
    for lab, L in bl:
        main = [x for x in L if not x.startswith("*") and not re.fullmatch(r"[*®™,:]+", x)]
        txt = re.sub(r"\s+([,:])", r"\1", " ".join(main))
        if lab in ("Display", "Main Display"):
            m = re.search(r"(\d+(?:\.\d+)?)-inch", txt)
            if m and "display_size_in" not in sp: sp["display_size_in"] = num(m.group(1))
            m = re.search(r"\b(Q?HD\+|FHD\+|QXGA\+|WQXGA\+)", txt)
            if m: sp["display_resolution"] = m.group(1)
            m = re.search(r"((?:Dynamic |Super |)AMOLED(?: 2X)?|TFT LCD|PLS LCD|LCD)", txt)
            if m: sp["display_type"] = m.group(1).strip()
            m = re.search(r"(\d{2,3})\s?Hz", txt)
            if m: sp["refresh_hz"] = int(m.group(1))
        elif lab in ("Cover Screen", "Cover Display"):
            m = re.search(r"(\d+(?:\.\d+)?)-inch", txt)
            if m: sp["display_outer"] = f"{m.group(1)}″"
        elif lab in ("Dimensions & Weight", "Dimension & Weight", "Dimensions", "Weight", "Folded"):
            m = re.search(r"(\d+(?:\.\d+)?)\s?x\s?(\d+(?:\.\d+)?)\s?x\s?(\d+(?:\.\d+)?)\s?mm", txt)
            if m and "width_mm" not in sp:
                a, b, c = sorted([num(m.group(1)), num(m.group(2)), num(m.group(3))])
                sp["depth_mm"], sp["width_mm"], sp["height_mm"] = a, b, c
            m = re.search(r"(\d{2,3}(?:\.\d)?)\s?g\b", txt)
            if m and "weight_g" not in sp: sp["weight_g"] = num(m.group(1))
        elif lab in ("Camera", "Rear Triple Camera", "Rear Camera", "Rear Dual Camera", "Rear Quad Camera", "Cover Camera", "Under Display Camera"):
            mps = [int(x) for x in re.findall(r"(\d{1,3})\s?MP\s+(?:Wide|Main|Ultra-Wide|Telephoto|Macro|Depth|Front|Selfie|Cover)", txt)]
            w = re.search(r"(\d{1,3})\s?MP\s+(?:Wide|Main)", txt)
            if w: sp["camera_main_mp"] = int(w.group(1))
            f = re.search(r"(\d{1,3})\s?MP\s+(?:Front|Selfie)", txt)
            if f: sp["front_camera_mp"] = int(f.group(1))
            lens = []
            for nm, ru in (("Ultra-Wide", "сверхширокоугольная"), ("Main", "основная"), ("Wide", "широкоугольная"), ("Telephoto", "телефото"), ("Macro", "макро"), ("Depth", "датчик глубины")):
                for m in re.finditer(r"(\d{1,3})\s?MP\s+" + nm + r"\b", txt):
                    if nm == "Wide" and txt[max(0, m.start(1) - 0):m.end()].find("Ultra") >= 0: continue
                    lens.append(f"{m.group(1)} Мп {ru}")
            if lens: sp["camera_lenses"] = list(dict.fromkeys(lens))
            z = re.findall(r"(\d+(?:\.\d+)?)x Optical", txt)
            if z: sp["optical_zoom_x"] = max(num(x) for x in z)
        elif lab == "Memory & Storage":
            st = sorted({int(x) * (1024 if u == "TB" else 1) for x, u in re.findall(r"(?:\+|with)\s?(\d+)\s?(GB|TB)", txt)})
            ram = sorted({int(x) for x in re.findall(r"(\d+)\s?(?:GB)?\s?(?:\+|Memory with)\s?\d+\s?(?:GB|TB)", txt)})
            if st: sp["storage_options_gb"] = st
            if ram: sp["ram_gb"] = max(ram)
        elif lab == "Battery":
            m = re.search(r"([\d,]{4,6})\s?mAh", txt)
            if m: sp["battery_mah"] = int(num(m.group(1)))
        elif lab == "Charging":
            w = [int(x) for x in re.findall(r"(\d{2,3})\s?W\b", txt)]
            if w: sp["charging_wired_w"] = max(w)
            if re.search(r"Wireless Charging", txt, re.I): sp["wireless_charging"] = "есть"
        elif lab == "OS":
            sp["os"] = " · ".join(main[:2])
        elif lab in ("Processor", "AP"):
            sp["soc"] = re.sub(r"\s+", " ", txt.replace("®", "").replace("™", "")).strip()
        elif lab == "Network & Connectivity":
            if re.search(r"\b5G\b", txt): sp["network_5g"] = "есть"
            m = re.search(r"Wi-?Fi (7|6E|6|5)", txt)
            if m: sp["wifi"] = "Wi-Fi " + m.group(1)
            m = re.search(r"Bluetooth®?\s?v?\s?(\d\.\d)", txt)
            if m: sp["bluetooth"] = m.group(1)
            if "UWB" in txt: sp["uwb"] = "есть"
        elif lab in ("Water Resistance", "Water & Dust Resistance", "Durability"):
            m = re.search(r"IP\d\d", txt)
            if m: sp["ip_rating"] = m.group(0)
        elif lab == "Sensors":
            pass
        elif lab in ("Color", "Colors"):
            sp["colors"] = [c.strip() for c in re.split(r",|/", re.sub(r"\[[^\]]*\]", ",", main[0] if main else "")) if c.strip()][:12]
    return sp

def main():
    L = json.load(open(sys.argv[1])); res = {}; cache = {}
    for m in L:
        k = key(m["name"]); got = None
        for sl in slugs(m["name"]):
            if sl not in cache: cache[sl] = blocks(get(f"{SITE}/media-assets/{sl}?tab=specs"))
            bl = cache[sl]
            if not bl: continue
            # страница серии: значения других моделей серии не берём, если название не совпадает со слагом
            if key(sl.replace("galaxy-", "").replace("-", " ")) != k: continue
            got = (sl, parse(bl, m["name"])); break
        if got and got[1]:
            res[str(m["id"])] = {"name": m["name"], "url": f"{SITE}/media-assets/{got[0]}?tab=specs", "specs": got[1]}
            print(m["id"], m["name"], len(got[1]), flush=True)
    today = datetime.date.today().isoformat()
    json.dump({"note": "Samsung Mobile Press, Tech Specs; значения переведены на русский", "models": res}, open(f"data/seed/samsung_smp_specs_{today}.json", "w"), ensure_ascii=False, indent=1)
    if "--patch-site" in sys.argv:
        site = sys.argv[sys.argv.index("--patch-site") + 1]
        Lf = lambda f: json.loads(gzip.decompress(base64.b64decode(open(f).read().strip())))
        S = lambda f, o: open(f, "w").write(base64.b64encode(gzip.compress(json.dumps(o, separators=(",", ":"), ensure_ascii=False).encode(), 9)).decode())
        dd = Lf(f"{site}/data/d/phones.txt")
        for mid, v in res.items():
            e = dd.setdefault(mid, {"s": {}, "src": [], "lic": [], "tr": "A", "v": [], "nv": 0, "life": None})
            for kk, val in v["specs"].items(): e["s"][kk] = [val, 1, 1]
            e["tr"] = "A"
            if "samsung" not in e["src"]: e["src"].insert(0, "samsung")
        S(f"{site}/data/d/phones.txt", dd); print("site patched", len(res))

if __name__ == "__main__":
    main()
