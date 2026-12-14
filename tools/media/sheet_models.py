"""Контактный лист на каждую модель: python tools/media/sheet_models.py OUT → OUT/sheets/<id>.jpg (все кадры, подпись цвета)."""
import json, os, sys
from PIL import Image, ImageDraw
OUT = sys.argv[1]; man = json.load(open(f"{OUT}/manifest.json")); os.makedirs(f"{OUT}/sheets", exist_ok=True)
T = 200
for k, v in man.items():
    ims = [(c, i) for c, col in v.get("colors", {}).items() for i in col["imgs"]]
    if not ims: continue
    cols = 8; rows = (len(ims) + cols - 1) // cols; sh = Image.new("RGB", (cols * T, rows * (T + 14)), (60, 60, 60)); d = ImageDraw.Draw(sh)
    for n, (c, i) in enumerate(ims):
        try:
            t = Image.open(f"{OUT}/{i['f']}").convert("RGB"); t.thumbnail((T - 4, T - 4))
            x, y = (n % cols) * T, (n // cols) * (T + 14); sh.paste(t, (x + 2, y + 2)); d.text((x + 3, y + T), f"{c} {i.get('angle','')}"[:30], fill="white")
        except Exception: pass
    sh.save(f"{OUT}/sheets/{k}.jpg", quality=72)
