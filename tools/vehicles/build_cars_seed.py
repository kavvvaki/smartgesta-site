"""Сид легковых (и малых фургонов) 2020+ для data/seed/vehicles/.
Источники:
  1) tools/vehicles/data/wp_cars_introduced.tsv — английская Википедия, категории «Cars introduced in YYYY» (2020–2026),
     выгружены через API 14.12.2026. Год = год представления модели (категория статьи). Концепты/гоночные помечены excluded.
  2) tools/vehicles/data/cars_extra.tsv — модели, которых нет в этих категориях (российские марки, новые поколения),
     каждая со своей ссылкой на источник.
Запуск: python tools/vehicles/build_cars_seed.py  → data/seed/vehicles/cars_wikipedia_2026-12-14.json (сортировка: новые сверху)."""
import csv, json, os, re, urllib.parse
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, "tools/vehicles/data")
MULTI = ["Alfa Romeo", "Aston Martin", "Land Rover", "Range Rover", "Rolls-Royce", "Mercedes-Benz", "Mercedes-AMG", "Lynk & Co",
         "Gordon Murray Automotive", "Great Wall", "De Tomaso", "Faraday Future", "Isotta Fraschini", "Touring Superleggera",
         "Red Bull", "Rising Auto", "Small Sports Car", "LS Auto", "Ji Yue", "Kama", "Abarth Classiche", "Lotus-Radford",
         "Apollo", "Elation", "Naran", "Wells", "Meyers Manx", "SAIC Rising", "Foton Smart", "Hurtan", "IsoRivolta"]
BRAND_FIX = {"Li": "Li Auto", "Moskvitch": "Moskvich", "IM": "IM Motors", "Kama": "Atom", "Range Rover": "Land Rover", "Lotus-Radford": "Radford",
             "Abarth Classiche": "Abarth", "SAIC Rising": "Rising Auto", "Foton Smart": "Foton", "GWM": "Great Wall",
             "Great Wall": "Great Wall", "Mercedes-AMG": "Mercedes-AMG", "Tank": "Tank", "Freelander": "Freelander",
             "MGS5": "MG", "MGS6": "MG", "MG4": "MG", "Slate": "Slate Auto", "Firefly": "Firefly", "Helmet": "Helmet",
             "Project": None, "Shell": None}
VANS = {"Ford Transit City", "VinFast EC Van", "Kia PV5", "Kia PV7", "Farizon SV", "Iveco eMoovy", "Iveco eDaily", "Rivian EDV",
        "Arrival Van", "Foton Toano Grand-V", "JAC Van Baolu", "Maxus Dana V1", "Hyundai ST1", "LEVC VN5", "Farizon Xingxiang V",
        "Farizon Xingxiang V7E", "Foton View i-series", "Karry Porpoise", "Farizon Xingfuhao", "Canoo MPDV", "Kuayue Xingguang",
        "Kuayue Xingta", "Kuayue Kuayuexing", "Wuling Yangguang", "Wuling Yangguang L", "Wuling Yangguang Pro", "Mercedes-Benz VLE"}
STRIP = re.compile(r"\s*\((vehicle|electric vehicle|supercar|automobile)\)$")

def split(title):
    for b in sorted(MULTI, key=len, reverse=True):
        if title.startswith(b + " "):
            return b, title[len(b) + 1:]
    p = title.split(" ", 1)
    return (p[0], p[1]) if len(p) == 2 else (p[0], p[0])

def wp(title, lang="en"):
    return f"https://{lang}.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"))

def main():
    out, seen = [], set()
    for r in csv.DictReader(open(os.path.join(D, "wp_cars_introduced.tsv")), delimiter="\t"):
        if r["flag"] == "excluded":
            continue
        t = r["title"]; b, n = split(STRIP.sub("", t))
        b = BRAND_FIX.get(b, b)
        if b is None:
            continue
        cat = "vans" if t in VANS else "cars"
        out.append({"cat": cat, "brand": b, "name": n, "year": int(r["year"]), "url": wp(t),
                    "specs": {}, "basis": "introduced"})
    for r in csv.DictReader(open(os.path.join(D, "cars_extra.tsv")), delimiter="\t"):
        out.append({"cat": r["cat"], "brand": r["brand"], "name": r["name"], "year": int(r["year"]), "url": r["url"],
                    "specs": {}, "basis": r["basis"]})
    uniq = []
    for m in out:
        k = (m["cat"], m["brand"].lower(), m["name"].lower())
        if k in seen:
            continue
        seen.add(k); uniq.append(m)
    uniq.sort(key=lambda m: (-m["year"], m["brand"].lower(), m["name"].lower()))
    seed = {"note": "Легковые и малые фургоны 2020+: англ. Википедия «Cars introduced in YYYY» (год представления) + ручные дополнения "
                    "с источниками (российские марки, новые поколения). Порядок: от новых к старым. basis: introduced = год премьеры, "
                    "sales = год начала продаж/производства.",
            "categories": [], "specs": {}, "models": uniq}
    os.makedirs(os.path.join(ROOT, "data/seed/vehicles"), exist_ok=True)
    p = os.path.join(ROOT, "data/seed/vehicles/cars_wikipedia_2026-12-14.json")
    json.dump(seed, open(p, "w"), ensure_ascii=False, indent=0)
    from collections import Counter
    print(len(uniq), Counter(m["year"] for m in uniq), Counter(m["cat"] for m in uniq), len({m["brand"] for m in uniq}), "brands")

if __name__ == "__main__":
    main()
