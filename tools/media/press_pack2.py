"""press_pack v2: ветки presskit-* → data/press.txt + data/press/<id>-<k>.webp (ленты кадров F×F).
Отличия от v1:
- фон убирается мягко и только связанный с краями кадра, с узким порогом (серебристые/белые корпуса не «съедаются»);
- кадр, где несколько устройств (Apple: спереди+сзади, сзади+сбоку), режется на отдельные кадры — это ракурсы для «Поворота»;
- обрезанные краем кадра (крупные планы) отбрасываются;
- пресс-фото (цвет с press:true в манифесте) идут отдельной галереей "g" как есть (без вырезания), только целиком.
Формат записи: {"b","p","f","per","s","c":{код:{"i":[...],"h":"#rrggbb","n":"название"}},"g":[...]}
Запуск: python tools/media/press_pack2.py SITE ROOT1 [ROOT2 ...]  (первый корень с моделью побеждает; MERGED=json со слияниями id)"""
import base64, glob, gzip, json, os, sys
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
CAT = os.environ.get("CAT", "phones"); USE_CLIP = os.environ.get("CLIP", "1") == "1"
def device_ok(fr):
    if not USE_CLIP: return True
    from clipcheck import is_device
    return is_device(fr, CAT, thr=float(os.environ.get("CLIP_THR", "0.7")))[0]
from PIL import Image
site, roots = sys.argv[1], sys.argv[2:]
F = int(os.environ.get("F", "800")); PER = 10; TH = float(os.environ.get("BG_TH", "9"))
os.makedirs(f"{site}/data/press", exist_ok=True)

def to_rgba(path):
    return np.array(Image.open(path).convert("RGBA"))

def cut(a):
    """a: HxWx4 uint8. Возвращает RGBA с прозрачным фоном или None, если фон не однородный/это фото."""
    if a[..., 3].min() < 250:
        ys, xs = np.where(a[..., 3] > 250)
        if not len(ys): return None
        y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
        sub = a[y0:y1 + 1, x0:x1 + 1]
        bd = np.concatenate([sub[0], sub[-1], sub[:, 0], sub[:, -1]])
        bd = bd[bd[:, 3] > 250][:, :3].astype(np.int16)
        if len(bd) and np.mean(np.abs(bd - np.median(bd, axis=0)).max(axis=1) < 12) > 0.85:
            # непрозрачная подложка (Apple: светлый прямоугольник на прозрачном холсте) — кладём на её цвет и режем как обычно
            a = sub[..., :3]
            a = np.dstack([a, np.full(a.shape[:2], 255, np.uint8)])
        else:
            return a                     # настоящий вырез с прозрачным фоном
    for _ in range(2):   # подложка в подложке (белый холст + светло-серый прямоугольник Apple): обрезаем до внутренней
        rgb = a[..., :3].astype(np.int16)
        b0 = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]]); c0 = np.median(b0, axis=0)
        ys, xs = np.where(np.abs(rgb - c0).max(axis=2) > 3)
        if not len(ys): return None
        y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
        if y0 <= 1 and x0 <= 1 and y1 >= a.shape[0] - 2 and x1 >= a.shape[1] - 2: break
        sub = rgb[y0:y1 + 1, x0:x1 + 1]
        bd = np.concatenate([sub[0], sub[-1], sub[:, 0], sub[:, -1]])
        if (y1 - y0) > 50 and (x1 - x0) > 50 and np.abs(np.median(bd, axis=0) - c0).max() > 3 and np.mean(np.abs(bd - np.median(bd, axis=0)).max(axis=1) < 8) > 0.9:
            a = a[y0:y1 + 1, x0:x1 + 1]
        else:
            break
    H, W = a.shape[:2]
    rgb = a[..., :3].astype(np.int16)
    border = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
    bg = np.median(border, axis=0)
    if np.mean(np.abs(border - bg).max(axis=1) < 14) < 0.85:
        return None                      # края не однородные — это сцена/фото с окружением, такие кадры не берём
    return ai_alpha(a)

_SESS = None
def ai_alpha(a):
    """Фон убирает нейросеть ISNet (rembg, локально, бесплатно): аккуратные края у белых/серебристых корпусов, без полос и «съеденных» кусков."""
    global _SESS
    from rembg import new_session, remove
    if _SESS is None: _SESS = new_session(os.environ.get("REMBG_MODEL", "isnet-general-use"))
    im = Image.fromarray(a[..., :3]); W0, H0 = im.size
    sc = min(1.0, 1600 / max(W0, H0)); small = im.resize((int(W0 * sc), int(H0 * sc)), Image.LANCZOS) if sc < 1 else im
    m = remove(small, session=_SESS, only_mask=True, post_process_mask=False)
    m = m.resize((W0, H0), Image.LANCZOS)
    al = np.array(m)
    al = np.where(al < 12, 0, al).astype(np.uint8)
    if (al > 128).mean() < 0.01: return None
    out = a.copy(); out[..., 3] = al
    return out

def pieces(a):
    """Разрезать на отдельные устройства. Возвращает список RGBA-кадров (каждый — целиком в кадре)."""
    H, W = a.shape[:2]
    m = (a[..., 3] > 40).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    comps = [(st[i, cv2.CC_STAT_AREA], i) for i in range(1, n)]
    if not comps: return []
    big = max(c[0] for c in comps)
    res = []
    for area, i in sorted(comps, key=lambda c: st[c[1], cv2.CC_STAT_LEFT]):
        if area < big * 0.22: continue
        x, y, w, h = st[i, 0], st[i, 1], st[i, 2], st[i, 3]
        mx, my = max(3, W * 0.015), max(3, H * 0.015)
        if x <= mx or y <= my or x + w >= W - mx or y + h >= H - my:   # упирается в край (или почти) — крупный план/кусок
            continue
        cm = (lab[y:y + h, x:x + w] == i) & (a[y:y + h, x:x + w, 3] > 200)
        if max(cm[0].mean(), cm[-1].mean(), cm[:, 0].mean(), cm[:, -1].mean()) > 0.95:   # срез ровной линией — кусок устройства
            continue
        al = a[y:y + h, x:x + w, 3]
        k = max(2, int(min(w, h) * 0.025))
        corners = [al[:k, :k], al[:k, -k:], al[-k:, :k], al[-k:, -k:]]
        if sum(c.mean() < 60 for c in corners) < 3:      # у целого устройства углы скруглены и прозрачны; иначе это фон или срез
            continue
        sub = a[y:y + h, x:x + w].copy()
        keep = (lab[y:y + h, x:x + w] == i)
        keep = cv2.dilate(keep.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        sub[..., 3] = np.where(keep, sub[..., 3], 0)
        res.append(sub)
    return res

def square(sub, pad=1.06):
    h, w = sub.shape[:2]; s = int(max(h, w) * pad)
    c = np.zeros((s, s, 4), np.uint8); y, x = (s - h) // 2, (s - w) // 2; c[y:y + h, x:x + w] = sub
    return Image.fromarray(c).resize((F, F), Image.LANCZOS)

def photo(path):
    im = Image.open(path).convert("RGB"); w, h = im.size
    s = max(w, h); c = Image.new("RGBA", (s, s), (0, 0, 0, 0)); c.paste(im, ((s - w) // 2, (s - h) // 2))
    return c.resize((F, F), Image.LANCZOS)

def sig(im):
    return np.array(im.resize((24, 24))).astype(np.int16)

def dup(s, sigs):
    return any(np.abs(s - o).mean() < 2.5 for o in sigs)

def hexof(fr):
    a = np.array(fr.resize((120, 120)))
    p = a[(a[..., 3] > 200)][:, :3]
    p = p[~((p > 236).all(axis=1))] if len(p) else p
    if not len(p): return "#cccccc"
    p = p[np.argsort(p.sum(axis=1))]; mid = p[len(p) // 4: len(p) * 3 // 4]
    if not len(mid): mid = p
    return "#%02x%02x%02x" % tuple(int(x) for x in mid.mean(axis=0))

MERGED = json.load(open(os.environ["MERGED"])) if os.environ.get("MERGED") else {}
ONLY = set(os.environ.get("ONLY", "").split()) - {""}
out = {}
if os.path.exists(f"{site}/data/press.txt") and not os.environ.get("FRESH"):
    out = json.loads(gzip.decompress(base64.b64decode(open(f"{site}/data/press.txt").read())))
done = set()
for root in roots:
    man = json.load(open(f"{root}/manifest.json"))
    for k0, v in man.items():
        k = MERGED.get(k0, k0)
        if k in done or (ONLY and k not in ONLY): continue
        if not v.get("found") or not v.get("colors"): continue
        frames, cs, g, sigs = [], {}, [], []   # sigs общие на модель: один и тот же кадр не повторяется
        for c, x in v["colors"].items():
            if x.get("press"): continue
            idx, hexsrc = [], None
            for i in x["imgs"]:
                try:
                    a = cut(to_rgba(f"{root}/{i['f']}"))
                except Exception as e:
                    print("err", i["f"], e); continue
                if a is None: continue
                ps = pieces(a)
                if (i.get("angle") or "main") == "main" and len(ps) == 2: ps = ps[::-1]   # Apple: сперва экран, потом спинка
                for sub in ps:
                    fr = square(sub); s = sig(fr)
                    if dup(s, sigs) or not device_ok(fr): continue
                    sigs.append(s); frames.append(fr); idx.append(len(frames) - 1)
                    if hexsrc is None and len(ps) >= 1 and sub is ps[-1]: hexsrc = fr
            if idx:
                cs[c] = {"i": idx, "h": hexof(hexsrc or frames[idx[-1]]), "n": x.get("name", c)}
        for c, x in v["colors"].items():
            if not x.get("press"): continue
            for i in x["imgs"]:          # пресс-фото: тоже только вырезанное устройство целиком, сцены и фоны отбрасываются
                try: a = cut(to_rgba(f"{root}/{i['f']}"))
                except Exception: continue
                if a is None: continue
                for sub in pieces(a):
                    if sub.shape[0] * sub.shape[1] < 160 * 160: continue
                    fr = square(sub); s_ = sig(fr)
                    if dup(s_, sigs) or not device_ok(fr): continue
                    sigs.append(s_); frames.append(fr); g.append(len(frames) - 1)
        if not frames: continue
        ns = (len(frames) + PER - 1) // PER
        for si in range(ns):
            part = frames[si * PER:(si + 1) * PER]; st = Image.new("RGBA", (F * len(part), F), (0, 0, 0, 0))
            for j, fr in enumerate(part): st.paste(fr, (j * F, 0))
            st.save(f"{site}/data/press/{k}-{si}.webp", "WEBP", quality=82, method=4)
        out[k] = {"b": v.get("brand", ""), "p": v.get("page", ""), "f": F, "per": PER, "s": ns, "c": cs, "g": g}
        done.add(k)
        print(k, v.get("name"), {c: len(x["i"]) for c, x in cs.items()}, "press:", len(g), flush=True)
raw = json.dumps(out, separators=(",", ":")).encode()
open(f"{site}/data/press.txt", "w").write(base64.b64encode(gzip.compress(raw, 9)).decode())
print(len(out), "models", sum(len(c["i"]) for v in out.values() for c in v["c"].values()) + sum(len(v.get("g", [])) for v in out.values()), "frames")
