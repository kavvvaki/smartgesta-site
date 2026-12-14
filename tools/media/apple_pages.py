"""Официальные изображения Apple для модели: страница продукта (текущая или архив web.archive.org, id_ = оригинал Apple),
статьи Apple Newsroom (оригиналы снимков), страница сравнения (по цветам). Оставляем ТОЛЬКО кадры, где устройство целиком
на ровном фоне (автоматически: press_pack2.cut + pieces), остальное (сцены, руки, скриншоты, крупные планы) отбрасывается.
  python tools/media/apple_pages.py OUT_DIR MODEL_ID "url1 url2 ..."   (url: страница продукта/архив или статья newsroom)
Выход: OUT_DIR/<id>/p-<n>.webp + OUT_DIR/<id>/src.json [{f, src, pieces}]"""
import hashlib, io, json, os, re, sys, time, urllib.request
import numpy as np
from PIL import Image
sys.argv_save = sys.argv[:]; sys.argv = [sys.argv[0], "/tmp/_pp"]
os.makedirs("/tmp/_pp/data/press", exist_ok=True)
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "press_pack2.py")).read().split("MERGED =")[0]
exec(_src)
sys.argv = sys.argv_save
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"
SKIP = re.compile(r"icon|logo|qr_code|chip|a\d\dpro|battery|environment|incentive|trade_in|apple_store_app|carrier|specialist|deliver|setup|"
                  r"move_to_ios|creditcard|person|android|accessor|case|folio|strap|magsafe_charger|airpods|watch|mac|ipad|vision|"
                  r"photograph|SOiP|shot-on|sample|screen|app-|-app|ios|siri|intelligence|genmoji|messages|maps|wallet|game|"
                  r"camera_control_ui|low_light|low-light|photonic|cinematic|time_?lapse|zoom|smart_focus|photo_editing|styles", re.I)

def get(u, t=120):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=t) as r: return r.read()
        except Exception as e:
            if i == 3: raise
            time.sleep(15 * (i + 1))

def cands(page):
    """Ссылки на изображения из HTML и CSS страницы."""
    wb = re.match(r"(https://web\.archive\.org/web/\d+)id_/(https?://[^/]+)", page)
    host = wb.group(2) if wb else re.match(r"https?://[^/]+", page).group(0)
    pre = (wb.group(1) + "im_/") if wb else ""
    h = get(page).decode("utf-8", "replace")
    out = []
    if "/newsroom/20" in page:
        for u in re.findall(r"(/newsroom/images/[^\"'\s)]+?_(?:big|inline|full)\.(?:jpg|png))", h):
            out.append(pre + host + u)
        return list(dict.fromkeys(out))
    texts = [h]
    for c in sorted(set(re.findall(r"(/v/[^\"']+?\.css)", h)))[:6]:
        try: texts.append(get(pre + host + c).decode("utf-8", "replace"))
        except Exception: pass
    for t in texts:
        for u in re.findall(r"(/v/[^\"')\s]+?_large_2x\.(?:jpg|png))", t):
            out.append(pre + host + u)
    return list(dict.fromkeys(out))

def main():
    out_dir, mid, urls = sys.argv[1], sys.argv[2], sys.argv[3].split()
    d = f"{out_dir}/{mid}"; os.makedirs(d, exist_ok=True)
    meta = json.load(open(f"{d}/src.json")) if os.path.exists(f"{d}/src.json") else []
    seen = {m["src"] for m in meta}
    for page in urls:
        try: L = cands(page)
        except Exception as e: print("page fail", page, e); continue
        print(page, len(L), "images", flush=True)
        for u in L:
            fn = u.rsplit("/", 1)[1]
            if u in seen or SKIP.search(fn): continue
            seen.add(u)
            try: b = get(u)
            except Exception: continue
            try:
                im = Image.open(io.BytesIO(b)).convert("RGBA")
            except Exception: continue
            if min(im.size) < 500: continue
            if os.environ.get("RAW"):        # в Actions только скачиваем кадры с ровной рамкой; вырезание — потом, локально (ISNet + CLIP)
                ar = np.array(im.convert("RGB").resize((200, int(200 * im.size[1] / im.size[0]))) ).astype(int)
                bd = np.concatenate([ar[0], ar[-1], ar[:, 0], ar[:, -1]])
                if (np.abs(bd - np.median(bd, axis=0)).max(axis=1) < 14).mean() < 0.85 and im.getchannel("A").getextrema()[0] > 0: continue
                ps = [1]
            else:
                a = cut(np.array(im))
                if a is None: continue
                ps = pieces(a)
                ps = [p for p in ps if p.shape[0] * p.shape[1] > a.shape[0] * a.shape[1] * 0.04]
                if not ps: continue
            n = len(meta); f = f"p-{n}.webp"; im.convert("RGB").save(f"{d}/{f}", "WEBP", quality=90)
            meta.append({"f": f, "src": u, "pieces": len(ps)}); print("  +", fn, len(ps), flush=True)
            json.dump(meta, open(f"{d}/src.json", "w"), indent=0)
    print(mid, "kept", len(meta))

if __name__ == "__main__":
    main()
