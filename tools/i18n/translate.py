"""Перевод словаря интерфейса Smartgesta (web/i18n/source.ru.json) на все языки сайта через Gemini (бесплатная квота).
Выход: out/<lang>.json {categories:{}, specs:{}, ui:{ru: перевод}}. Уже готовые языки пропускаются (out/ из ветки i18n)."""
import json, os, sys, time, requests
KEY = os.environ["GEMINI_API_KEY"]
MODELS = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-2.5-flash-lite"]
LANGS = [("en","English"),("es","Spanish"),("pt","Portuguese (Brazil)"),("fr","French"),("de","German"),("it","Italian"),("nl","Dutch"),("pl","Polish"),
 ("uk","Ukrainian"),("kk","Kazakh"),("uz","Uzbek (Latin)"),("az","Azerbaijani"),("ky","Kyrgyz"),("tr","Turkish"),("ar","Arabic"),("he","Hebrew"),("fa","Persian"),
 ("ur","Urdu"),("hi","Hindi"),("bn","Bengali"),("ta","Tamil"),("te","Telugu"),("mr","Marathi"),("zh","Chinese (Simplified)"),("zh-TW","Chinese (Traditional)"),
 ("ja","Japanese"),("ko","Korean"),("vi","Vietnamese"),("th","Thai"),("id","Indonesian"),("ms","Malay"),("fil","Filipino"),("sv","Swedish"),("no","Norwegian Bokmål"),
 ("da","Danish"),("fi","Finnish"),("cs","Czech"),("sk","Slovak"),("hu","Hungarian"),("ro","Romanian"),("bg","Bulgarian"),("sr","Serbian (Cyrillic)"),
 ("hr","Croatian"),("el","Greek"),("lt","Lithuanian"),("lv","Latvian"),("et","Estonian"),("ka","Georgian"),("hy","Armenian"),("sw","Swahili")]
def ask(prompt):
    for i in range(8):
        for m in MODELS:
            try:
                r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={KEY}", timeout=180,
                                  json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2}})
                if r.status_code == 200:
                    return json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
                print(m, r.status_code, r.text[:200], flush=True)
            except Exception as e: print(m, "err", e, flush=True)
        time.sleep(20 + 20 * i)
    return None
src = json.load(open("web/i18n/source.ru.json")); os.makedirs("out", exist_ok=True)
SYS = ("You translate the user interface of Smartgesta, an international encyclopedia of technology (phones, computers, cars, aircraft, ships). "
       "Translate from Russian into {L}. Keep brand names, model names, units (mAh, GB, km/h) and symbols unchanged. Be concise, natural UI wording. "
       "Return ONLY a JSON object with exactly the same keys, values translated.\n\n")
for code, L in LANGS:
    f = f"out/{code}.json"
    if os.path.exists(f): continue
    out = {}
    for part in ("categories", "specs"):
        out[part] = ask(SYS.format(L=L) + json.dumps(src[part], ensure_ascii=False)) or {}
    ui = {}; items = src["ui"]
    for i in range(0, len(items), 80):
        chunk = {str(j): t for j, t in enumerate(items[i:i + 80])}
        r = ask(SYS.format(L=L) + json.dumps(chunk, ensure_ascii=False)) or {}
        for j, t in chunk.items():
            if r.get(j): ui[t] = r[j]
    out["ui"] = ui
    ok = len(out["categories"]) >= len(src["categories"]) * .9 and len(ui) >= len(items) * .8
    if ok: json.dump(out, open(f, "w"), ensure_ascii=False, indent=0)
    print(code, "ok" if ok else "incomplete", len(out["categories"]), len(out["specs"]), len(ui), flush=True)
    time.sleep(4)
