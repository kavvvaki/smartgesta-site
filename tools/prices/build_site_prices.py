"""Собирает цены для сайта: OUT_DIR/apple.json + retail.json → data/prices.txt, курсы → data/rates.txt.
Проверка здравого смысла: цена магазина за новый аппарат должна быть в пределах 0.55–1.8 от официальной цены Apple в той же стране
(или от средней официальной в USD, если в стране Apple Store нет). Иначе это рассрочка, чехол или ошибка разбора — не показываем.
  python tools/prices/build_site_prices.py PRICES_DIR SITE_DATA_DIR"""
import base64, gzip, json, re, sys, urllib.request, statistics
src, dst = sys.argv[1], sys.argv[2]
R = json.load(urllib.request.urlopen("https://open.er-api.com/v6/latest/USD", timeout=30))
rates = {"r": R["rates"], "d": R["time_last_update_utc"][5:16], "src": "open.er-api.com"}
usd = lambda p, cur: p / R["rates"][cur] if cur in R["rates"] else None
A = json.load(open(f"{src}/apple.json")); T = json.load(open(f"{src}/retail.json"))
out, drop = {}, []
for mid in set(A) | set(T):
    a = A.get(mid, []); off = list(a)
    base_cc = {}
    for o in a:
        if o["cond"] == "new": base_cc.setdefault(o["cc"], []).append(o["p"])
    base_usd = [usd(min(v), next(x["cur"] for x in a if x["cc"] == c)) for c, v in base_cc.items()]
    base_usd = statistics.median([b for b in base_usd if b]) if base_usd else None
    for o in T.get(mid, []):
        n = o.get("n") or ""
        if re.search(r"Remove filter|Refined by|чехол|case\b|плёнк|стекло|Schutz|Displayschutz|Panzer|H[uü]lle|glass|protector", n, re.I): drop.append(("мусор", o["s"], n[:50])); continue
        if re.search(r"\((Verizon|AT&T|T-Mobile|Sprint|Boost|Visible|Cricket)\)", n): drop.append(("цена с контрактом оператора", o["s"], n[:50])); continue
        if re.search(r"refurbish|восстановлен|generalüberholt|reconditionn", n, re.I): o["cond"] = "refurb"
        n = re.sub(r"^[\d\s%\-–]+(?=\S)", "", n)
        n = re.split(r"\s\d+\s\(\d+\)|\sВ корзину|\s\d[\d\s]*₸|\sСамовывоз|\sДоставка", n)[0]
        o["n"] = n.strip()[:90]
        ref = min(base_cc[o["cc"]]) if o["cc"] in base_cc else (base_usd * R["rates"].get(o["cur"], 0) if base_usd else None)
        if o["cond"] == "new" and ref and not (0.55 * ref <= o["p"] <= 1.8 * ref):
            drop.append(("цена вне 0.55–1.8 от Apple", o["s"], o["p"], round(ref))); continue
        if o["cond"] != "new" and ref and not (0.15 * ref <= o["p"] <= 1.3 * ref):
            drop.append(("цена б/у вне диапазона", o["s"], o["p"], round(ref))); continue
        off.append(o)
    # у снятых с продажи моделей официальной цены нет: сверяем с медианой остальных предложений (в USD)
    if not base_cc:
        u = [usd(o["p"], o["cur"]) for o in off if o["cond"] == "new" and usd(o["p"], o["cur"])]
        if len(u) >= 2:
            med = statistics.median(u); keep = []
            for o in off:
                x = usd(o["p"], o["cur"])
                if o["cond"] == "new" and x and not (0.3 * med <= x <= 2.2 * med): drop.append(("далеко от медианы", o["s"], o["p"], round(med))); continue
                keep.append(o)
            off = keep
    if off: out[mid] = off
enc = lambda d: base64.b64encode(gzip.compress(json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode())).decode()
open(f"{dst}/prices.txt", "w").write(enc(out)); open(f"{dst}/rates.txt", "w").write(enc(rates))
print("моделей", len(out), "предложений", sum(map(len, out.values())), "отброшено", len(drop))
for d in drop: print(" ", d)
