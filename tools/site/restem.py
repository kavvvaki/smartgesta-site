"""Пересчитывает «линейку» (stem) у строк каталога после переименований и добавлений — как в web/prototype/tools/export2.py.
Без этого у новых моделей stem пустой и страница модели падает. python tools/site/restem.py phones [tablets ...]"""
import base64, gzip, json, re, sys
D = "web/prototype/v5/data"
def L(p): return json.loads(gzip.decompress(base64.b64decode(open(f"{D}/{p}").read())))
def S(p, o): open(f"{D}/{p}", "w").write(base64.b64encode(gzip.compress(json.dumps(o, ensure_ascii=False, separators=(",", ":")).encode(), 9)).decode())
B = L("meta.txt")["brands"]; stem_re = re.compile(r"\d+")
for slug in sys.argv[1:]:
    c = L(f"c/{slug}.txt"); stems = {}; lst = []
    for r in c["rows"]:
        base = re.sub(r"\s*\((?:19|20)\d\d\)|\s+(?:5G|4G|LTE|NFC|Dual SIM|UW)\b", "", r[2]).strip()
        st = stem_re.sub("#", base, count=1) if stem_re.search(base) else None; si = -1
        if st:
            k = B[r[1]] + "|" + st
            if k not in stems: stems[k] = len(lst); lst.append(st)
            si = stems[k]
        r[5] = si
        if r[6] is None: r[6] = 0
    c["stems"] = lst; S(f"c/{slug}.txt", c); print(slug, len(lst), "линеек")
