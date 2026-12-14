"""Перенести готовые ленты из сборки (SRC/data) в сайт (SITE/data): press.txt + data/press/<id>-<k>.webp.
Модели из KEEP (уже хорошо сделанные) не трогаются. Названия цветов из кодов («onyxblack» → «Onyx Black»).
python tools/media/merge_press.py SRC SITE [--keep id,id,...]"""
import base64, glob, gzip, json, os, shutil, sys
import wordninja
src, site = sys.argv[1], sys.argv[2]
keep = set(sys.argv[sys.argv.index("--keep") + 1].split(",")) if "--keep" in sys.argv else set()
dec = lambda f: json.loads(gzip.decompress(base64.b64decode(open(f).read())))
S = dec(f"{site}/data/press.txt"); N = dec(f"{src}/data/press.txt"); n = 0
for k, v in N.items():
    if k in keep: continue
    for c, x in v["c"].items():
        nm = x.get("n") or c
        if nm == c and nm.isalpha() and nm.islower(): x["n"] = " ".join(wordninja.split(nm)).title()
    for f in glob.glob(f"{site}/data/press/{k}-*.webp"): os.remove(f)
    for f in glob.glob(f"{src}/data/press/{k}-*.webp"): shutil.copy(f, f"{site}/data/press/")
    S[k] = v; n += 1
if "--alias" in sys.argv:          # дубли каталога («A56» и «A56 5G 2025») получают те же кадры
    for a, b in json.load(open(sys.argv[sys.argv.index("--alias") + 1])).items():
        if b in N and a not in keep:
            for f in glob.glob(f"{site}/data/press/{a}-*.webp"): os.remove(f)
            for f in glob.glob(f"{site}/data/press/{b}-*.webp"): shutil.copy(f, f"{site}/data/press/{a}-" + f.rsplit("-", 1)[1])
            S[a] = S[b]; n += 1
open(f"{site}/data/press.txt", "w").write(base64.b64encode(gzip.compress(json.dumps(S, separators=(",", ":")).encode(), 9)).decode())
print("merged", n, "models; site now", len(S))
