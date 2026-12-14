"""Контактные листы для ручной проверки фото: python tools/vehicles/contact_sheet.py OUT_DIR [per_sheet]
Пишет OUT/sheets/sheet-NN.jpg: строка = модель (подпись), до 6 кадров."""
import json, os, sys
from PIL import Image, ImageDraw
OUT = sys.argv[1]; PER = int(sys.argv[2]) if len(sys.argv) > 2 else 25
man = json.load(open(f"{OUT}/manifest.json"))
rows = [(k, v) for k, v in man.items() if v.get("found")]
rows.sort(key=lambda kv: (-kv[1].get("year", 0), kv[1]["brand"], kv[1]["name"]))
os.makedirs(f"{OUT}/sheets", exist_ok=True)
TW, TH, LW = 220, 124, 260
for s in range(0, len(rows), PER):
    part = rows[s:s + PER]; sh = Image.new("RGB", (LW + 6 * TW, TH * len(part)), "white"); d = ImageDraw.Draw(sh)
    for r, (k, v) in enumerate(part):
        d.text((6, r * TH + 6), f"{v.get('year','')} {v['brand']}\n{v['name']}"[:80], fill="black")
        allim = [im for col in v["colors"].values() for im in col["imgs"]]
        for c, im in enumerate(allim[:6]):
            try:
                t = Image.open(f"{OUT}/{im['f']}"); t.thumbnail((TW - 4, TH - 4)); sh.paste(t, (LW + c * TW, r * TH + 2))
            except Exception: pass
    sh.save(f"{OUT}/sheets/sheet-{s // PER:02d}.jpg", quality=70)
print(len(rows), "models on sheets")
