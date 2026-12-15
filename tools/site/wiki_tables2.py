"""Разбирает таблицы-списки моделей в wikitext с учётом rowspan.
Первая колонка «Model/Name» = модель; колонка с «release/released/launch/announced/date» = дата (если есть).
python tools/site/wiki_tables2.py FILE [FILE...] → JSON [{name, ym, file, section}]
ym: "ГГГГ-ММ", "ГГГГ" или "" (даты в таблице нет — годится только для сверки, не для добавления)."""
import json, re, sys

MON = {m: i + 1 for i, m in enumerate("january february march april may june july august september october november december".split())}
MON.update({m[:3]: v for m, v in list(MON.items())})


def clean(x):
    x = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", "", x, flags=re.S)
    x = re.sub(r"\{\{(?:Date table sorting|dts|Start date)\|([^{}]*)\}\}", lambda m: " ".join(p for p in m.group(1).split("|") if "=" not in p), x, flags=re.I)
    x = re.sub(r"<br\s*/?>", " / ", x)
    x = re.sub(r"<[^>]+>", " ", x)
    x = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", x)
    for _ in range(3):
        x = re.sub(r"\{\{[^{}]*\}\}", "", x)
    x = x.replace("'''", "").replace("''", "").replace("&nbsp;", " ")
    return re.sub(r"\s+", " ", x).strip(" |")


def date_of(t):
    t = t.lower()
    m = re.search(r"\b(20\d\d)[-/ ](\d{1,2})\b", t)
    if m and 1 <= int(m.group(2)) <= 12:
        return f"{m.group(1)}-{int(m.group(2)):02d}"
    m = re.search(r"\b(" + "|".join(MON) + r")\.?\s+(?:\d{1,2},?\s+)?(20\d\d)", t) or None
    if m:
        return f"{m.group(2)}-{MON[m.group(1)]:02d}"
    m = re.search(r"\b\d{1,2}\s+(" + "|".join(MON) + r")\.?\s+(20\d\d)", t)
    if m:
        return f"{m.group(2)}-{MON[m.group(1)]:02d}"
    m = re.search(r"\b(20\d\d)\b", t)
    return m.group(1) if m else ""


def cell_attrs(c):
    m = re.match(r'\s*((?:[a-z]+\s*=\s*"?[^"|]*"?\s*)+)\|(?!\|)(.*)$', c, flags=re.S)
    if m and re.search(r"(rowspan|colspan|style|class|align|width)", m.group(1)):
        a = m.group(1); rs = re.search(r'rowspan\s*=\s*"?(\d+)', a); cs = re.search(r'colspan\s*=\s*"?(\d+)', a)
        return int(rs.group(1)) if rs else 1, int(cs.group(1)) if cs else 1, m.group(2)
    return 1, 1, c


def tables(text):
    sec = ""
    i = 0
    for m in re.finditer(r"(\n=+\s*([^=\n]+?)\s*=+)|(\{\|)", text):
        pass
    pos = 0; depth = 0; start = None; secs = []
    for m in re.finditer(r"\n(=+)\s*([^=\n]+?)\s*\1|\{\||\|\}", text):
        g = m.group(0)
        if g.startswith("\n="):
            if depth == 0: sec = m.group(2)
        elif g == "{|":
            if depth == 0: start = m.end(); tsec = sec
            depth += 1
        else:
            depth -= 1
            if depth == 0 and start is not None:
                yield tsec, text[start:m.start()]
                start = None


def parse_table(body):
    rows = re.split(r"\n\s*\|-[^\n]*", body)
    header = []; out = []; pend = {}; hrs = []; hspan = []
    for r in rows:
        lines = r.split("\n")
        cells = []; kind = None
        for l in lines:
            s = l.strip()
            if s.startswith("|+"): continue
            if s.startswith("!"):
                kind = "h"; cells += [("h", c) for c in re.split(r"!!|\|\|", s[1:])]
            elif s.startswith("|"):
                kind = kind or "d"; cells += [("d", c) for c in s[1:].split("||")]
            elif cells:
                t, c = cells[-1]; cells[-1] = (t, c + "\n" + l)
        if not cells: continue
        if all(t == "h" for t, _ in cells):
            if out: continue
            hl = [cell_attrs(c) for _, c in cells]
            if not header:  # первая строка заголовка: раскрыть colspan, запомнить rowspan
                for rs, cs, c in hl:
                    header += [clean(c).lower()] * cs; hrs.append(rs) if False else None
                hspan = [cell_attrs(c)[0] for _, c in cells for _ in range(cell_attrs(c)[1])]
            else:  # подзаголовок (ROM/RAM под «Memory»): заполняет столбцы без rowspan
                it = iter(clean(c).lower() for rs, cs, c in hl for _ in range(cs))
                header = [h if hspan[i] > 1 else next(it, h) for i, h in enumerate(header)]
            continue
        row = []; col = 0; ci = 0
        cl = [cell_attrs(c) for _, c in cells]
        while ci < len(cl) or col in pend:
            if col in pend:
                v, n = pend[col]; row.append(v)
                if n > 1: pend[col] = (v, n - 1)
                else: del pend[col]
                col += 1; continue
            rs, cs, c = cl[ci]; ci += 1; v = clean(c)
            for _ in range(cs):
                row.append(v)
                if rs > 1: pend[col] = (v, rs - 1)
                col += 1
        out.append(row)
    return header, out


def main():
    res = []
    for f in sys.argv[1:]:
        t = open(f).read()
        for sec, body in tables(t):
            h, rows = parse_table(body)
            if not h or not rows: continue
            mi = next((i for i, x in enumerate(h) if re.search(r"model|name|device|phone", x)), 0)
            di = next((i for i, x in enumerate(h) if re.search(r"releas|launch|announc|date|introduc", x)), None)
            for r in rows:
                if mi >= len(r): continue
                name = r[mi]
                if not name or len(name) > 70 or name.lower() in ("model", "name"): continue
                ym = date_of(r[di]) if di is not None and di < len(r) else ""
                if ym and int(ym[:4]) < 2020: continue
                res.append({"name": name, "ym": ym, "file": f.split("/")[-1], "section": sec})
    print(json.dumps(res, ensure_ascii=False, indent=0))


if __name__ == "__main__": main()
