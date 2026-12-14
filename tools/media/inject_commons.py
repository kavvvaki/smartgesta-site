"""Добавить в общий список кадров (manifest) фото Wikimedia Commons: только файлы, в названии которых точно указана модель
(не «iPhone 15» на странице 15 Pro). python tools/media/inject_commons.py MERGED_MANIFEST COMMONS_DIR"""
import json, re, sys
VAR = {"pro", "max", "plus", "mini", "e", "air", "ultra", "duo", "fe", "fold", "flip", "edge", "lite"}
norm = lambda s: re.sub(r"[^a-z0-9]+", " ", s.lower()).split()
def exact(name, title):
    mt, tt = norm(name), norm(title)
    return any(tt[i:i + len(mt)] == mt and (i + len(mt) == len(tt) or tt[i + len(mt)] not in VAR) for i in range(len(tt) - len(mt) + 1))
mp, cd = sys.argv[1], sys.argv[2]
m = json.load(open(mp)); c = json.load(open(f"{cd}/manifest.json")); n = 0
for k, L in c.items():
    if k not in m or not L: continue
    nm = re.sub(r"\s*\(.*\)", "", m[k]["name"])
    keep = [dict(i, f="../" + cd.rstrip("/").split("/")[-1] + "/" + i["f"]) for i in L
            if exact(nm, i["title"].replace("File:", "")) or "SE" in m[k]["name"]]
    m[k]["colors"].pop("commons", None)
    if keep: m[k]["colors"]["commons"] = {"name": "Wikimedia Commons", "press": True, "imgs": keep}; n += len(keep)
json.dump(m, open(mp, "w"), ensure_ascii=False)
print("commons frames:", n)
