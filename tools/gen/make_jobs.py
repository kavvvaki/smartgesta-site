"""Список заданий для перерисовки фото по промпту владельца (media/studio/PROMPTS.md, промпт 2).
Вход: папки с media.json от сборщика фото (Commons: файл, автор, лицензия), лента новинок сайта (порядок), studio.json (фоны).
Выход: media/gen/jobs.json — [{id, cat, title, bg, src:[{url,file,author,license,page}]}], сначала модели из ленты на главной.
Запуск: python tools/gen/make_jobs.py <feed.txt> <папка_с_media.json>...  """
import base64, gzip, json, sys, glob, os, re, urllib.parse
feed_path, dirs = sys.argv[1], sys.argv[2:]
st = json.load(open("media/studio/studio.json"))
def bg_for(cat):
    k = cat if cat in st["backgrounds"] else st["alias"].get(cat)
    return st["backgrounds"][k]["bg"] if k in st["backgrounds"] else None
media = {}
for d in dirs:
    for f in glob.glob(os.path.join(d, "**", "media.json"), recursive=True):
        for k, v in json.load(open(f)).items():
            if v.get("images"): media.setdefault(str(k), v)
feed = json.loads(gzip.decompress(base64.b64decode(open(feed_path).read())))
order = [str(x["i"]) for x in feed]
seen, jobs = set(), []
def add(k):
    if k in seen or k not in media: return
    v = media[k]; bg = bg_for(v["cat"])
    yrs = [int(y) for y in re.findall(r"\b(19[5-9]\d|20[0-4]\d)\b", (v.get("desc") or "") + " " + (v.get("label") or ""))]
    if yrs and min(yrs) < 2020: return                      # снимок старой модели (ошибка сопоставления) — не перерисовываем
    if re.search(r"\b(1st|2nd|3rd|[4-9]th) generation\b", v.get("label") or "", re.I) and not yrs: return
    if not bg: return
    src = []
    for im in v["images"]:
        if im.get("tag") in ("interior", "engine", "inside"): continue  # салон/двигатель не ставим на подиум
        src.append({"url": "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(im["file"].replace(" ", "_")) + "?width=1600",
                    "file": im["file"], "author": im.get("author"), "license": im.get("license"), "page": im.get("page")})
    if not src: return
    seen.add(k); jobs.append({"id": k, "cat": v["cat"], "title": v.get("label"), "bg": bg, "src": src[:4]})
for k in order: add(k)
for k in sorted(media, key=lambda k: -int(k)): add(k)
json.dump(jobs, open("media/gen/jobs.json", "w"), ensure_ascii=False, indent=0)
print(len(jobs), "заданий;", sum(len(j["src"]) for j in jobs), "картинок; из ленты:", sum(1 for k in order if k in seen))
