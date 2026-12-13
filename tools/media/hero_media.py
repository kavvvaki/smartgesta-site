"""Витрина: снимки флагманов в высоком разрешении (Wikimedia Commons, свободные лицензии) + точная вырезка BiRefNet
с автоматической отбраковкой (объект обрезан краем кадра, «съеденные» части, несколько объектов, мусор).
Запуск: python hero_media.py <shard> <nshards> out  → out/<key>/<n>.png (RGBA) + out/<key>/meta.json + out/sheet_<shard>.jpg"""
import io, json, os, sys, time, requests, numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
UA = {"User-Agent": "SmartgestaBot/0.1 (https://github.com/soavtorapp-art/smartgesta) requests"}
API = "https://commons.wikimedia.org/w/api.php"
S = requests.Session(); S.headers.update(UA)
FREE = ("cc-by", "cc by", "cc0", "public domain", "pd", "cc-by-sa", "cc by-sa")
HERO = {  # ключ: (категория, [запросы])
 "iphone17promax": ("phones", ["iPhone 17 Pro Max", "iPhone 17 Pro"]),
 "iphone18pro": ("phones", ["iPhone 18 Pro Max", "iPhone 18 Pro", "iPhone Air"]),
 "s26ultra": ("phones", ["Galaxy S26 Ultra", "Galaxy S25 Ultra"]),
 "pixel10pro": ("phones", ["Pixel 10 Pro", "Pixel 9 Pro"]),
 "watchultra": ("smartwatches", ["Apple Watch Ultra 3", "Apple Watch Ultra 2", "Apple Watch Ultra"]),
 "rtx5090": ("gpus", ["GeForce RTX 5090", "RTX 5090", "RTX 4090"]),
 "macbookpro": ("laptops", ["MacBook Pro M4", "MacBook Pro 2024", "MacBook Pro 16"]),
 "porsche911": ("cars", ["Porsche 911 992 GT3", "Porsche 911 992"]),
 "ferrari": ("cars", ["Ferrari F80", "Ferrari 12Cilindri", "Ferrari SF90", "Ferrari 296 GTB"]),
 "mclaren": ("cars", ["McLaren W1", "McLaren 750S", "McLaren Artura"]),
 "bugatti": ("cars", ["Bugatti Tourbillon", "Bugatti Chiron Super Sport"]),
 "lamborghini": ("cars", ["Lamborghini Revuelto", "Lamborghini Huracan Sterrato"]),
 "gclass": ("cars", ["Mercedes-AMG G 63 2024", "Mercedes-Benz G-Class W465"]),
 "landcruiser": ("cars", ["Toyota Land Cruiser 300", "Land Cruiser 250"]),
 "panigale": ("motorcycles", ["Ducati Panigale V4", "Ducati Panigale V4 S"]),
 "a350": ("aircraft", ["Airbus A350-1000", "Airbus A350-900"]),
 "b787": ("aircraft", ["Boeing 787-10", "Boeing 787-9"]),
 "helicopter": ("helicopters", ["Airbus H160", "Bell 525 Relentless", "AgustaWestland AW139"]),
 "cruise": ("ships", ["Icon of the Seas", "Wonder of the Seas", "MSC World Europa"]),
 "yacht": ("boats-yachts", ["superyacht", "motor yacht"]),
 "drone": ("drones", ["DJI Mavic 3", "DJI Mini 4 Pro", "DJI Air 3"]),
 "excavator": ("excavators", ["Caterpillar 320 excavator", "Komatsu PC210"]),
 "tractor": ("tractors", ["John Deere 8R", "Fendt 1050 Vario"]),
}
def api(**p):
    for i in range(5):
        try:
            r = S.get(API, params={**p, "format": "json"}, timeout=40)
            if r.status_code == 200: return r.json()
        except Exception: pass
        time.sleep(2 + 3 * i)
    return {}
def candidates(q, lim=40):
    d = api(action="query", generator="search", gsrnamespace=6, gsrsearch=f'{q} filetype:bitmap', gsrlimit=lim,
            prop="imageinfo", iiprop="url|size|mime|extmetadata", iiurlwidth=2000)
    out = []
    for p in (d.get("query", {}).get("pages", {}) or {}).values():
        ii = (p.get("imageinfo") or [{}])[0]; m = ii.get("extmetadata", {})
        lic = (m.get("LicenseShortName", {}).get("value") or "").lower()
        if not any(f in lic for f in FREE) or "nc" in lic.split("-"): continue
        if ii.get("mime") not in ("image/jpeg", "image/png", "image/webp"): continue
        w, h = ii.get("width", 0), ii.get("height", 0)
        if min(w, h) < 1400: continue
        t = p["title"].lower()
        if any(x in t for x in ("screenshot", "logo", "box", "packag", "interior", "cockpit", "dashboard", "keynote", "event", "store")): continue
        art = (m.get("Artist", {}).get("value") or "")
        import re; art = re.sub("<[^>]+>", "", art).strip()[:80]
        out.append(dict(title=p["title"], url=ii.get("thumburl") or ii["url"], w=w, h=h, lic=m.get("LicenseShortName", {}).get("value"),
                        author=art, page=ii.get("descriptionurl")))
    return out
def score(rgba):
    a = np.asarray(rgba)[:, :, 3].astype(np.float32) / 255; H, W = a.shape
    m = a > .5; fill = m.mean()
    if fill < .06 or fill > .8: return -1, "fill %.2f" % fill
    edge = np.concatenate([m[0], m[-1], m[:, 0], m[:, -1]]).mean()
    if edge > .015: return -1, "touches edge %.3f" % edge
    lab, n = ndimage.label(m); sizes = ndimage.sum(m, lab, range(1, n + 1)) if n else [0]
    big = sorted(sizes, reverse=True); main = big[0] / m.sum()
    if main < .93: return -1, "fragments %.2f" % main
    holes = ndimage.binary_fill_holes(m).sum() / max(m.sum(), 1) - 1
    soft = ((a > .1) & (a < .9)).mean() / max(fill, 1e-6)
    gray = np.asarray(rgba.convert("L"), dtype=np.float32)
    lap = ndimage.laplace(gray)[m].var() if m.any() else 0
    s = min(lap, 600) / 600 * 40 + (1 - min(soft * 8, 1)) * 30 + (1 - min(holes * 4, 1)) * 15 + min(fill * 2.5, 1) * 15
    return s, "ok"
def main():
    sh, ns, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    from rembg import new_session, remove
    try: sess = new_session("birefnet-general")
    except Exception as e: print("fallback lite", e); sess = new_session("birefnet-general-lite")
    keys = [k for i, k in enumerate(HERO) if i % ns == sh]
    sheet = []
    for k in keys:
        cat, qs = HERO[k]; seen, cands = set(), []
        for q in qs:
            for c in candidates(q):
                if c["title"] not in seen: seen.add(c["title"]); cands.append(c)
        cands = cands[:18]; res = []
        os.makedirs(f"{out}/{k}", exist_ok=True)
        for c in cands:
            try:
                im = Image.open(io.BytesIO(S.get(c["url"], timeout=60).content)).convert("RGB")
                im.thumbnail((1800, 1800))
                cut = remove(im, session=sess, post_process_mask=True)
                s, why = score(cut)
                print(k, c["title"][:60], round(s, 1), why, flush=True)
                if s < 0: continue
                bb = cut.getbbox(); cut = cut.crop(bb)
                res.append((s, c, cut))
            except Exception as e: print("err", k, e, flush=True)
        res.sort(key=lambda x: -x[0]); meta = []
        for n, (s, c, cut) in enumerate(res[:5]):
            cut.thumbnail((1600, 1600)); cut.save(f"{out}/{k}/{n}.png", optimize=False)
            meta.append(dict(n=n, score=round(s, 1), cat=cat, **c))
            t = cut.copy(); t.thumbnail((260, 260)); sheet.append((k, n, t))
        json.dump(meta, open(f"{out}/{k}/meta.json", "w"), ensure_ascii=False, indent=1)
    if sheet:
        cols = 6; rows = (len(sheet) + cols - 1) // cols; S2 = Image.new("RGB", (cols * 270, rows * 290), (40, 44, 60)); d = ImageDraw.Draw(S2)
        for i, (k, n, t) in enumerate(sheet):
            x, y = (i % cols) * 270, (i // cols) * 290
            bg = Image.new("RGBA", t.size, (40, 44, 60, 255)); bg.alpha_composite(t); S2.paste(bg.convert("RGB"), (x + 5, y + 5)); d.text((x + 6, y + 270), f"{k} {n}", fill="white")
        S2.save(f"{out}/sheet_{sh}.jpg", quality=80)
if __name__ == "__main__": main()
