"""Удаление фона нейросетью BiRefNet (MIT) через rembg. Запускается в GitHub Actions (нужно ~10 ГБ памяти).
python tools/media/bg_birefnet.py IN_DIR OUT_DIR [--shard i/n] [--model birefnet-general]
Пишет PNG с прозрачным фоном той же структуры папок. Исходные снимки не меняются."""
import os, sys, time
from PIL import Image
from rembg import remove, new_session
a = sys.argv; src, dst = a[1], a[2]
shard = a[a.index("--shard") + 1] if "--shard" in a else "0/1"
model = a[a.index("--model") + 1] if "--model" in a else "birefnet-general"
si, sn = map(int, shard.split("/"))
files = sorted(os.path.join(dp, f) for dp, _, fs in os.walk(src) for f in fs if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp")))
files = files[si::sn]
ses = new_session(model)
for n, f in enumerate(files):
    out = os.path.join(dst, os.path.relpath(f, src)); out = os.path.splitext(out)[0] + ".png"
    if os.path.exists(out): continue
    os.makedirs(os.path.dirname(out), exist_ok=True)
    t = time.time()
    im = Image.open(f).convert("RGB")
    if max(im.size) > 2400: im.thumbnail((2400, 2400), Image.LANCZOS)
    remove(im, session=ses).save(out, optimize=False)
    print(f"{n + 1}/{len(files)}", f, round(time.time() - t, 1), "s", flush=True)
