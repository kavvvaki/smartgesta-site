"""Маленькие превью (первый кадр каждой модели) для карточек каталога и главной: data/th/<id % N>.txt = {id: dataURL webp}.
Карточки больше не грузят и не распаковывают огромные картинки-сетки (8000 px) — сайт не тормозит.
python tools/media/press_thumbs.py SITE [N=6] [PX=400]"""
import base64, gzip, io, json, os, sys
from PIL import Image
site = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 6; PX = int(sys.argv[3]) if len(sys.argv) > 3 else 400
P = json.loads(gzip.decompress(base64.b64decode(open(f"{site}/data/press.txt").read())))
out = [dict() for _ in range(N)]; Image.MAX_IMAGE_PIXELS = None
for mid, p in P.items():
    cs = list(p.get("c", {}).values()); first = (cs[0]["i"][0] if cs and cs[0].get("i") else (p.get("g") or [0])[0]) or 0
    per = p.get("per") or 99; k, j = first // per, first % per; F = p["f"]; gc = p.get("gc") or 10**9
    fn = f"{site}/data/press/{mid}-{k}.webp" if p.get("s") else f"{site}/data/press/{mid}.webp"
    if not os.path.exists(fn): continue
    im = Image.open(fn); x, y = (j % gc) * F, (j // gc) * F
    fr = im.crop((x, y, x + F, y + F)).convert("RGBA"); fr.thumbnail((PX, PX), Image.LANCZOS)
    b = io.BytesIO(); fr.save(b, "WEBP", quality=68, method=5)
    out[int(mid) % N][mid] = "data:image/webp;base64," + base64.b64encode(b.getvalue()).decode()
os.makedirs(f"{site}/data/th", exist_ok=True)
for i, d in enumerate(out):
    open(f"{site}/data/th/{i}.txt", "w").write(json.dumps(d, separators=(",", ":")))
print("превью", sum(len(d) for d in out), "по файлам KB", [os.path.getsize(f"{site}/data/th/{i}.txt") // 1024 for i in range(N)])
