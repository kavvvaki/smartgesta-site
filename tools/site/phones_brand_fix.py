"""Названия телефонов после переноса суббрендов: вернуть приставку суббренда («9A» бренда Redmi → «Redmi 9A», «X3» бренда POCO → «POCO X3»,
«11 Pro Plus» бренда REDMAGIC → «Red Magic 11 Pro Plus»), единое написание («Pocophone Poco C3», «Xiaomi Poco M3» → «POCO C3/M3»),
коллекционные выпуски того же телефона — к основной модели (Harry Potter, Lamborghini, Mercedes-AMG, Diamond Limited и т. п.),
японские операторские артикулы (XIG01) — убрать; не-телефоны — убрать. Потом слияние делает phones_normalize2.py.
Исходные бренды: data/seed/phones_brand_before_cleanup.json. Журнал: data/seed/phones_brand_fix_log.json
python tools/site/phones_brand_fix.py [--write]"""
import base64, gzip, json, re, sys, collections
D = "web/prototype/v5/data"
def L(p): return json.loads(gzip.decompress(base64.b64decode(open(f"{D}/{p}").read())))
def S(p, o): open(f"{D}/{p}", "w").write(base64.b64encode(gzip.compress(json.dumps(o, ensure_ascii=False, separators=(",", ":")).encode(), 9)).decode())
c, s = L("c/phones.txt"), L("search.txt"); B = s["brands"]; PH = s["cats"].index("phones")
before = json.load(open("data/seed/phones_brand_before_cleanup.json"))
crow = {r[0]: r for r in c["rows"]}; log = {"renamed": {}, "removed": {}}
PRE = {"Redmi": "Redmi", "POCO": "POCO", "REDMAGIC": "Red Magic", "iQOO": "iQOO"}
EDITION = re.compile(r"(?i)\s+(?:5G\s+)?(Harry Potter Edition|Lamborghini Squadra Corse Edition|Mercedes-AMG(?: Petronas)? F1 Team Edition|Daniel Arsham Edition|"
                     r"Gundam Limited Edition|Hello Kitty Limited Edition|Diamond Limited Edition|Customized Edition|Ceramic Special Edition|Titanium Edition|"
                     r"Silver Edition|World Champions Edition|Transformers Limited Edition|Nautical King Limited Edition|Dual Satellite Edition|Limited Edition|"
                     r"Champion Extreme Edition)\b")
NOT_PHONE = {"Watch Color"}
gone = set()
for r in s["rows"]:
    if r[1] != PH: continue
    n0 = n = r[3]; ob = before.get(str(r[0]))
    if n in NOT_PHONE: gone.add(r[0]); log["removed"][str(r[0])] = [n, "не телефон"]; continue
    n = re.sub(r"(?i)^(Pocophone\s+|Xiaomi\s+)?Poco\b", "POCO", n)
    if ob in PRE and not n.lower().startswith(PRE[ob].lower()) and not n.lower().startswith(("nubia red magic", "redmagic")):
        n = re.sub(r"^(Vivo|Nubia)\s+", "", n); n = f"{PRE[ob]} {n}"
    n = re.sub(r"(?i)^nubia\s+red\s*magic\b", "Red Magic", n)
    if B[r[2]] == "Xiaomi" and not re.match(r"(?i)^(redmi|poco|black shark|mi |mix|civi|xiaomi)", n) and ob == "Xiaomi" and re.match(r"^\d", n):
        n = "Xiaomi " + n   # «12R», «13C 5G» у бренда Xiaomi без приставки
    n = re.sub(r"\s+XIG0\d$", "", n)
    if B[r[2]] == "Xiaomi":  # с 2022 года официально «Xiaomi 12/13/14…», «Xiaomi MIX Flip/Fold 2+»; «Mi» — только до Mi 11
        n = re.sub(r"^Mi\s?(1[2-9]|1[2-9]T|1[2-9]S)\b", r"Xiaomi \1", n); n = re.sub(r"(?i)^(Mi |Xiaomi )?Mix (Flip|Fold \d|Fold\d|\d)", lambda m: "Xiaomi MIX " + m.group(2) if not m.group(0).lower().startswith("mi mix fold") or m.group(2) != "Fold" else m.group(0), n)
        n = re.sub(r"^Mi Mix Fold (\d)", r"Xiaomi MIX Fold \1", n); n = re.sub(r"^Mi Civi", "Xiaomi Civi", n); n = re.sub(r"^Civi\b", "Xiaomi Civi", n)
    if n != n0: log["renamed"][str(r[0])] = [n0, n]; r[3] = n; crow[r[0]][2] = n
# коллекционный выпуск → основная модель, если она есть у того же бренда («8T Cyberpunk 2077 Limited Edition» → «8T»)
ED = re.compile(r"(?i)\b(edition|limited)\b")
names = collections.defaultdict(set)
for r in s["rows"]:
    if r[1] == PH and r[0] not in gone: names[r[2]].add(r[3])
for r in s["rows"]:
    if r[1] != PH or r[0] in gone or not (EDITION.search(r[3]) or re.search(r"(?i)limited edition$", r[3])): continue
    w = r[3].split(); best = None
    for k in range(len(w) - 1, 0, -1):
        cand = " ".join(w[:k])
        rest = w[k:]
        if any(t.lower() in ("pro", "plus", "ultra", "max", "lite", "mini", "se", "neo", "prime", "turbo", "+", "extreme", "fold", "flip")
               or (re.search(r"\d", t) and not re.fullmatch(r"(?i)5g|4g|20[2-3]\d", t)) for t in rest): break
        for alt in (cand, re.sub(r"\s+5G$", "", cand)):
            if alt in names[r[2]] and alt != r[3]: best = alt; break
        if best: break
    if best:
        log["renamed"][str(r[0])] = [log["renamed"].get(str(r[0]), [r[3]])[0], best]; r[3] = best; crow[r[0]][2] = best
print("переименовано", len(log["renamed"]), "убрано", len(log["removed"]))
for k, v in list(log["renamed"].items())[:60]: print("  ", v)
if "--write" in sys.argv:
    s["rows"] = [r for r in s["rows"] if r[0] not in gone]; c["rows"] = [r for r in c["rows"] if r[0] not in gone]
    S("c/phones.txt", c); S("search.txt", s); json.dump(log, open("data/seed/phones_brand_fix_log.json", "w"), ensure_ascii=False, indent=1); print("записано")
