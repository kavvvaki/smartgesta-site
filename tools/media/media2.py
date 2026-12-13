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
os.makedirs(f"{OUT}/card", exist_ok=True); os.makedirs(f"{OUT}/full", exist_ok=True); os.makedirs(f"{OUT}/cut", exist_ok=True)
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
# --- фирменные студии по категориям (ТЗ, раздел 4) и пропорции (раздел 5) ---
GROUP = {}
for c in ("phones", "pdas", "e-readers", "fitness-trackers"): GROUP[c] = ("mobile", 720, 1280)
for c in ("tablets",): GROUP[c] = ("mobile", 1000, 1250)
for c in ("smartwatches", "cameras", "headphones"): GROUP[c] = ("mobile", 960, 1200)
for c in ("laptops", "desktops", "monitors", "servers", "networking", "tvs", "3d-printers"): GROUP[c] = ("computing", 1100, 1100)
for c in ("cpus", "gpus", "mobile-chips", "pc-components"): GROUP[c] = ("chips", 1100, 1100)
for c in ("cars", "motorcycles", "trucks", "buses", "vans", "mopeds-scooters", "e-bikes", "rail"): GROUP[c] = ("auto", 1600, 900)
for c in ("aircraft", "helicopters", "drones", "aircraft-engines"): GROUP[c] = ("air", 1600, 900)
for c in ("boats-yachts",): GROUP[c] = ("marine", 1600, 900)
for c in ("tractors", "excavators", "loaders", "combines", "cranes", "mining-trucks", "compact-equipment", "robots", "power-tools"): GROUP[c] = ("industrial", 1600, 900)
PAL = {  # верх, низ, свет, пол
 "mobile": ((52, 60, 74), (16, 19, 26), (120, 140, 170), (24, 28, 36)),
 "computing": ((36, 44, 56), (12, 15, 20), (110, 150, 190), (20, 24, 31)),
 "chips": ((30, 34, 40), (10, 11, 14), (90, 160, 150), (16, 18, 22)),
 "auto": ((70, 74, 80), (20, 21, 24), (220, 225, 232), (44, 46, 51)),
 "air": ((96, 112, 132), (30, 36, 46), (220, 232, 245), (58, 66, 78)),
 "marine": ((44, 62, 76), (12, 20, 28), (150, 190, 210), (22, 34, 44)),
 "industrial": ((62, 62, 60), (20, 20, 20), (210, 200, 180), (40, 40, 38)),
}
def grad(w, h, top, bot):
    g = Image.new("RGB", (1, 256)); px = g.load()
    for y in range(256):
        t = y / 255; px[0, y] = tuple(int(top[i] * (1 - t) + bot[i] * t) for i in range(3))
    return g.resize((w, h))
BGS = {}
def studio(group, W, H):
    key = (group, W, H)
    if key in BGS: return BGS[key]
    top, bot, light, floor = PAL[group]
    bg = grad(W, H, top, bot)
    glow = Image.new("L", (W, H), 0); d = ImageDraw.Draw(glow)
    d.ellipse((W * .15, -H * .25, W * .85, H * .75), fill=110)
    bg = Image.composite(Image.new("RGB", (W, H), light), bg, glow.filter(ImageFilter.GaussianBlur(min(W, H) * .18)))
    horizon = int(H * (.70 if W > H else .78))
    fl = Image.new("L", (W, H), 0); ImageDraw.Draw(fl).rectangle((0, horizon, W, H), fill=200)
    bg = Image.composite(grad(W, H, floor, tuple(max(0, c - 14) for c in floor)), bg, fl.filter(ImageFilter.GaussianBlur(H * .06)))
    if group in ("computing", "chips"):
        d2 = ImageDraw.Draw(bg); step = 48 if group == "computing" else 32
        for x in range(0, W, step): d2.line((x, 0, x, horizon), fill=tuple(min(255, c + 6) for c in top), width=1)
        for y in range(0, horizon, step): d2.line((0, y, W, y), fill=tuple(min(255, c + 6) for c in top), width=1)
        bg = bg.filter(ImageFilter.GaussianBlur(.6))
    if group == "mobile":  # световая платформа
        pl = Image.new("L", (W, H), 0); ImageDraw.Draw(pl).ellipse((W * .18, H * .80, W * .82, H * .90), fill=120)
        bg = Image.composite(Image.new("RGB", (W, H), (150, 165, 190)), bg, pl.filter(ImageFilter.GaussianBlur(18)))
    BGS[key] = (bg, horizon); return BGS[key]

# Фоны владельца (media/studio): если для раздела есть свой фон — ставим объект на его пол/подиум
STUDIO = {}
try:
    STUDIO = json.load(open(os.path.join(os.path.dirname(__file__), "..", "..", "media", "studio", "studio.json")))
except Exception:
    pass
OWN_BG = {}
def own_bg(cat):
    if not STUDIO: return None
    key = cat if cat in STUDIO["backgrounds"] else STUDIO["alias"].get(cat)
    if not key or key not in STUDIO["backgrounds"]: return None
    if key not in OWN_BG:
        b = STUDIO["backgrounds"][key]
        path = os.path.join(os.path.dirname(__file__), "..", "..", b["bg"])
        try: OWN_BG[key] = (Image.open(path).convert("RGB"), b["floor"])
        except Exception: OWN_BG[key] = None
    return OWN_BG[key]

def cutout(im, cat):
    with RLOCK:
        rgba = remove(im.convert("RGB"), session=SESS, post_process_mask=True)
    a = rgba.split()[-1]
    bbox = a.point(lambda v: 255 if v > 40 else 0).getbbox()
    if not bbox: return None, None
    fg_frac = sum(1 for v in a.resize((64, 48)).getdata() if v > 128) / (64 * 48)
    bw, bh = bbox[2] - bbox[0], bbox[3] - bbox[1]
    if fg_frac < 0.05 or fg_frac > 0.85 or bw < im.width * 0.25: return None, None
    obj = rgba.crop(bbox)
    group, W, H = GROUP.get(cat, ("auto", 1600, 900))
    ob = own_bg(cat)
    if ob:
        bg, floor = ob; W, H = bg.size; horizon = int(H * floor) - int(H * .04)
    else:
        bg, horizon = studio(group, W, H)
    s = min(W * 0.84 / obj.width, H * (0.62 if W > H else 0.70) / obj.height)
    o = obj.resize((max(1, int(obj.width * s)), max(1, int(obj.height * s))), Image.LANCZOS)
    x = (W - o.width) // 2; base = horizon + int(H * .04); y = base - o.height
    out = bg.copy()
    sh = Image.new("L", (W, H), 0); ImageDraw.Draw(sh).ellipse((x + o.width * .06, base - 12, x + o.width * .94, base + 16), fill=170)
    out.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(14)))
    if group in ("auto", "air", "mobile", "computing"):  # мягкое отражение
        rf = o.transpose(Image.FLIP_TOP_BOTTOM).crop((0, 0, o.width, int(o.height * .35)))
        ra = rf.split()[-1].point(lambda v: v * 0.16)
        grd = Image.linear_gradient("L").resize(rf.size).point(lambda v: 255 - v)
        from PIL import ImageChops
        rf.putalpha(ImageChops.multiply(ra, grd)); out.paste(rf, (x, base), rf)
    out.paste(o, (x, y), o)
    return out, obj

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
        studio = None; obj = None
        if c["tag"] not in NOCUT:
            try: studio, obj = cutout(im, w["cat"])
            except Exception: studio = None
        final = studio or im
        if final.width > 1600: final = final.resize((1600, round(final.height * 1600 / final.width)), Image.LANCZOS)
        n = len(ok)
        final.save(f"{OUT}/full/{w['id']}_{n}.webp", "WEBP", quality=76, method=5)
        if obj is not None:
            obj.thumbnail((1400, 1400)); obj.save(f"{OUT}/cut/{w['id']}_{n}.webp", "WEBP", quality=82, method=5)
        c["studio"] = bool(studio); ok.append(c)
    if not ok: return None
    # главное фото: первое студийное, иначе первое
    first = next((i for i, c in enumerate(ok) if c["studio"]), 0)
    if first:
        for a, b in ((0, "tmp"), (first, 0), ("tmp", first)):
            os.replace(f"{OUT}/full/{w['id']}_{a}.webp", f"{OUT}/full/{w['id']}_{b}.webp")
            if os.path.exists(f"{OUT}/cut/{w['id']}_{a}.webp"): os.replace(f"{OUT}/cut/{w['id']}_{a}.webp", f"{OUT}/cut/{w['id']}_{b}.webp")
        ok[0], ok[first] = ok[first], ok[0]
    cim = Image.open(f"{OUT}/full/{w['id']}_0.webp"); cim.thumbnail((640, 640), Image.LANCZOS); cim.save(f"{OUT}/card/{w['id']}.webp", "WEBP", quality=76)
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
