"""Повторная проверка готовых кадров (CLIP: устройство целиком, не зарядка/не ряд из нескольких) и пересборка лент.
python tools/media/press_refilter.py SITE [ids...]"""
import base64, gzip, json, os, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clipcheck import is_device, many
site = sys.argv[1]
MAN = {a.split(":")[0]: {int(x) for x in a.split(":")[1].split(",")} for a in sys.argv[2:] if ":" in a}   # ручная выбраковка после просмотра: id:кадр,кадр
only = {a.split(":")[0] for a in sys.argv[2:]}
P = json.loads(gzip.decompress(base64.b64decode(open(f"{site}/data/press.txt").read())))
for k, v in P.items():
    if only and k not in only: continue
    F, per = v["f"], v["per"]
    fr = []
    for si in range(v["s"]):
        st = Image.open(f"{site}/data/press/{k}-{si}.webp").convert("RGBA")
        fr += [st.crop((j * F, 0, j * F + F, F)) for j in range(st.size[0] // F)]
    keep = []
    for i, f in enumerate(fr):
        if k in MAN:
            if i not in MAN[k]: keep.append(i)
            else: print(k, "drop (просмотр)", i)
            continue
        ok, sc, best = is_device(f, "phones", thr=0.7)
        if ok and not best.startswith(("several", "four")) and not many(f): keep.append(i)
        else: print(k, "drop", i, best, round(sc, 2))
    m = {o: n for n, o in enumerate(keep)}
    fr = [fr[i] for i in keep]
    for c in v["c"].values(): c["i"] = [m[i] for i in c["i"] if i in m]
    v["c"] = {c: x for c, x in v["c"].items() if x["i"]}
    v["g"] = [m[i] for i in v.get("g", []) if i in m]
    v["fs"] = [v["fs"][i] for i in keep] if v.get("fs") else []
    for si in range(v["s"]):
        try: os.remove(f"{site}/data/press/{k}-{si}.webp")
        except OSError: pass
    v["s"] = (len(fr) + per - 1) // per
    for si in range(v["s"]):
        part = fr[si * per:(si + 1) * per]; st = Image.new("RGBA", (F * len(part), F), (0, 0, 0, 0))
        for j, f in enumerate(part): st.paste(f, (j * F, 0))
        st.save(f"{site}/data/press/{k}-{si}.webp", "WEBP", quality=82, method=4)
raw = json.dumps(P, separators=(",", ":")).encode()
open(f"{site}/data/press.txt", "w").write(base64.b64encode(gzip.compress(raw, 9)).decode())
