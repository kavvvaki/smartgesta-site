"""press_pack v2: ветки presskit-* → data/press.txt + data/press/<id>-<k>.webp (ленты кадров F×F).
Отличия от v1:
- фон убирается мягко и только связанный с краями кадра, с узким порогом (серебристые/белые корпуса не «съедаются»);
- кадр, где несколько устройств (Apple: спереди+сзади, сзади+сбоку), режется на отдельные кадры — это ракурсы для «Поворота»;
- обрезанные краем кадра (крупные планы) отбрасываются;
- пресс-фото (цвет с press:true в манифесте) идут отдельной галереей "g" как есть (без вырезания), только целиком.
Формат записи: {"b","p","f","per","s","c":{код:{"i":[...],"h":"#rrggbb","n":"название"}},"g":[...]}
Запуск: python tools/media/press_pack2.py SITE ROOT1 [ROOT2 ...]  (первый корень с моделью побеждает; MERGED=json со слияниями id)"""
import re, base64, glob, gzip, json, os, sys
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
CAT = os.environ.get("CAT", "phones"); USE_CLIP = os.environ.get("CLIP", "1") == "1"
def device_ok(fr):
    if not USE_CLIP: return True
    from clipcheck import is_device
    ok, sc, best = is_device(fr, CAT, thr=float(os.environ.get("CLIP_THR", "0.7")))
    from clipcheck import many
    return ok and not best.startswith(("several", "four")) and not many(fr)     # групповые снимки (ряд из 3+ аппаратов) не берём: нужен один аппарат целиком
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
        plate = min(sub[0, 0, 3], sub[0, -1, 3], sub[-1, 0, 3], sub[-1, -1, 3]) > 250     # у подложки углы прямые и непрозрачные, у телефона — скруглены
        if plate and len(bd) and np.mean(np.abs(bd - np.median(bd, axis=0)).max(axis=1) < 12) > 0.85:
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
    # дырки внутри устройства (тёмный экран, блики) не трогаем: прозрачным остаётся только фон, связанный с краем кадра
    bgm = (al < 128).astype(np.uint8)
    n, lab = cv2.connectedComponents(bgm, connectivity=4)
    edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    holes = (bgm > 0) & ~np.isin(lab, list(edge))
    al[holes] = 255
    # ровный фон: нейросеть иногда «съедает» светлый корпус на светлом фоне; добираем по отличию цвета от фона,
    # но только в рамке того, что нашла нейросеть (тени и полосы под устройством не попадают)
    rgb = a[..., :3].astype(np.int16)
    bdr = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]]); bgc = np.median(bdr, axis=0)
    if np.mean(np.abs(bdr - bgc).max(axis=1) < 6) > 0.97:
        d = np.abs(rgb - bgc).max(axis=2)
        cm = cv2.morphologyEx((d > 9).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        ys, xs = np.where(al > 128)
        if len(ys):
            box = np.zeros_like(cm); box[max(0, ys.min() - 3):ys.max() + 4, max(0, xs.min() - 3):xs.max() + 4] = 1
            ramp = np.clip((d - 4) * 40, 0, 255).astype(np.uint8)          # мягкий край по цвету
            add = (cv2.dilate(cm, np.ones((3, 3), np.uint8)) > 0) & (box > 0)
            al = np.where(add, np.maximum(al, ramp), al)
            bgm = (al < 128).astype(np.uint8)
            n, lab = cv2.connectedComponents(bgm, connectivity=4)
            edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
            al[(bgm > 0) & ~np.isin(lab, list(edge))] = 255
    if (al > 128).mean() < 0.01: return None
    out = a.copy(); out[..., 3] = al
    return out

def flat_cut(al):
    """True, если какая-то сторона силуэта срезана прямой линией (кусок, а не аппарат целиком)."""
    ys, xs = np.where(al > 20)
    if not len(ys): return True
    al = al[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; H, W = al.shape
    res = []
    for side in (al, al[::-1], al.T, al.T[::-1]):
        L = side.shape[1]; d = max(2, int(side.shape[0] * 0.03))
        e = (side[0] >= 200).sum(); i = (side[d] >= 200).sum()
        res.append(round(e / max(1, i), 3) if i > 0.3 * L else 0)
    return max(res) > 0.95, res

def defringe(sub):
    """Убрать светлую/тёмную «кайму» фона по краю: цвет краевых пикселей берём из соседнего корпуса, край альфы поджимаем на 1 пиксель."""
    al = sub[..., 3]; op = (al >= 250).astype(np.float32)
    if op.sum() < 100: return sub
    rgb = sub[..., :3].astype(np.float32)
    num = cv2.blur(rgb * op[..., None], (7, 7)); den = cv2.blur(op, (7, 7))[..., None]
    fill = np.where(den > 0.05, num / np.maximum(den, 1e-3), rgb)
    edge = (al < 250)[..., None]
    out = sub.copy(); out[..., :3] = np.where(edge, fill, rgb).clip(0, 255).astype(np.uint8)
    out[..., 3] = np.minimum(al, cv2.erode(al, np.ones((3, 3), np.uint8)))
    return out

FOLD = False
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
        cm0 = (lab[y:y + h, x:x + w] == i) & (a[y:y + h, x:x + w, 3] > 128)
        cut_edge = False      # касается края кадра и срезан по нему ровной линией — это кусок, а не устройство целиком
        if y <= 1 and cm0[0].mean() > 0.3: cut_edge = True
        if y + h >= H - 1 and cm0[-1].mean() > 0.3: cut_edge = True
        if x <= 1 and cm0[:, 0].mean() > 0.3: cut_edge = True
        if x + w >= W - 1 and cm0[:, -1].mean() > 0.3: cut_edge = True
        # край кадра сам по себе не беда (снимок впритык), решает проверка углов ниже
        slim = min(w, h) / max(w, h) < 0.3                 # вид сбоку/сверху: у плоских граней углы почти прямые
        inside = x > 1 and y > 1 and x + w < W - 1 and y + h < H - 1
        cm = (lab[y:y + h, x:x + w] == i) & (a[y:y + h, x:x + w, 3] > 200)
        if not (slim and inside) and max(cm[0].mean(), cm[-1].mean(), cm[:, 0].mean(), cm[:, -1].mean()) > 0.95:   # срез ровной линией — кусок устройства
            continue
        al = a[y:y + h, x:x + w, 3]
        k = max(2, int(min(w, h) * 0.012))
        corners = [al[:k, :k], al[:k, -k:], al[-k:, :k], al[-k:, -k:]]
        slim = min(w, h) / max(w, h) < 0.3                 # вид сбоку/сверху: у плоских граней углы почти прямые
        inside = x > 1 and y > 1 and x + w < W - 1 and y + h < H - 1
        if sum(c.mean() < 60 for c in corners) < (2 if slim and inside else 3) or max(c.mean() for c in corners) > (255 if slim and inside else 160):      # у целого устройства углы скруглены и прозрачны; иначе это фон или срез
            continue
        sol = 0.0
        cnts, _ = cv2.findContours(cm0.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if cnts:
            c_ = max(cnts, key=cv2.contourArea); ha = cv2.contourArea(cv2.convexHull(c_))
            sol = cm0.sum() / max(1.0, ha)
            if os.environ.get("DBG"): print("  solidity", round(sol, 3), (h, w))
            if sol < 0.86 or sol > 1.05: continue      # рваный силуэт (осколки, «съеденный» корпус) — не устройство целиком
        if 0.88 < w / h < 1.14 and not FOLD: continue     # квадратный кусок у обычного телефона — это крупный план камеры
        sub = a[y:y + h, x:x + w].copy()
        keep = (lab[y:y + h, x:x + w] == i)
        keep = cv2.dilate(keep.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        sub[..., 3] = np.where(keep, sub[..., 3], 0)
        if not slim and flat_cut(sub[..., 3])[0]: continue                 # срезан прямой линией (кадр магазина обрезан) — не целиком
        if not FOLD and w > h * 1.15: continue                              # телефон «лёжа» — почти всегда обрезанный баннер
        a3 = sub[..., 3]; vis = a3 > 20
        if ((vis & (a3 < 230)).sum() / max(1, vis.sum())) > 0.05: continue     # растушёвка/полупрозрачный край — это кусок, а не аппарат целиком
        # «съеденные» места светлого корпуса: внутри выпуклой оболочки устройства всё, что отличается от фона, — корпус
        al2 = sub[..., 3]; solid = (al2 > 128).astype(np.uint8)
        cs_, _ = cv2.findContours(solid, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if cs_:
            hull = np.zeros_like(solid)
            for c_ in cs_:
                if cv2.contourArea(c_) > solid.sum() * 0.05: cv2.fillConvexPoly(hull, cv2.convexHull(c_), 1)
            hull = cv2.erode(hull, np.ones((5, 5), np.uint8)) > 0
            bgpx = a[..., :3][a[..., 3] == 0]
            bgc = np.median(bgpx.reshape(-1, 3), axis=0) if len(bgpx) else np.array([255, 255, 255])
            diff = np.abs(sub[..., :3].astype(np.int16) - bgc.astype(np.int16)).max(axis=2)
            fill = hull & (al2 < 230) & (diff > 6)
            fr_ = fill.sum() / max(1, solid.sum())
            if os.environ.get("DBG"): print("  fill", round(fr_, 3), sub.shape[:2])
            sub[..., 3] = np.where(fill, 255, al2)
            # телефон выпуклый: если силуэт цельный (один аппарат), всё внутри оболочки — корпус/экран, ничего не «съедаем»
            if sol > 0.93 and not FOLD:
                kk = max(5, int(min(sub.shape[:2]) * 0.012)) | 1
                core = cv2.erode(hull.astype(np.uint8), np.ones((kk, kk), np.uint8)) > 0
                sub[..., 3] = np.where(core, 255, sub[..., 3])
                outer = cv2.dilate(hull.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
                sub[..., 3] = np.where(outer, sub[..., 3], 0)          # тени и «призраки» вне силуэта убираем
            semi = hull & (sub[..., 3] > 20) & (sub[..., 3] < 215)
            sr = semi.sum() / max(1, solid.sum())
            if os.environ.get("DBG"): print("  semi", round(sr, 4), sub.shape[:2])
            hm = (hull & (sub[..., 3] <= 20)).astype(np.uint8)          # прозрачное внутри оболочки
            nl, hl = cv2.connectedComponents(hm, connectivity=8)
            rim = cv2.dilate((~hull).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
            touch = set(np.unique(hl[rim & (hm > 0)])) - {0}                 # вогнутости силуэта (кнопки, блок камер) — не дыры
            hole = (np.isin(hl, list(touch), invert=True) & (hm > 0)).sum() / max(1, solid.sum())
            if os.environ.get("DBG"): print("  hole", round(hole, 4))
            if sr > 0.006 or hole > (0.05 if FOLD else float(os.environ.get("HOLE", "0.015"))): continue          # полупрозрачные пятна внутри устройства = недорезанный фон или «съеденный» корпус
        res.append(defringe(sub))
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

def dup(s, sigs, thr=None):
    return any(np.abs(s - o).mean() < (thr or 2.5) for o in sigs)

def hexof(fr):
    a = np.array(fr.resize((120, 120)))
    p = a[(a[..., 3] > 200)][:, :3]
    p = p[~((p > 236).all(axis=1))] if len(p) else p
    if not len(p): return "#cccccc"
    p = p[np.argsort(p.sum(axis=1))]; mid = p[len(p) // 4: len(p) * 3 // 4]
    if not len(mid): mid = p
    return "#%02x%02x%02x" % tuple(int(x) for x in mid.mean(axis=0))

def srcid(srcs, i):
    """Короткая запись об источнике кадра: [кто, ссылка, автор, лицензия]; повторы схлопываются."""
    u = i.get("src", "")
    who = ("Wikimedia Commons" if "wikimedia" in u else "Apple Newsroom" if "/newsroom/" in u else
           "Apple Store" if "storeimages" in u else "Apple" if "apple.com" in u else (i.get("who") or u.split("/")[2] if "//" in u else u))
    rec = [who, i.get("page") or u, i.get("author", ""), i.get("lic", "© производитель, пресс-материалы" if "Apple" in who else "")]
    if rec not in srcs: srcs.append(rec)
    return srcs.index(rec)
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
        frames, cs, g, sigs, srcs, fs = [], {}, [], [], [], []
        FOLD = bool(re.search(r"Duo|Fold|Flip|Razr|Open|Mix Flip|Find N", v.get("name", ""), re.I)) or CAT != "phones"   # sigs общие на модель: один и тот же кадр не повторяется
        for c, x in v["colors"].items():
            if x.get("press"): continue
            idx, hexsrc, csig = [], None, []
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
                    if dup(s, sigs) or dup(s, csig, 7) or not device_ok(fr): continue
                    csig.append(s)
                    sigs.append(s); frames.append(fr); idx.append(len(frames) - 1); fs.append(srcid(srcs, i))
                    if hexsrc is None and len(ps) >= 1 and sub is ps[-1]: hexsrc = fr
            if idx and USE_CLIP:
                from clipcheck import view_rank
                rk = {j: view_rank(frames[j]) for j in idx}
                idx = sorted(idx, key=lambda j: (rk[j], idx.index(j)))      # экран → угол → торец → спинка
            if idx:
                cs[c] = {"i": idx, "h": hexof(hexsrc or frames[idx[-1]]), "n": x.get("name", c)}
        for c, x in v["colors"].items():
            if not x.get("press"): continue
            nc = 0
            for i in x["imgs"]:          # пресс-фото: тоже только вырезанное устройство целиком, сцены и фоны отбрасываются
                try: a = cut(to_rgba(f"{root}/{i['f']}"))
                except Exception: continue
                if a is None: continue
                for sub in pieces(a):
                    if sub.shape[0] * sub.shape[1] < 160 * 160: continue
                    fr = square(sub); s_ = sig(fr)
                    com = "wikimedia" in i.get("src", "")
                    if com and nc >= 4: continue
                    if dup(s_, sigs, 6 if com else None) or not device_ok(fr): continue
                    sigs.append(s_); frames.append(fr); g.append(len(frames) - 1); fs.append(srcid(srcs, i)); nc += com
        if not frames: continue
        ns = (len(frames) + PER - 1) // PER
        for si in range(ns):
            part = frames[si * PER:(si + 1) * PER]; st = Image.new("RGBA", (F * len(part), F), (0, 0, 0, 0))
            for j, fr in enumerate(part): st.paste(fr, (j * F, 0))
            st.save(f"{site}/data/press/{k}-{si}.webp", "WEBP", quality=82, method=4)
        out[k] = {"b": v.get("brand", ""), "p": v.get("page", ""), "f": F, "per": PER, "s": ns, "c": cs, "g": g, "src": srcs, "fs": fs}
        done.add(k)
        print(k, v.get("name"), {c: len(x["i"]) for c, x in cs.items()}, "press:", len(g), flush=True)
        if os.environ.get("INCR"):          # промежуточное сохранение после каждой модели (чтобы выкладывать частями)
            open(f"{site}/data/press.txt", "w").write(base64.b64encode(gzip.compress(json.dumps(out, separators=(",", ":")).encode(), 9)).decode())
raw = json.dumps(out, separators=(",", ":")).encode()
open(f"{site}/data/press.txt", "w").write(base64.b64encode(gzip.compress(raw, 9)).decode())
print(len(out), "models", sum(len(c["i"]) for v in out.values() for c in v["c"].values()) + sum(len(v.get("g", [])) for v in out.values()), "frames")
