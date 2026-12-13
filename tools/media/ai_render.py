"""Проба ИИ-перерисовки (бесплатный Cloudflare Workers AI, FLUX.2 klein 4B): по лучшей вырезке из hero-media
делает студийный кадр 1920px. Результат — ТОЛЬКО иллюстрация (метка «Иллюстрация, детали могут отличаться»).
Вход: папки hero/<key>/0.png; выход out/ai/<key>_<n>.jpg + sheet. Секреты: CF_AI_TOKEN, CLOUDFLARE_ACCOUNT_ID."""
import base64, io, json, os, sys, glob, requests
from PIL import Image
ACC, TOK = os.environ["CLOUDFLARE_ACCOUNT_ID"], os.environ["CF_AI_TOKEN"]
URL = f"https://api.cloudflare.com/client/v4/accounts/{ACC}/ai/run/@cf/black-forest-labs/flux-2-klein-4b"
NAMES = {"iphone17promax": "Apple iPhone 17 Pro Max smartphone", "s26ultra": "Samsung Galaxy S26 Ultra smartphone", "porsche911": "Porsche 911 sports car",
         "watchultra": "Apple Watch Ultra smartwatch", "a350": "Airbus A350 airliner", "cruise": "cruise ship", "helicopter": "helicopter",
         "rtx5090": "graphics card", "macbookpro": "Apple MacBook Pro laptop", "ferrari": "Ferrari sports car", "panigale": "Ducati Panigale motorcycle"}
os.makedirs("out/ai", exist_ok=True); done = []
for f in sorted(glob.glob(sys.argv[1] + "/*/0.png")):
    key = f.split("/")[-2]
    if key not in NAMES: continue
    im = Image.open(f).convert("RGBA"); bg = Image.new("RGBA", im.size, (128, 128, 132, 255)); bg.alpha_composite(im)
    ref = bg.convert("RGB"); ref.thumbnail((500, 500)); b = io.BytesIO(); ref.save(b, "PNG")
    wide = im.width > im.height * 1.2
    prompt = (f"Professional studio product photograph of the exact {NAMES[key]} shown in the reference image, same design, same colors, "
              "same proportions and details, three-quarter view, centered, seamless dark graphite gradient backdrop, soft key light, "
              "subtle rim light, reflective floor, ultra sharp, high detail, photorealistic, no text, no logos added, no people, no hands")
    for n in range(2):
        r = requests.post(URL, headers={"Authorization": f"Bearer {TOK}"}, timeout=180,
                          files={"input_image_0": ("ref.png", b.getvalue(), "image/png")},
                          data={"prompt": prompt, "width": "1920" if wide else "1280", "height": "1080" if wide else "1600", "seed": str(7 + n)})
        ct = r.headers.get("content-type", "")
        try:
            data = base64.b64decode(r.json()["result"]["image"]) if "json" in ct else r.content
            Image.open(io.BytesIO(data)).convert("RGB").save(f"out/ai/{key}_{n}.jpg", quality=92); done.append(f"{key}_{n}")
            print("ok", key, n, flush=True)
        except Exception as e: print("fail", key, r.status_code, r.text[:300], flush=True)
json.dump(done, open("out/ai/done.json", "w"))
