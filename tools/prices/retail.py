"""Цены магазинов по странам (Playwright в GitHub Actions). Для каждой модели открываем поиск магазина и берём карточки,
в названии которых модель указана точно (не «Pro» вместо «Pro Max», не чехлы и не стёкла). Цена — как на карточке, «от» = минимум.
  python tools/prices/retail.py MODELS_JSON OUT_DIR [store ...]
MODELS_JSON: [{"id","brand","name","q"}]. Выход: OUT/retail.json {id: [offer]}, OUT/retail_log.json (что не получилось и почему)."""
import html, urllib.request, asyncio, datetime, json, os, re, sys, urllib.parse
from playwright.async_api import async_playwright
NOW = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
# магазин: (страна, валюта, шаблон поиска, состояние, город)
STORES = {
 "Technodom": ("KZ", "KZT", "https://www.technodom.kz/search?recommended_by=instant_search&r46_search_query={q}", "new", "Алматы"),
 "Sulpak": ("KZ", "KZT", "https://www.sulpak.kz/search?query={q}", "new", "Алматы"),
 "Kaspi.kz": ("KZ", "KZT", "https://kaspi.kz/shop/search/?text={q}", "new", "Алматы"),
 "Mechta.kz": ("KZ", "KZT", "https://www.mechta.kz/search/?q={q}", "new", "Алматы"),
 "Best Buy": ("US", "USD", "https://www.bestbuy.com/site/searchpage.jsp?st={q}", "new", None),
 "MediaMarkt": ("DE", "EUR", "https://www.mediamarkt.de/de/search.html?query={q}", "new", None),
 "Currys": ("GB", "GBP", "https://www.currys.co.uk/search?q={q}", "new", None),
 "Flipkart": ("IN", "INR", "https://www.flipkart.com/search?q={q}", "new", None),
 "M.Video": ("RU", "RUB", "https://www.mvideo.ru/product-list-page?q={q}", "new", "Москва"),
 "DNS": ("RU", "RUB", "https://www.dns-shop.ru/search/?q={q}", "new", "Москва"),
 "Ozon": ("RU", "RUB", "https://www.ozon.ru/search/?text={q}", "new", None),
 "Wildberries": ("RU", "RUB", "https://www.wildberries.ru/catalog/0/search.aspx?search={q}", "new", None),
 "eBay (б/у)": ("US", "USD", "https://www.ebay.com/sch/i.html?_nkw={q}&LH_ItemCondition=3000&LH_BIN=1", "used", None),
 "Back Market": ("US", "USD", "https://www.backmarket.com/en-us/search?q={q}", "refurb", None),
}
CUR_RX = r"(?:₸|тг|₽|руб|\$|US\$|€|£|₹|Rs\.?)"
JUNK = re.compile(r"Schutz|Displayschutz|Panzer|Hülle|Verizon|AT&T|T-Mobile|чехол|case|стекло|glass|плёнка|пленка|film|protector|кабель|cable|адаптер|adapter|charger|зарядн|strap|ремеш|"
                  r"holder|держател|skin|cover|накладк|mount|lens|линз|dummy|макет|for iphone|для iphone|compatible|совместим", re.I)

def nrm(s): return re.sub(r"\s+", " ", (s or "").replace("\xa0", " ")).strip().lower()

VARW = {"pro", "max", "plus", "mini", "e", "air", "ultra", "+", "duo", "fold"}
def exact(title, name):
    t, n = nrm(title), nrm(name)
    if JUNK.search(t): return False
    i = t.find(n)
    if i < 0: return False
    w = re.match(r"\s*([a-z+]+)", t[i + len(n):])
    return not (w and w.group(1) in VARW)

def exact_any(title, names): return any(exact(title, n) for n in names)

def money(s):
    s = s.replace("\xa0", " ").replace(" ", " ")
    s = re.sub(r"(?<=\d),(?=\d{2},\d{3}\b|\d{2},\d{2},\d{3}\b)", "", s)    # индийская запись 1,34,900 → 134,900
    m = re.search(r"(\d{1,3}(?:[ .,]\d{3})+|\d+)(?:[.,](\d{2}))?\s*" + CUR_RX, s) or re.search(CUR_RX + r"\s*(\d{1,3}(?:[ .,]\d{3})+|\d+)(?:[.,](\d{2}))?", s)
    if not m: return None
    whole = re.sub(r"[ .,]", "", m.group(1)); frac = m.group(2) or "0"
    try: return float(whole + "." + frac)
    except Exception: return None

JS = r"""(name)=>{const n=name.toLowerCase();const out=[];const seen=new Set();
 for(const a of document.querySelectorAll('a')){const t=(a.innerText||a.getAttribute('title')||a.getAttribute('aria-label')||'').replace(/\s+/g,' ').trim();
  if(t.length<6||t.length>220||!t.toLowerCase().includes(n))continue;let el=a,price=null;
  for(let k=0;k<7&&el;k++){el=el.parentElement;if(!el)break;const tx=(el.innerText||'').replace(/\s+/g,' ');
   if(/\d/.test(tx)&&/(₸|тг|₽|руб|\$|€|£|₹|Rs)/.test(tx)&&tx.length<900){price=tx;break}}
  const key=t+'|'+a.href;if(price&&!seen.has(key)){seen.add(key);out.push({t,href:a.href,price})}}
 return out.slice(0,60)}"""

HTTP_STORES = {"Flipkart"}   # отдают обычную HTML-страницу без браузера (браузер они блокируют)
def http_cards(url, names):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36",
                                               "Accept-Language": "en-IN,en;q=0.9"})
    h = urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "replace")
    out = []
    for nm in names:
        for mm in re.finditer(r">([^<>]{0,40}" + re.escape(nm) + r"[^<>]{0,120})<", h, re.I):
            rest = h[mm.end():mm.end() + 6000]
            pr = re.search(r">\s*(₹\s?[\d,]+)\s*<", rest)
            hr = re.findall(r'href="(/[^"]+/p/[^"]+)"', h[max(0, mm.start() - 3000):mm.start()])
            if not re.search(r"\d+\s*(GB|TB)", mm.group(1), re.I): continue      # название карточки, а не строка поиска
            if pr: out.append({"t": mm.group(1).strip(), "href": html.unescape(urllib.parse.urljoin(url, hr[-1])) if hr else url, "price": pr.group(1)})
    return out

async def one(ctx, store, cfg, m):
    cc, cur, tpl, cond, city = cfg
    url = tpl.format(q=urllib.parse.quote(m["q"]))
    if store in HTTP_STORES:
        try: cards = await asyncio.to_thread(http_cards, url, m.get("names", [m["name"]]))
        except Exception as e: return None, f"{store} {m['name']}: {type(e).__name__}"
        title = ""
        return pick(store, cfg, m, url, cards, title)
    pg = await ctx.new_page()
    try:
        await pg.goto(url, wait_until="domcontentloaded", timeout=45000)
        await pg.wait_for_timeout(4500)
        for _ in range(3):
            await pg.mouse.wheel(0, 1600); await pg.wait_for_timeout(700)
        cards = []
        for nm in m.get("names", [m["name"]]):
            cards += await pg.evaluate(JS, nm)
        title = await pg.title()
    except Exception as e:
        await pg.close(); return None, f"{store} {m['name']}: {type(e).__name__}"
    await pg.close()
    return pick(store, cfg, m, url, cards, title)

def pick(store, cfg, m, url, cards, title):
    cc, cur, tpl, cond, city = cfg
    got = []
    for c in cards:
        if not exact_any(c["t"], m.get("names", [m["name"]])): continue
        p = money(c["price"])
        if p and p > 10: got.append((p, c))
    if not got:
        return None, f"{store} {m['name']}: нет карточек ({len(cards)} ссылок, заголовок «{title[:60]}»)"
    got.sort(key=lambda x: x[0])
    lo = got[0][0]; hi = got[-1][0]
    if hi > lo * 4: got = [g for g in got if g[0] <= lo * 4]; hi = got[-1][0]
    return {"s": store, "cc": cc, "cur": cur, "p": lo, "hi": hi, "cond": cond, "city": city, "n": got[0][1]["t"][:160],
            "u": got[0][1]["href"], "search": url, "k": len(got), "t": NOW}, None

async def main():
    models = json.load(open(sys.argv[1])); out_dir = sys.argv[2]; only = set(sys.argv[3:])
    os.makedirs(out_dir, exist_ok=True); res, log = {}, []
    async with async_playwright() as p:
        br = await p.chromium.launch(args=["--disable-blink-features=AutomationControlled"])
        async def run_store(store, cfg):
            ctx = await br.new_context(locale="ru-RU" if cfg[0] in ("KZ", "RU") else "en-US", viewport={"width": 1366, "height": 900},
                                       user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")
            fails = 0
            for m in models:
                o, err = await one(ctx, store, cfg, m)
                if o: res.setdefault(str(m["id"]), []).append(o); fails = 0
                else:
                    log.append(err); fails += 1
                    if fails >= 8 and not any(x["s"] == store for v in res.values() for x in v):
                        log.append(f"{store}: 8 неудач подряд, магазин пропущен (вероятно, защита от роботов)"); break
            await ctx.close(); print(store, "done", flush=True)
        stores = [(s, c) for s, c in STORES.items() if not only or s in only]
        for i in range(0, len(stores), 4):
            await asyncio.gather(*(run_store(s, c) for s, c in stores[i:i + 4]))
        await br.close()
    json.dump(res, open(f"{out_dir}/retail.json", "w"), ensure_ascii=False, indent=0)
    json.dump(log, open(f"{out_dir}/retail_log.json", "w"), ensure_ascii=False, indent=0)
    print("models with prices:", len(res), "offers:", sum(len(v) for v in res.values()))

asyncio.run(main())
