"""Поиск официальных страниц моделей по картам сайтов (sitemap.xml) сайтов брендов. Работает в GitHub Actions.
  python tools/vehicles/find_pages.py OUT_DIR [brand ...]
Выход: OUT/pages.json {key: {"url", "brand", "name", "year", "site"}} и OUT/pages_log.json (что не нашлось).
key = "<cat>|<brand>|<name>" (как в presskit-vehicles). Страница модели = самый короткий адрес, где есть название модели целиком."""
import glob, gzip, io, json, os, re, sys, time, urllib.parse, urllib.request
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36",
      "Accept-Language": "en-US,en;q=0.9"}
# потребительские сайты с конфигураторами/цветами (по одному-два рынка на марку; сначала глобальный/английский)
SITES = {
 "Toyota": ["https://www.toyota.com", "https://www.toyota.co.uk"], "Lexus": ["https://www.lexus.com"], "Honda": ["https://automobiles.honda.com", "https://www.honda.co.uk"],
 "Acura": ["https://www.acura.com"], "Nissan": ["https://www.nissanusa.com", "https://www.nissan.co.uk"], "Infiniti": ["https://www.infinitiusa.com"],
 "Mazda": ["https://www.mazdausa.com", "https://www.mazda.co.uk"], "Subaru": ["https://www.subaru.com"], "Mitsubishi": ["https://www.mitsubishicars.com", "https://www.mitsubishi-motors.com"],
 "Suzuki": ["https://www.marutisuzuki.com", "https://cars.suzuki.co.uk"], "Hyundai": ["https://www.hyundaiusa.com", "https://www.hyundai.com/worldwide"],
 "Kia": ["https://www.kia.com/us", "https://www.kia.com/uk"], "Genesis": ["https://www.genesis.com/us", "https://www.genesis.com/worldwide"],
 "BMW": ["https://www.bmwusa.com", "https://www.bmw.co.uk"], "Mini": ["https://www.miniusa.com"], "Mercedes-Benz": ["https://www.mbusa.com", "https://www.mercedes-benz.co.uk"],
 "Audi": ["https://www.audiusa.com", "https://www.audi.co.uk"], "Volkswagen": ["https://www.vw.com", "https://www.volkswagen.co.uk"],
 "Škoda": ["https://www.skoda.co.uk"], "Cupra": ["https://www.cupraofficial.co.uk"], "Porsche": ["https://www.porsche.com"], "Volvo": ["https://www.volvocars.com"],
 "Polestar": ["https://www.polestar.com"], "Ford": ["https://www.ford.com", "https://www.ford.co.uk"], "Lincoln": ["https://www.lincoln.com"],
 "Chevrolet": ["https://www.chevrolet.com"], "GMC": ["https://www.gmc.com"], "Cadillac": ["https://www.cadillac.com"], "Buick": ["https://www.buick.com"],
 "Jeep": ["https://www.jeep.com"], "Dodge": ["https://www.dodge.com"], "Ram": ["https://www.ramtrucks.com"], "Chrysler": ["https://www.chrysler.com"],
 "Fiat": ["https://www.fiat.co.uk"], "Alfa Romeo": ["https://www.alfaromeo.co.uk"], "Peugeot": ["https://www.peugeot.co.uk"], "Citroën": ["https://www.citroen.co.uk"],
 "DS": ["https://www.dsautomobiles.co.uk"], "Opel": ["https://www.opel.de"], "Renault": ["https://www.renault.co.uk"], "Dacia": ["https://www.dacia.co.uk"],
 "Alpine": ["https://www.alpinecars.com"], "Tesla": ["https://www.tesla.com"], "Rivian": ["https://rivian.com"], "Lucid": ["https://lucidmotors.com"],
 "Land Rover": ["https://www.landrover.com"], "Jaguar": ["https://www.jaguar.com"], "MG": ["https://www.mg.co.uk"], "BYD": ["https://www.byd.com"],
 "Zeekr": ["https://www.zeekrlife.com", "https://www.zeekr.eu"], "XPeng": ["https://www.heyxpeng.com"], "Nio": ["https://www.nio.com"],
 "Omoda": ["https://www.omodaauto.co.uk"], "Jaecoo": ["https://www.jaecoo.co.uk"], "Chery": ["https://www.cheryinternational.com"], "Geely": ["https://global.geely.com"],
 "Leapmotor": ["https://www.leapmotor-international.com"], "VinFast": ["https://vinfastauto.us", "https://vinfastauto.com"], "Mahindra": ["https://auto.mahindra.com"],
 "Tata": ["https://cars.tatamotors.com"], "Lada": ["https://www.lada.ru"], "Moskvich": ["https://moskvich-auto.ru"], "Haval": ["https://haval.ru"],
 "Tenet": ["https://tenet.ru"], "Solaris": ["https://solaris-auto.ru"], "Evolute": ["https://evolute.ru"], "XCite": ["https://xcite-auto.ru"],
 "Volga": ["https://volga-auto.com"], "Aurus": ["https://aurus.ru"], "Sollers": ["https://sollers-auto.com"], "Atom": ["https://atom.auto"],
 "Smart": ["https://www.smart.com"], "Lotus": ["https://www.lotuscars.com"], "Maserati": ["https://www.maserati.com"], "Ferrari": ["https://www.ferrari.com"],
 "Lamborghini": ["https://www.lamborghini.com"], "McLaren": ["https://cars.mclaren.com"], "Aston Martin": ["https://www.astonmartin.com"], "Bentley": ["https://www.bentleymotors.com"],
 "Rolls-Royce": ["https://www.rolls-roycemotorcars.com"], "Proton": ["https://www.proton.com"], "Perodua": ["https://www.perodua.com.my"], "KGM": ["https://www.kg-mobility.com"],
 "Scout": ["https://www.scoutmotors.com"], "INEOS": ["https://ineosgrenadier.com"], "Togg": ["https://www.togg.com.tr"], "Xiaomi": ["https://www.xiaomiev.com"],
}
SKIP = re.compile(r"offer|dealer|news|press|blog|compare|accessor|finance|lease|insurance|recall|owner|manual|careers|investor|legal|privacy|"
                  r"used|certified|pre-owned|stories|magazine|event|parts|service|warranty|faq|search|\.pdf|\.jpg|\.png", re.I)

def fetch(u):
    req = urllib.request.Request(u, headers=UA)
    with urllib.request.urlopen(req, timeout=40) as r:
        b = r.read()
    if u.endswith(".gz") or b[:2] == b"\x1f\x8b":
        b = gzip.decompress(b)
    return b.decode("utf-8", "ignore")

def sitemap_urls(site, cap=60000):
    seen, urls, q = set(), [], []
    try:
        rob = fetch(site.split("/", 3)[0] + "//" + site.split("/")[2] + "/robots.txt")
        q += re.findall(r"(?im)^sitemap:\s*(\S+)", rob)
    except Exception as e:
        print("robots fail", site, e)
    q += [site.rstrip("/") + "/sitemap.xml", site.split("/", 3)[0] + "//" + site.split("/")[2] + "/sitemap.xml"]
    while q and len(urls) < cap and len(seen) < 300:
        sm = q.pop(0)
        if sm in seen: continue
        seen.add(sm)
        try: x = fetch(sm)
        except Exception: continue
        locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", x)
        if "<sitemapindex" in x:
            # сначала английские/моделей карты
            locs.sort(key=lambda u: (0 if re.search(r"model|vehicle|car|product|page|en", u, re.I) else 1))
            q += locs
        else:
            urls += [u.replace("&amp;", "&") for u in locs]
    return urls

def toks(name):
    n = re.sub(r"\s*\([^)]*\)", "", name).lower().replace("+", " plus").replace("š", "s").replace("é", "e")
    return [t for t in re.split(r"[^a-z0-9а-я]+", n) if t]

def main():
    out = sys.argv[1]; only = set(sys.argv[2:])
    os.makedirs(out, exist_ok=True)
    models = []
    for p in sorted(glob.glob("data/seed/vehicles/*.json")):
        models += [m for m in json.load(open(p)).get("models", []) if m["cat"] in ("cars", "vans")]
    pages = json.load(open(f"{out}/pages.json")) if os.path.exists(f"{out}/pages.json") else {}
    log = {}
    for brand, sites in SITES.items():
        if only and brand not in only: continue
        ms = [m for m in models if m["brand"].lower() == brand.lower()]
        if not ms: continue
        allu = []
        for s in sites:
            u = sitemap_urls(s); print(brand, s, len(u), "urls", flush=True); allu += [(s, x) for x in u]
        for m in ms:
            key = f"{m['cat']}|{m['brand']}|{m['name']}"
            t = toks(m["name"])
            if not t: continue
            pat = re.compile(r"(?<![a-z0-9])" + r"[-_ ]?".join(map(re.escape, t)) + r"(?![a-z0-9])", re.I)
            cand = [(s, u) for s, u in allu if pat.search(urllib.parse.urlparse(u).path) and not SKIP.search(u)]
            if not cand:
                log[key] = "no url"; continue
            s, best = min(cand, key=lambda su: (len(urllib.parse.urlparse(su[1]).path.split("/")), len(su[1])))
            pages[key] = {"url": best, "brand": m["brand"], "name": m["name"], "year": m["year"], "site": s, "alts": [u for _, u in cand[:8]]}
        time.sleep(1)
    json.dump(pages, open(f"{out}/pages.json", "w"), ensure_ascii=False, indent=1)
    json.dump(log, open(f"{out}/pages_log.json", "w"), ensure_ascii=False, indent=1)
    print("pages:", len(pages), "missing:", len(log))

if __name__ == "__main__":
    main()
