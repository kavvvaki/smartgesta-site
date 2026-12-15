"""Характеристики из строки таблицы-списка Википедии для заданных моделей (чип, батарея, экран, ОЗУ, память).
Берём только то, что прямо стоит в строке модели; ячейки, объединённые с соседними строками (rowspan), не угадываем.
python tools/site/wiki_row_specs.py WIKIFILE NAMES.json → {name: {key: value}}"""
import json, re, sys
t = open(sys.argv[1]).read(); names = json.load(open(sys.argv[2])); out = {}
def clean(x):
    x = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", "", x, flags=re.S); x = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", x)
    x = re.sub(r"<[^>]+>", " ", x); x = x.replace("&nbsp;", " "); return re.sub(r"[ \t]+", " ", x)
parts = re.split(r"\n\|-", t)
for nm in names:
    for p in parts:
        cells = [l for l in p.split("\n") if l.startswith("|")]
        if not cells: continue
        first = clean(cells[0][1:]).strip(" |'")
        first = re.sub(r"^\s*(rowspan|colspan|style)=\S+\s*\|", "", first).strip(" '")
        if first.lower() != nm.lower(): continue
        row = clean(p); sp = {}
        m = re.search(r"((?:Qualcomm )?Snapdragon [\w+ ]+?\d\w*|MediaTek (?:Dimensity|Helio) [\w+ ]+?\d\w*|(?:Dimensity|Helio) [\w+]+(?: \w+)?|Unisoc \w+|Xring \w+)", row)
        if m: sp["soc"] = m.group(1).strip()
        m = re.search(r"(\d{4,5})\s*mAh", row)
        if m: sp["battery_mah"] = int(m.group(1))
        m = re.search(r"(\d\.\d{1,2})\s*(?:\"|″|in\b|inch)", row)
        if m: sp["display_size_in"] = float(m.group(1))
        m = re.search(r"(\d{3,4})\s*[x×]\s*(\d{3,4})", row)
        if m: sp["display_resolution"] = f"{m.group(1)}x{m.group(2)}"
        m = re.search(r"(\d{1,2})\s*GB(?:\s*\(?LPDDR)", row)
        if m: sp["ram_gb"] = int(m.group(1))
        m = re.search(r"(\d{2,3})\s*W\b", row)
        if m: sp["charging_wired_w"] = int(m.group(1))
        out[nm] = sp; break
print(json.dumps(out, ensure_ascii=False, indent=1))
