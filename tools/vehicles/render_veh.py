"""Официальные фото автомобилей со страниц брендов (Playwright, GitHub Actions). Основа — tools/media/render_gallery.py (копия под транспорт).
  python tools/vehicles/render_veh.py PAGES_JSON OUT_DIR [limit]
PAGES_JSON — выход find_pages.py. Открывает страницу модели, листает её, нажимает переключатели цвета кузова и сохраняет крупные
широкие кадры машины. Выход: OUT/<brand>/<slug>/<цвет>-<n>.webp + OUT/manifest.json (формат presskit-*)."""
import asyncio, hashlib, io, json, os, re, sys
from PIL import Image
from playwright.async_api import async_playwright
COLORS = (r"black|white|silver|gr[ae]y|gold|blue|green|red|yellow|orange|bronze|brown|beige|pearl|metallic|graphite|titanium|"
          r"midnight|ocean|sky|sand|stone|charcoal|onyx|emerald|olive|crimson|ruby|magnetic|platinum|ice|glacier|snow|lunar|"
          r"cosmic|phantom|obsidian|jet|carbon|steel|shadow|copper|champagne|teal|aqua|cyan|lime|purple|violet|burgundy|matte|"
          r"белый|чёрный|черный|серый|серебрист|синий|голубой|красный|зелёный|зеленый|коричнев|оранжев|бежевый|жёлтый|желтый|золотист")
want = json.load(open(sys.argv[1])); OUT = sys.argv[2]; LIMIT = int(sys.argv[3]) if len(sys.argv) > 3 else 10**9
PER = int(os.environ.get("PER_COLOR", "4")); MAXC = int(os.environ.get("MAX_COLORS", "14"))
os.makedirs(OUT, exist_ok=True)
man = json.load(open(f"{OUT}/manifest.json")) if os.path.exists(f"{OUT}/manifest.json") else {}
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60] or "x"

def good(b):
    try:
        im = Image.open(io.BytesIO(b)); im.load()
        w, h = im.size
        if w < 900 or h < 300: return None
        if not (1.15 <= w / h <= 3.8): return None
        return im
    except Exception:
        return None

def dhash(im):
    g = im.convert("L").resize((9, 8)); p = list(g.getdata())
    return sum(1 << i for i in range(64) if p[(i // 8) * 9 + i % 8] > p[(i // 8) * 9 + i % 8 + 1])

async def one(br, key, w):
    ctx = await br.new_context(viewport={"width": 1600, "height": 1000}, locale="en-US",
                               user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36")
    pg = await ctx.new_page(); got = {}; cur = ["default"]
    async def on_resp(r):
        try:
            if r.request.resource_type != "image" or r.status != 200: return
            u = r.url.lower()
            if any(x in u for x in ("icon", "logo", "sprite", "badge", "flag", "avatar", "interior", "cockpit", "seat", "dashboard", "wheel-", "rim")): return
            b = await r.body()
            if len(b) < 40000: return
            im = good(b)
            if im is None: return
            got.setdefault(cur[0], {})[hashlib.md5(b).hexdigest()] = (r.url, im)
        except Exception:
            pass
    pg.on("response", lambda r: asyncio.ensure_future(on_resp(r)))
    try:
        await pg.goto(w["url"], wait_until="networkidle", timeout=70000)
    except Exception as e:
        print("load fail", key, e)
        try: await pg.goto(w["url"], wait_until="domcontentloaded", timeout=60000)
        except Exception: await ctx.close(); return None
    for sel in ["#onetrust-accept-btn-handler", "button:has-text('Accept All')", "button:has-text('Accept all')", "button:has-text('Accept')",
                "button:has-text('Agree')", "button:has-text('Принять')", "button:has-text('Согласен')"]:
        try: await pg.click(sel, timeout=1200); break
        except Exception: pass
    for _ in range(12):
        await pg.mouse.wheel(0, 900); await pg.wait_for_timeout(500)
    await pg.wait_for_timeout(1500)
    sw = await pg.query_selector_all("[aria-label],[title],[data-color],[data-colour]")
    names, clicked = [], 0
    for el in sw:
        if clicked >= MAXC: break
        try:
            lab = (await el.get_attribute("aria-label")) or (await el.get_attribute("title")) or (await el.get_attribute("data-color")) or (await el.get_attribute("data-colour")) or ""
            lab = lab.strip()
            if not lab or len(lab) > 48 or not re.search(COLORS, lab, re.I) or lab in names: continue
            if re.search(r"interior|upholster|trim|seat|leather|wheel|rim|caliper|салон", lab, re.I): continue
            if not await el.is_visible(): continue
            cur[0] = lab; names.append(lab)
            await el.scroll_into_view_if_needed(timeout=2000); await el.click(timeout=2500); await pg.wait_for_timeout(1800); clicked += 1
        except Exception:
            pass
    await ctx.close()
    colors, seen = {}, []
    for c, d in got.items():
        imgs = []
        for h, (u, im) in d.items():
            dh = dhash(im)
            if any(bin(dh ^ s).count("1") <= 4 for s in seen): continue
            seen.append(dh)
            n = len(imgs); code = slug(c)[:24]; rel = f"{slug(w['brand'])}/{slug(w['name'])}/{code}-{n}.webp"
            os.makedirs(os.path.dirname(f"{OUT}/{rel}"), exist_ok=True)
            if max(im.size) > 2000: im.thumbnail((2000, 2000))
            im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB").save(f"{OUT}/{rel}", "WEBP", quality=86)
            imgs.append({"f": rel, "src": u, "w": im.width, "h": im.height})
            if len(imgs) >= (PER if c != "default" else 10): break
        if imgs: colors[slug(c)[:24]] = {"name": c, "imgs": imgs}
    return {"name": w["name"], "brand": w["brand"], "year": w.get("year"), "found": bool(colors), "page": w["url"], "colors": colors,
            "rights": f"Official {w['brand']} image", "source_type": "manufacturer_site", "color_names": names}

async def main():
    todo = [(k, w) for k, w in want.items() if k not in man][:LIMIT]
    print(len(todo), "pages")
    async with async_playwright() as p:
        br = await p.chromium.launch(args=["--disable-blink-features=AutomationControlled"])
        for i, (k, w) in enumerate(todo):
            try:
                r = await asyncio.wait_for(one(br, k, w), timeout=240)
            except Exception as e:
                print("fail", k, e); r = None
            man[k] = r or {"name": w["name"], "brand": w["brand"], "found": False, "page": w["url"]}
            print(i + 1, k, "colors:", len((r or {}).get("colors", {})), flush=True)
            if i % 10 == 9: json.dump(man, open(f"{OUT}/manifest.json", "w"), ensure_ascii=False, indent=1)
        await br.close()
    json.dump(man, open(f"{OUT}/manifest.json", "w"), ensure_ascii=False, indent=1)

asyncio.run(main())
