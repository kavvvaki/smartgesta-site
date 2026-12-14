"""Универсальный сборщик официальных фото с JS-страниц брендов (Playwright в GitHub Actions).
Открывает страницу товара, находит переключатели цвета (по названию/aria-label), кликает каждый и сохраняет
крупные картинки товара, загруженные с домена бренда. Вход: JSON [{id,name,brand,url}] → out/<brand>/<id>/<цвет>-<n>.webp + manifest.json"""
import json, os, re, sys, io, asyncio, hashlib
from PIL import Image
from playwright.async_api import async_playwright
COLORS = r"black|white|silver|gray|grey|gold|blue|green|red|pink|purple|violet|lavender|mint|cream|beige|titanium|graphite|navy|obsidian|porcelain|jade|sage|coral|yellow|orange|bronze|brown|teal|cyan|lilac|ivory|midnight|starlight|phantom|ocean|aqua|lemongrass|hazel|rose|peach|frost|sky|moon|sand|desert|stone|charcoal|onyx|pearl|emerald|olive|indigo|burgundy|lime|aurora|shadow|glacier|cloud|ice"
want, out = json.load(open(sys.argv[1])), sys.argv[2]; os.makedirs(out, exist_ok=True)
man = json.load(open(f"{out}/manifest.json")) if os.path.exists(f"{out}/manifest.json") else {}
def good(b):
    try:
        im = Image.open(io.BytesIO(b)); im.load()
        if min(im.size) < 500 or max(im.size) / min(im.size) > 2.2: return None
        return im
    except Exception: return None
async def one(br, w):
    pg = await br.new_page(viewport={"width": 1440, "height": 1000}, locale="en-US")
    host = re.sub(r"^www\.", "", re.match(r"https?://([^/]+)", w["url"]).group(1)).split(".")[-2]
    got = {}; cur = ["default"]
    async def on_resp(r):
        try:
            if r.request.resource_type != "image" or r.status != 200: return
            u = r.url
            if any(x in u.lower() for x in ("icon", "logo", "sprite", "banner", "badge", "flag", "avatar")): return
            b = await r.body()
            if len(b) < 30000: return
            im = good(b)
            if im is None: return
            h = hashlib.md5(b).hexdigest()
            got.setdefault(cur[0], {})[h] = (u, im)
        except Exception: pass
    pg.on("response", lambda r: asyncio.ensure_future(on_resp(r)))
    try:
        await pg.goto(w["url"], wait_until="networkidle", timeout=60000)
    except Exception as e:
        print("load fail", w["name"], e); await pg.close(); return None
    for sel in ["button:has-text('Accept')", "button:has-text('Agree')", "#onetrust-accept-btn-handler"]:
        try: await pg.click(sel, timeout=1500)
        except Exception: pass
    await pg.mouse.wheel(0, 1500); await pg.wait_for_timeout(2500)
    cands = await pg.evaluate(f"""() => {{
      const re=new RegExp('\\\\b({COLORS})\\\\b','i'); const out=[]; const seen=new Set();
      for (const el of document.querySelectorAll('button,[role=radio],[role=option],label,li,a,input')) {{
        let t=(el.getAttribute('aria-label')||el.getAttribute('title')||el.getAttribute('data-color')||el.innerText||'').trim();
        if(!t||t.length>40) continue; const m=t.match(/^(?:view\\s+)?colou?r\\s*[:\\-]?\\s*(.+)$/i); const name=(m?m[1]:t).trim();
        if(!re.test(name)||name.split(/\\s+/).length>3) continue; const r=el.getBoundingClientRect(); if(r.width<8||r.width>220||r.height>120) continue;
        const k=name.toLowerCase(); if(seen.has(k)) continue; seen.add(k); el.setAttribute('data-sgc',out.length); out.push(name);
      }} return out.slice(0,12) }}""")
    DOMIMG = """() => [...document.querySelectorAll('img')].filter(i=>{const r=i.getBoundingClientRect();return i.naturalWidth>=500&&r.width>=160&&r.height>=160&&r.bottom>0&&r.top<innerHeight*2.5&&getComputedStyle(i).visibility!=='hidden'&&getComputedStyle(i).opacity!=='0'}).map(i=>i.currentSrc||i.src)"""
    async def grab(cname):
        urls = list(dict.fromkeys(await pg.evaluate(DOMIMG)))[:12]
        for u in urls:
            if any(x in u.lower() for x in ("icon", "logo", "banner", "badge")): continue
            try:
                r = await pg.request.get(u, timeout=30000)
                b = await r.body(); im = good(b)
                if im is not None: got.setdefault(cname, {})[hashlib.md5(b).hexdigest()] = (u, im)
            except Exception: pass
    got.clear()
    for i, name in enumerate(cands):
        cname = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:24]
        try:
            await pg.evaluate("window.scrollTo(0,0)"); await pg.click(f"[data-sgc='{i}']", timeout=3000, force=True)
            await pg.wait_for_timeout(3500)
        except Exception: continue
        await grab(cname)
    if not cands: await grab("default")
    await pg.close()
    return cands, got
async def main():
    async with async_playwright() as p:
        br = await p.chromium.launch()
        for w in want:
            if man.get(str(w["id"]), {}).get("found"): continue
            r = await one(br, w)
            if not r: continue
            cands, got = r; cols = {}; seenh = set()
            for c, imgs in got.items():
                lst = [(h, u, im) for h, (u, im) in imgs.items() if h not in seenh]
                if c == "default" and len(got) > 1: continue
                d = f"{out}/{w['brand'].lower()}/{w['id']}"; os.makedirs(d, exist_ok=True); saved = []
                for n, (h, u, im) in enumerate(lst[:10]):
                    seenh.add(h); im = im.convert("RGBA"); im.thumbnail((1400, 1400)); f = f"{w['brand'].lower()}/{w['id']}/{c}-{n}.webp"
                    im.save(f"{out}/{f}", "WEBP", quality=88); saved.append({"f": f, "src": u, "w": im.size[0], "h": im.size[1]})
                if saved: cols[c] = {"name": c, "imgs": saved}
            man[str(w["id"])] = {"name": w["name"], "brand": w["brand"], "found": bool(cols), "page": w["url"], "colors": cols, "swatches": cands,
                                 "rights": f"Official {w['brand']} product image", "review": "needs-review"}
            print("ok", w["name"], cands, {c: len(v["imgs"]) for c, v in cols.items()}, flush=True)
            json.dump(man, open(f"{out}/manifest.json", "w"), ensure_ascii=False, indent=1)
asyncio.run(main())
