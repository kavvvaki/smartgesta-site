"""Характеристики из таблиц-списков Википедии (с учётом rowspan: объединённая ячейка в источнике относится ко всем её строкам).
python tools/site/wiki_rowspec2.py WIKIFILE MAP.json → {id: {key: value}}; MAP = {id: "точное имя в первой колонке таблицы"}"""
import json, re, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from wiki_tables2 import tables, parse_table
t = open(sys.argv[1]).read(); want = json.load(open(sys.argv[2])); out = {}
rows = []
for sec, body in tables(t):
    h, rs = parse_table(body)
    if h: rows += [(h, r) for r in rs]
def col(h, r, pat):
    for i, x in enumerate(h):
        if re.search(pat, x) and i < len(r): return r[i]
    return ""
for pid, nm in want.items():
    hit = [(h, r) for h, r in rows if r and r[0] == nm]
    if len(hit) != 1: continue
    h, r = hit[0]; sp = {}
    soc = col(h, r, r"chip|soc|processor")
    m = re.search(r"((?:Qualcomm )?Snapdragon \d+\w*\+?(?: Gen \d\+?)?(?: Elite)?|(?:MediaTek )?(?:Dimensity|Helio) \w+(?: Ultra| Max|\+)?|Unisoc \w+|Kirin \w+)", soc)
    if m: sp["soc"] = m.group(1).strip()
    m = re.search(r"(\d{4,5})\s*mAh", col(h, r, r"battery"))
    if m: sp["battery_mah"] = int(m.group(1))
    disp = col(h, r, r"display|screen")
    m = re.search(r"(\d{1,2}\.\d{1,2})\s*(?:\"|″|in|-inch|inch)", disp)
    if m: sp["display_size_in"] = float(m.group(1))
    m = re.search(r"(\d{3,4})\s*[x×]\s*(\d{3,4})", disp)
    if m: sp["display_resolution"] = f"{m.group(1)}x{m.group(2)}"
    ram = col(h, r, r"^ram$")
    if re.fullmatch(r"\s*\d{1,2}\s*GB\s*", ram): sp["ram_gb"] = int(re.search(r"\d+", ram).group())
    m = re.search(r"(\d{2,3})\s*W\b", col(h, r, r"charg|battery"))
    if m: sp["charging_wired_w"] = int(m.group(1))
    out[pid] = sp
print(json.dumps(out, ensure_ascii=False, indent=1))
