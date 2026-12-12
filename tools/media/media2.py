"""Фото 2.0: больше снимков на модель, разметка ракурсов (салон, двигатель, внутри), отсев снимков с руками,
вырезание объекта и единый студийный фон Smartgesta.

python media2.py <shard> <shards> <out>
Выход: out/media.json {id: {qid,label,cat,images:[{file,author,license,license_url,page,tag,studio}]}}
       out/card/<id>.webp (480), out/full/<id>_<n>.webp (1200)
"""
import sys, os, io, re, json, time, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(__file__))
import commons_fetch as cfm
from PIL import Image, ImageFilter, ImageDraw

SH, NSH, OUT = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
LIMIT_MIN = float(os.environ.get("LIMIT_MIN", "110"))
T0 = time.time()
os.makedirs(f"{OUT}/card", exist_ok=True); os.makedirs(f"{OUT}/full", exist_ok=True)
cfm.OUT = OUT

TAGS = [("interior", r"interior|innenraum|cockpit|dashboard|cabin|inside view|seats|салон|intérieur|interieur"),
        ("engine", r"engine|motor(?!cycle)|moteur|двигател|powertrain"),
        ("inside", r"teardown|disassembl|mainboard|motherboard|logic board|pcb|internal|inside|die shot|die-shot|wafer"),
        ("rear", r"rear|heck|back view|arrière|сзади"),
        ("side", r"side view|profile|seite|lateral")]
NOCUT = {"interior", "engine", "inside"}

def tag_of(fname):
    for t, rx in TAGS:
        if re.search(rx, fname, re.I): return t
    return "front"

# --- руки ---
HANDS = None
try:
    import mediapipe as mp
    HANDS = mp.solutions.hands.Hands(static_image_mode=True, max_num_hands=2, min_detection_confidence=0.6)
except Exception as e:
    print("mediapipe недоступен:", e)
import threading
HLOCK = threading.Lock()
def has_hand(im):
    if HANDS is None: return False
    import numpy as np
    with HLOCK:
        r = HANDS.process(np.asarray(im.convert("RGB")))
    return bool(r.multi_hand_landmarks)

# --- вырезание ---
from rembg import remove, new_session
SESS = new_session("isnet-general-use")
RLOCK = threading.Lock()
W, H = 1200, 900
def studio_bg():
    bg = Image.new("RGB", (W, H), (9, 11, 16))
    glow = Image.new("L", (W, H), 0); d = ImageDraw.Draw(glow)
    d.ellipse((W * .1, H * .05, W * .9, H * .95), fill=255)
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    top = Image.new("RGB", (W, H), (30, 37, 48))
    bg = Image.composite(top, bg, glow)
    floor = Image.new("L", (W, H), 0); ImageDraw.Draw(floor).rectangle((0, H * .78, W, H), fill=70)
    floor = floor.filter(ImageFilter.GaussianBlur(40))
    return Image.composite(Image.new("RGB", (W, H), (4, 5, 8)), bg, floor)
BG = studio_bg()

def cutout(im):
    with RLOCK:
        rgba = remove(im.convert("RGB"), session=SESS, post_process_mask=True)
    a = rgba.split()[-1]
    bbox = a.point(lambda v: 255 if v > 40 else 0).getbbox()
    if not bbox: return None
    fg_frac = sum(1 for v in a.resize((64, 48)).getdata() if v > 128) / (64 * 48)
    bw, bh = bbox[2] - bbox[0], bbox[3] - bbox[1]
    if fg_frac < 0.05 or fg_frac > 0.85 or bw < im.width * 0.25: return None
    obj = rgba.crop(bbox)
    s = min(W * 0.82 / obj.width, H * 0.70 / obj.height)
    obj = obj.resize((max(1, int(obj.width * s)), max(1, int(obj.height * s))), Image.LANCZOS)
    x = (W - obj.width) // 2; y = int(H * 0.80) - obj.height
    out = BG.copy()
    sh = Image.new("L", (W, H), 0); ImageDraw.Draw(sh).ellipse((x + obj.width * .08, H * .80 - 14, x + obj.width * .92, H * .80 + 18), fill=150)
    out.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(14)))
    out.paste(obj, (x, y), obj)
    return out

def fetch_img(url):
    try:
        r = cfm.S.get(url, timeout=60)
        if r.status_code != 200: return None
        return Image.open(io.BytesIO(r.content)).convert("RGB")
    except Exception:
        return None

def work(w):
    if (time.time() - T0) / 60 > LIMIT_MIN: return None
    hit = cfm.find_item(w)
    if not hit: return None
    qid, label, desc = hit
    p18, ccat = cfm.claims(qid)
    files = [f for f in p18 if not cfm.BAD_FILE.search(f)][:2]
    if ccat: files += [f for f in cfm.cat_files(ccat, 24) if f not in files]
    if not files: return None
    meta = cfm.info(files[:24], 1600)
    cand = [meta[f] for f in files if f in meta]
    # порядок: обычные ракурсы, потом салон/двигатель/внутри; не больше 10
    for c in cand: c["tag"] = tag_of(c["file"])
    cand.sort(key=lambda c: (c["tag"] in NOCUT, ))
    ok = []
    for c in cand:
        if len(ok) >= 10: break
        im = fetch_img(c.pop("thumb"))
        if im is None or min(im.size) < 360: continue
        if w["cat"] in ("phones", "tablets", "smartwatches", "laptops", "cameras", "headphones", "e-readers") and has_hand(im): continue
        studio = None
        if c["tag"] not in NOCUT:
            try: studio = cutout(im)
            except Exception: studio = None
        final = studio or im
        if final.width > 1200: final = final.resize((1200, round(final.height * 1200 / final.width)), Image.LANCZOS)
        n = len(ok)
        final.save(f"{OUT}/full/{w['id']}_{n}.webp", "WEBP", quality=74, method=5)
        c["studio"] = bool(studio); ok.append(c)
    if not ok: return None
    # главное фото: первое студийное, иначе первое
    first = next((i for i, c in enumerate(ok) if c["studio"]), 0)
    if first:
        for a, b in ((0, "tmp"), (first, 0), ("tmp", first)):
            os.replace(f"{OUT}/full/{w['id']}_{a}.webp", f"{OUT}/full/{w['id']}_{b}.webp")
        ok[0], ok[first] = ok[first], ok[0]
    Image.open(f"{OUT}/full/{w['id']}_0.webp").resize((480, 360) if ok[0]["studio"] else (480, round(480 * Image.open(f"{OUT}/full/{w['id']}_0.webp").height / Image.open(f"{OUT}/full/{w['id']}_0.webp").width))).save(f"{OUT}/card/{w['id']}.webp", "WEBP", quality=74)
    return str(w["id"]), dict(qid=qid, label=label, desc=desc, cat=w["cat"], images=ok)

def main():
    wanted = json.load(open("media/wanted2.json"))[SH::NSH]
    res = {}; done = 0
    with cf.ThreadPoolExecutor(5) as ex:
        for r in ex.map(work, wanted):
            done += 1
            if r: res[r[0]] = r[1]
            if done % 250 == 0:
                print(f"{done}/{len(wanted)} found {len(res)} t={int(time.time()-T0)}s", flush=True)
                json.dump(res, open(f"{OUT}/media.json", "w"), ensure_ascii=False)
    json.dump(res, open(f"{OUT}/media.json", "w"), ensure_ascii=False)
    print("done", len(res), "studio", sum(1 for v in res.values() if v["images"][0]["studio"]))

if __name__ == "__main__":
    main()
