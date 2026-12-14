"""Сбор достоверного списка телефонов Samsung с 2020 года (запуск в GitHub Actions, где открыт интернет).
Сохраняет сырые страницы в data/seed/samsung_list/ для разбора и сверки."""
import os, time, urllib.request, urllib.parse, json
OUT = "data/seed/samsung_list"; os.makedirs(OUT, exist_ok=True)
BOT = {"User-Agent": "SmartgestaBot/1.0 (https://github.com/kavvvaki/smartgesta-site; catalog of devices since 2020)"}
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
      "Accept-Language": "en-US,en;q=0.9"}
def get(u, fn, h=None):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=h or UA), timeout=60); b = r.read()
        open(os.path.join(OUT, fn), "wb").write(b); print("OK", len(b), u)
    except Exception as e: print("FAIL", u, e)
    time.sleep(3)
# Wikipedia (сырой текст)
for t in ["List_of_Samsung_Galaxy_smartphones", "Samsung_Galaxy_A_series", "Samsung_Galaxy_M_series", "Samsung_Galaxy_F_series",
          "Samsung_Galaxy_S_series", "Samsung_Galaxy_Z_series", "Samsung_Galaxy_XCover", "Samsung_Galaxy_Note_series", "Samsung_Galaxy_W_series", "Samsung_Galaxy_C_series"]:
    get(f"https://en.wikipedia.org/w/index.php?title={t}&action=raw", f"wiki_{t}.txt", BOT)
# Wikidata: смартфоны Samsung с датой выхода/анонса
q = """SELECT ?item ?itemLabel ?date ?prop WHERE { ?item wdt:P31/wdt:P279* wd:Q22645; wdt:P176 wd:Q20718.
 { ?item wdt:P577 ?date BIND("P577" AS ?prop) } UNION { ?item wdt:P571 ?date BIND("P571" AS ?prop) }
 FILTER(YEAR(?date) >= 2020) SERVICE wikibase:label { bd:serviceParam wikibase:language "en". } }"""
get("https://query.wikidata.org/sparql?format=json&query=" + urllib.parse.quote(q), "wikidata.json", {**BOT, "Accept": "application/sparql-results+json"})
# Samsung Mobile Press: карта сайта (официальные страницы моделей)
get("https://www.samsungmobilepress.com/sitemap.xml", "smp_sitemap.xml")
