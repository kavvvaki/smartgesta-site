"""Цены Apple по странам (GitHub Actions, раз в день): новые — apple.com/<cc>/shop/buy-iphone/<модель>,
восстановленные Apple (Certified Refurbished) — apple.com/<cc>/shop/refurbished/iphone. Берём только то, что сам магазин
публикует в разметке schema.org (Product/Offer). Ничего не досчитываем и не выдумываем.
  python tools/prices/apple_prices.py OUT_DIR → OUT/apple.json  {model_id: [offer, ...]}
offer = {"s": магазин, "cc": страна ISO, "cur": валюта, "p": цена от, "hi": цена до, "cond": new|refurb, "n": название в магазине,
         "u": ссылка, "t": время проверки UTC}"""
import datetime, json, os, re, sys, time, urllib.request
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"
CC = {"US": "", "CA": "/ca", "GB": "/uk", "DE": "/de", "FR": "/fr", "IT": "/it", "ES": "/es", "NL": "/nl", "BE": "/be-fr", "AT": "/at",
      "CH": "/chde", "SE": "/se", "PL": "/pl", "IE": "/ie", "PT": "/pt", "DK": "/dk", "NO": "/no", "FI": "/fi", "CZ": "/cz", "TR": "/tr",
      "AE": "/ae", "SA": "/sa-ar", "IN": "/in", "JP": "/jp", "KR": "/kr", "SG": "/sg", "AU": "/au", "NZ": "/nz", "HK": "/hk/en",
      "TW": "/tw", "MY": "/my", "TH": "/th-en", "MX": "/mx", "BR": "/br", "CL": "/cl", "CN": "CN"}
MODELS = {  # id: (название для сопоставления, слаг страницы покупки)
 18235: ("iPhone Duo", "iphone-duo"), 18233: ("iPhone 18 Pro Max", None), 18234: ("iPhone 18 Pro", "iphone-18-pro"), 18232: ("iPhone 17e", "iphone-17e"),
 18231: ("iPhone Air", "iphone-air"), 18230: ("iPhone 17", "iphone-17"), 18229: ("iPhone 17 Pro Max", None), 18228: ("iPhone 17 Pro", "iphone-17-pro"),
 18227: ("iPhone 16e", "iphone-16e"), 18206: ("iPhone 16", "iphone-16"), 18197: ("iPhone 16 Plus", None), 18205: ("iPhone 16 Pro", "iphone-16-pro"),
 18204: ("iPhone 16 Pro Max", None), 18190: ("iPhone 15", "iphone-15"), 18189: ("iPhone 15 Plus", None), 18188: ("iPhone 15 Pro", None),
 18187: ("iPhone 15 Pro Max", None), 18170: ("iPhone SE (3rd generation)", "iphone-se"), 18167: ("iPhone 14", "iphone-14"), 18156: ("iPhone 14 Plus", None),
 18166: ("iPhone 14 Pro", None), 18165: ("iPhone 14 Pro Max", None), 18147: ("iPhone 13", "iphone-13"), 18136: ("iPhone 13 mini", None),
 18146: ("iPhone 13 Pro", None), 18145: ("iPhone 13 Pro Max", None), 18121: ("iPhone 12", None), 18112: ("iPhone 12 mini", None),
 18120: ("iPhone 12 Pro", None), 18119: ("iPhone 12 Pro Max", None), 18127: ("iPhone SE (2nd generation)", None)}
NOW = datetime.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"

def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.geturl(), r.read().decode("utf-8", "replace")

def products(h):
    out = []
    for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>', h, re.S):
        try: d = json.loads(x)
        except Exception: continue
        for p in (d if isinstance(d, list) else [d]):
            if isinstance(p, dict) and p.get("@type") == "Product": out.append(p)
    return out

def norm(s):
    s = s.replace("\xa0", " ").replace("（", "(").replace("）", ")")
    return re.sub(r"\s+", " ", s).strip().lower()

def match(name):
    """Название из магазина → id модели (самое длинное совпадение, чтобы «16 Pro Max» не стал «16 Pro»)."""
    n = norm(name)
    n = re.sub(r"\(3rd generation\)|third generation|\(2022\)", "(3rd generation)", n)
    n = re.sub(r"\(2nd generation\)|second generation|\(2020\)", "(2nd generation)", n)
    best = None
    for mid, (nm, _) in MODELS.items():
        k = norm(nm)
        k2 = k.replace(" (3rd generation)", "").replace(" (2nd generation)", "")
        for kk in {k, k2}:
            i = n.find(kk)
            if i < 0: continue
            nxt = n[i + len(kk): i + len(kk) + 1]
            if nxt and (nxt.isalnum()): continue
            if kk == k2 and k2 != k and k not in n:
                continue      # «iPhone SE» без поколения — не угадываем
            if best is None or len(kk) > len(best[1]): best = (mid, kk)
    return best[0] if best else None

def offers_of(p, cc, store, cond, url):
    o = p.get("offers") or []
    o = o if isinstance(o, list) else [o]
    res = []
    for x in o:
        cur = x.get("priceCurrency") or (x.get("priceSpecification") or {}).get("priceCurrency")
        lo = x.get("lowPrice", x.get("price")); hi = x.get("highPrice", lo)
        if lo in (None, "") or not cur: continue
        res.append({"s": store, "cc": cc, "cur": cur, "p": float(lo), "hi": float(hi), "cond": cond, "n": p.get("name", ""),
                    "u": p.get("url") or url, "t": NOW})
    return res

def base(cc):
    return "https://www.apple.com.cn" if CC[cc] == "CN" else "https://www.apple.com" + CC[cc]

def main():
    out_dir = sys.argv[1]; os.makedirs(out_dir, exist_ok=True); res = {}; log = []
    for cc in CC:
        # новые
        for mid, (nm, slug) in MODELS.items():
            if not slug: continue
            u = f"{base(cc)}/shop/buy-iphone/{slug}"
            try: fu, h = get(u)
            except Exception as e: log.append(f"{cc} {slug}: {e}"); continue
            if "/buy-iphone/" + slug not in fu: continue          # модель не продаётся в этой стране — магазин перенаправил
            for p in products(h):
                m = match(p.get("name", ""))
                if m != mid: continue
                res.setdefault(str(mid), []).extend(offers_of(p, cc, "Apple Store", "new", fu))
            time.sleep(.4)
        # восстановленные
        u = f"{base(cc)}/shop/refurbished/iphone"
        try:
            fu, h = get(u)
            best = {}
            for p in products(h):
                m = match(p.get("name", ""))
                if not m: continue
                for o in offers_of(p, cc, "Apple Certified Refurbished", "refurb", fu):
                    if str(m) not in best or o["p"] < best[str(m)]["p"]: best[str(m)] = o
            for m, o in best.items(): res.setdefault(m, []).append(o)
        except Exception as e:
            log.append(f"{cc} refurb: {e}")
        print(cc, sum(len(v) for v in res.values()), flush=True)
    json.dump(res, open(f"{out_dir}/apple.json", "w"), ensure_ascii=False, indent=0)
    json.dump(log, open(f"{out_dir}/apple_log.json", "w"), ensure_ascii=False, indent=0)
    print("models with prices:", len(res))

if __name__ == "__main__":
    main()
