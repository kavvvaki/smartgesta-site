"""Достаёт модели и даты выхода из таблиц-списков Википедии (wikitext): первая ячейка строки = модель, {{Date table sorting|ГГГГ|ММ}} = дата.
python tools/site/wiki_table_models.py FILE [FILE...] → JSON [{name, ym, file, section}] (только с 2020 года)"""
import json, re, sys
def clean(x):
    x = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", "", x, flags=re.S); x = re.sub(r"<[^>]+>", " ", x)
    x = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", x); x = re.sub(r"\{\{[^{}]*\}\}", "", x)
    x = re.sub(r"^\s*(rowspan|colspan|style|class)=[^|]*\|", "", x.strip()); x = x.replace("'''", "").replace("''", "")
    return re.sub(r"\s+", " ", x).strip(" |")
out = []
for f in sys.argv[1:]:
    t = open(f).read(); sec = ""; last = None
    for part in re.split(r"\n\|-", t):
        h = re.findall(r"\n=+\s*([^=\n]+?)\s*=+", part)
        if h: sec = h[-1]; last = None
        lines = [l for l in part.split("\n") if l.startswith("|") and not l.startswith("|}") and not l.startswith("|-")]
        if not lines: continue
        first = lines[0][1:]
        if "!!" in first or first.strip().startswith("+"): continue
        name = clean(first.split("||")[0])
        m = re.search(r"Date table sorting\|(\d{4})\|(\d{1,2})", part) or re.search(r"Date table sorting\|(\d{4})", part)
        if m: last = (int(m.group(1)), int(m.group(2)) if m.lastindex and m.lastindex > 1 else 0)
        if not name or len(name) > 60 or not last: continue
        if last[0] >= 2020: out.append({"name": name, "ym": f"{last[0]}-{last[1]:02d}" if last[1] else str(last[0]), "file": f.split("/")[-1], "section": sec})
print(json.dumps(out, ensure_ascii=False, indent=0))
