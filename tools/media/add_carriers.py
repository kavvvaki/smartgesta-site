"""Добавить кадры из carriers.json в манифест слияния (merged/manifest.json). Запуск из корня presskit-папок:
python tools/media/add_carriers.py merged/manifest.json carriers/carriers.json"""
import json, os, sys
man, car = sys.argv[1:3]
M = json.load(open(man)); C = json.load(open(car)); n = 0
base = os.path.dirname(os.path.abspath(man))
for k, cols in C.items():
    for code, imgs in cols.items():
        col = M.get(k, {}).get("colors", {}).get(code)
        if col is None: continue
        have = {i.get("src") for i in col["imgs"]}
        for i in imgs:
            if i["src"] in have: continue
            col["imgs"].append({"f": os.path.relpath(os.path.abspath(i["f"]), base), "src": i["src"], "who": i["who"], "page": i.get("page"), "angle": i.get("angle")}); n += 1
json.dump(M, open(man, "w"), ensure_ascii=False, indent=1); print("added", n)
