from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import json, sys

F = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("D", F + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DB", F + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("DM", F + "DejaVuSansMono.ttf"))
from reportlab.lib.fonts import addMapping
addMapping("D", 0, 0, "D"); addMapping("D", 1, 0, "DB"); addMapping("D", 0, 1, "D"); addMapping("D", 1, 1, "DB")

INK = colors.HexColor("#14182A"); ACC = colors.HexColor("#2B59C3"); MUT = colors.HexColor("#5A6175"); LINE = colors.HexColor("#D5D9E3")
BG = colors.HexColor("#F1F3F8"); WARN = colors.HexColor("#FFF4E0"); WARNB = colors.HexColor("#E8A33D")
body = ParagraphStyle("b", fontName="D", fontSize=10.5, leading=14.5, textColor=INK, spaceAfter=5)
small = ParagraphStyle("s", parent=body, fontSize=9, leading=12, spaceAfter=0)
smallb = ParagraphStyle("sb", parent=small, fontName="DB")
mono = ParagraphStyle("m", parent=small, fontName="DM", fontSize=8.3, leading=11)
h1 = ParagraphStyle("h1", fontName="DB", fontSize=17, leading=21, textColor=INK, spaceBefore=4, spaceAfter=8)
h2 = ParagraphStyle("h2", fontName="DB", fontSize=12.5, leading=16, textColor=ACC, spaceBefore=10, spaceAfter=5)
title = ParagraphStyle("t", fontName="DB", fontSize=26, leading=31, textColor=INK, spaceAfter=6)
sub = ParagraphStyle("st", parent=body, fontSize=12, leading=16, textColor=MUT)
bul = ParagraphStyle("bu", parent=body, leftIndent=12, bulletIndent=2, spaceAfter=3)

S = []
P = lambda t, st=body: S.append(Paragraph(t, st))
def B(items):
    for t in items: S.append(Paragraph(t, bul, bulletText="•"))
def T(rows, widths, head=True, fs=small):
    data = [[Paragraph(str(c), smallb if (head and i == 0) else fs) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1 if head else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.4, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if head: st.append(("BACKGROUND", (0, 0), (-1, 0), BG))
    t.setStyle(TableStyle(st)); S.append(t); S.append(Spacer(1, 6))
def NOTE(t, bg=WARN, bd=WARNB):
    x = Table([[Paragraph(t, body)]], colWidths=[170 * mm])
    x.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), bg), ("LINEBEFORE", (0, 0), (0, -1), 3, bd),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    S.append(x); S.append(Spacer(1, 8))

meta = json.load(open(sys.argv[1]))

# ---------- титул ----------
S.append(Spacer(1, 30 * mm))
P("Smartgesta", title)
P("Паспорт проекта: что сделано, где всё хранится, какие нужны ключи и как это восстановить", sub)
S.append(Spacer(1, 6 * mm))
P("Состояние на 16 декабря 2026 года. Документ для владельца: для резервной копии, передачи проекта или продажи.", body)
S.append(Spacer(1, 8 * mm))
T([["Что", "Значение"],
   ["Проект", "Международная энциклопедия техники, вышедшей с 2020 года: каталог, характеристики, фото, видео, 3D, сравнение, цены"],
   ["Репозиторий (исходники)", "github.com/kavvvaki/smartgesta-site, ветка main. Резервная ветка: backup-2026-12-16"],
   ["Сайт-прототип", "claude.ai/artifact/BY4RF9aX5zcLMZQDZq6zLz (последняя версия 1797374999-2c26)"],
   ["План проекта", "claude.ai/artifact/Q8EGgvpqUgzythR97utEvR"],
   ["Моделей в каталоге", f"{meta['totals']['models']:,} моделей, {meta['totals']['brands']} брендов, {meta['totals']['claims']:,} проверяемых значений характеристик".replace(",", " ")],
   ["Этап", "Прототип сайта работает на настоящих данных; боевой сайт (Next.js + сервер + домен) ещё не развёрнут"]],
  [45, 125])
NOTE("<b>Ключи в этом документе не напечатаны намеренно.</b> Это правило проекта: ключи и пароли не пишутся ни в чат, ни в файлы. "
     "Ниже есть полный список ключей, для чего каждый нужен и где его взять заново. Сами значения храните в менеджере паролей "
     "(1Password, Bitwarden, Google Password Manager и т.п.). GitHub не показывает сохранённые ключи даже владельцу, поэтому, если копии нет, "
     "ключ выпускают заново на сайте сервиса — это бесплатно и занимает пару минут.")
S.append(PageBreak())

# ---------- 1. где хранится ----------
P("1. Где что хранится", h1)
T([["Место", "Что там", "Надёжность"],
   ["GitHub: kavvvaki/smartgesta-site, ветка main", "Весь код, документы, справочники, сиды данных, 35 автоматических задач (workflows), готовый сайт-прототип с данными. Полная история изменений (более 120 коммитов в этой копии)", "Основное хранилище"],
   ["GitHub: ветка backup-2026-12-16", "Неизменяемая копия состояния на 16.12.2026 (на случай, если что-то сломают в main)", "Резервная точка"],
   ["GitHub: служебные ветки (40)", "Сырьё, которое собирают автоматические задачи: presskit*, videos, prices, epa-tcl, media2-*, bg-in-* и др. Это «склад» скачанных фото и данных до упаковки в сайт", "Можно пересобрать задачами"],
   ["claude.ai: артефакт-прототип", "Опубликованная копия сайта для просмотра. Источник истины — репозиторий, артефакт можно опубликовать заново", "Витрина, не хранилище"],
   ["Архивы, выданные 16.12.2026 (3 zip)", "Полная копия проекта без истории Git: код и документы; данные сайта и 3D; фото. Проверено: из трёх архивов сайт собирается и открывается", "Ваша копия — сохраните в 2 местах"],
   ["GitHub Secrets репозитория", "Ключи сервисов (список в разделе 2)", "Значения не читаются обратно"],
   ["Supabase, проект vjzfwljkdsrbcvpxpyzg", "Задел для входа пользователей на сайт", "В вашем аккаунте Supabase"]],
  [52, 88, 30])
P("Состав архивов", h2)
T([["Файл", "Размер", "Что внутри"],
   ["Smartgesta_1_kod_dokumenty_2026-12-16.zip", "21 МБ", "Весь репозиторий без истории Git и без данных сайта: pipeline/ (импорт в базу), tools/ (все сборщики), db/ (схема базы), docs/, brand/ (логотип), media/, data/seed/ (ручные проверенные списки), .github/workflows/, .claude/skills/, код сайта web/prototype/v5 (index.html, assets)"],
   ["Smartgesta_2_sayt_dannye_3D_2026-12-16.zip", "37 МБ", "Папка data сайта: каталог, характеристики, видео, цены, миниатюры, 3D-модели (кроме фото)"],
   ["Smartgesta_3_foto_2026-12-16.zip", "104 МБ", "Папка data/press: упакованные официальные фото моделей"],
   ["SHA256.txt", "—", "Контрольные суммы: можно проверить, что архив не повреждён"]],
  [60, 20, 90])
P("Как развернуть копию из архивов: распаковать архив 1 в пустую папку; архивы 2 и 3 распаковать в её подпапку web/prototype/v5 "
  "(получится web/prototype/v5/data/...); затем в папке web/prototype/v5 выполнить <font name='DM'>python3 -m http.server 8000</font> и открыть в браузере localhost:8000.")
P("Рекомендация «3-2-1»: держите копию проекта минимум в трёх местах — GitHub, ваш компьютер или внешний диск, облако (Google Drive / Яндекс Диск / Dropbox). "
  "Скачайте три архива и положите их и на диск, и в облако.")
NOTE("<b>Внимание: репозиторий сейчас публичный.</b> Любой человек может открыть и скопировать код и собранные данные. Для продажи или защиты "
     "наработок лучше сделать его приватным: GitHub → репозиторий → Settings → General → Danger Zone → Change visibility → Private. "
     "Цена вопроса: у приватного репозитория бесплатно 2 000 минут автоматических задач в месяц (у публичного — без ограничения), "
     "поэтому ежедневные сборщики (видео, цены) могут упереться в лимит. Решение за вами.")

# ---------- 2. ключи ----------
P("2. Ключи и аккаунты", h1)
P("Ключи лежат в GitHub → репозиторий → Settings → Secrets and variables → Actions. Автоматические задачи берут их оттуда сами. "
  "В код и в файлы ключи не записываются (файл .env тоже не попадает в Git).")
T([["Ключ (имя в GitHub Secrets)", "Для чего", "Кто использует", "Где выпустить заново"],
   ["YOUTUBE_API_KEY", "Поиск официальных роликов на каналах брендов", "yt, yt-brand, yt-channels, yt-extra, veh-yt", "console.cloud.google.com → APIs → YouTube Data API v3 → Credentials"],
   ["KAGGLE_USERNAME, KAGGLE_KEY", "Бесплатные видеокарты Kaggle: перерисовка и обработка фото", "gen-kaggle", "kaggle.com → Settings → API → Create New Token"],
   ["SKETCHFAB_API_TOKEN", "Скачивание 3D-моделей со свободной лицензией", "sketchfab", "sketchfab.com → Settings → Password & API"],
   ["GEMINI_API_KEY", "Перевод интерфейса на ~50 языков (бесплатная квота)", "i18n", "aistudio.google.com → Get API key"],
   ["CF_AI_TOKEN, CLOUDFLARE_ACCOUNT_ID", "Cloudflare Workers AI: проба ИИ-иллюстраций", "ai-render", "dash.cloudflare.com → My Profile → API Tokens; ID аккаунта — на главной панели"],
   ["GROQ_API_KEY, CLOUDFLARE_API_TOKEN", "Задел для ИИ-цепочки и CDN (в коде пока не используются)", "—", "console.groq.com; dash.cloudflare.com"],
   ["GITHUB_TOKEN", "Выдаётся GitHub автоматически при каждом запуске задачи", "все задачи", "заводить не нужно"]],
  [40, 45, 35, 50])
P("Сервисы и аккаунты проекта", h2)
T([["Сервис", "Зачем", "Статус"],
   ["GitHub, аккаунт kavvvaki", "Хранение кода и данных, автоматические задачи (бесплатно)", "Работает"],
   ["GitHub, аккаунт soavtorapp-art", "Первый репозиторий проекта", "Заблокирован GitHub 13.12; всё перенесено в kavvvaki"],
   ["claude.ai", "Разработка (Claude), публикация прототипа и плана", "Работает"],
   ["Supabase", "Вход пользователей (задел)", "Создан проект"],
   ["Google Cloud (YouTube API), Kaggle, Sketchfab, Google AI Studio, Cloudflare, Groq", "Бесплатные квоты: видео, GPU, 3D, переводы, ИИ", "Ключи заведены"],
   ["Oracle Cloud Always Free", "Будущий бесплатный сервер (база + сайт)", "Ещё не создан"],
   ["Домен, Paddle (подписки), AdSense, партнёрки", "Запуск и деньги", "Ещё не подключались"]],
  [55, 70, 45])
NOTE("<b>При продаже или передаче проекта:</b> ключи привязаны к вашим личным аккаунтам Google, Kaggle, Cloudflare и т.д. "
     "Их не передают. Покупатель заводит свои ключи под теми же именами в своём GitHub, а вы удаляете (отзываете) свои на сайтах сервисов. "
     "Репозиторий передаётся штатно: Settings → General → Transfer ownership.", colors.HexColor("#E8F0FF"), ACC)

# ---------- 3. что сделано ----------
P("3. Что сделано (12–16 декабря 2026)", h1)
T([["Дата", "Что сделано"],
   ["12.12", "Схема базы (PostgreSQL): модели, модификации, характеристики-«утверждения» с источником, лицензией, датой, уровнем доверия и статусом проверки; журнал изменений; порог публикации. Справочники: 51 категория, 107 характеристик. Импорт VehiclesDB, TechAPI, подсказок из Excel: 67 576 моделей"],
   ["13.12", "Логотип владельца в векторе; прототип сайта v2–v5 на настоящих данных; дизайн «Аврора 2.0» (тёмная тема, стекло, сияние); каталог Wikidata (+29 тыс. моделей); фото с Wikimedia Commons с авторами; режимы оформления. Решение владельца: только техника, вышедшая с 2020 года"],
   ["14.12", "Чистка каталога 2020+: слиты 1 535 региональных вариантов; импорт NHTSA (мотоциклы, грузовики, автобусы), EPA (характеристики авто), ручные проверенные списки (вертолёты, гидроциклы, яхты, спецтехника). Перенос на аккаунт kavvvaki. Официальные фото Samsung и Apple, видео с официальных каналов, цены Apple по странам"],
   ["15.12", "iPhone и Samsung: все модели с 2020, фото всех цветов, удаление фона нейросетью BiRefNet, видео, 3D-модели (Sketchfab, свободные лицензии с указанием автора), вкладка «3D-модель», подсветка вокруг фото"],
   ["16.12 (ночь)", "Google Pixel: 28 моделей, фото владельца разобраны и исправлены, 3D, видео, характеристики. Сайт ускорен: главная 5,0→2,4 МБ, каталог телефонов 4,7→1,6 МБ и в 4 раза быстрее"],
   ["16.12", "Сверка телефонов с Википедией и официальными сайтами: удалено ~1000 повторов и ошибок, добавлены пропущенные модели с датами (Redmi, POCO, Xiaomi 17T Pro, 21 модель OPPO, Razr 70), убраны планшеты и ПК из телефонов. Телефонов: 4 845 → 3 812, все записи проверяемы"]],
  [22, 148])

P("Каталог в цифрах (на сайте)", h2)
rows = [["Категория", "Моделей", "С характеристиками"]]
names = {"phones": "Телефоны", "motorcycles": "Мотоциклы", "cpus": "Процессоры", "laptops": "Ноутбуки", "gpus": "Видеокарты", "cars": "Легковые авто",
         "tablets": "Планшеты", "mobile-chips": "Мобильные чипы", "trucks": "Грузовики", "monitors": "Мониторы", "smartwatches": "Смарт-часы",
         "buses": "Автобусы", "cameras": "Фотокамеры", "jet-skis": "Гидроциклы", "ships": "Суда", "rail": "Ж/д техника", "aircraft": "Самолёты",
         "boats-yachts": "Яхты", "tractors": "Тракторы", "helicopters": "Вертолёты", "excavators": "Экскаваторы", "drones": "Дроны"}
cs = sorted([c for c in meta["categories"] if c["models"] > 0], key=lambda c: -c["models"])
other = [0, 0]
for c in cs:
    if c["slug"] in names: rows.append([names[c["slug"]], f"{c['models']:,}".replace(",", " "), f"{c['ready']:,}".replace(",", " ")])
    else: other[0] += c["models"]; other[1] += c["ready"]
rows.append(["Прочее (краны, комбайны, наушники и др.)", other[0], other[1]])
rows.append(["Всего", f"{meta['totals']['models']:,}".replace(",", " "), f"{meta['totals']['ready']:,}".replace(",", " ")])
T(rows, [80, 40, 50])
P(f"Медиа: официальные фото — {sys.argv[2]} моделей, видео — {sys.argv[3]}, 3D-модели — {sys.argv[4]}. Фото и видео есть пока в основном у телефонов (Apple, Samsung, Google).", small)
S.append(PageBreak())

# ---------- 4. как работает ----------
P("4. Как всё устроено", h1)
P("Простыми словами: программы-сборщики берут сведения из открытых источников, каждое значение записывается вместе с источником, "
  "проверяется, затем из базы собирается сайт.")
T([["Шаг", "Что происходит", "Где"],
   ["1. Сбор", "Сборщики скачивают открытые базы (VehiclesDB, TechAPI, Wikidata, NHTSA, EPA), страницы Википедии, официальные сайты и пресс-центры брендов, YouTube, Sketchfab. Из чата Claude интернет открыт только для GitHub, поэтому сбор идёт в GitHub Actions — там интернет есть", "tools/*, .github/workflows/*"],
   ["2. Импорт в базу", "Нормализация названий и единиц, валидаторы (правдоподобие значений), поиск дублей. Каждое значение — «утверждение» с источником, лицензией и уровнем доверия A–E. Старые значения не удаляются, а заменяются новой версией", "pipeline/ (python pipeline/run_import.py), db/migrations/"],
   ["3. Ручная проверка", "Списки, сверенные вручную по Википедии и официальным сайтам: добавления, переименования, слияния. Каждый с источником и журналом", "data/seed/*.json, tools/site/*"],
   ["4. Медиа", "Фото: официальные пресс-киты → удаление фона нейросетью → отбраковка обрезанных и крупных планов → сетка кадров webp. Видео: только официальные каналы, встраивание плеером YouTube. 3D: только свободные лицензии, с автором", "tools/media/*, ветки presskit*, videos"],
   ["5. Сборка сайта", "Экспорт в сжатые файлы (каталог, характеристики, фото, миниатюры), прототип читает их напрямую", "web/prototype/tools/export2.py, web/prototype/v5/data"],
   ["6. Публикация", "Прототип публикуется как артефакт claude.ai. Боевой сайт: Next.js + PostgreSQL на сервере Oracle, Cloudflare перед ним (по плану)", "docs/ARCHITECTURE.md"]],
  [25, 105, 40])
P("Железные правила проекта (CLAUDE.md)", h2)
B(["Только модели с годом выхода 2020 и новее, год — с источником.",
   "Ничего не выдумывать: неизвестное оставляется пустым. Слух не равен факту.",
   "У каждого значения есть источник, ссылка, лицензия и дата. Изменения не стирают историю.",
   "Фото — только с понятными правами (пресс-киты, Wikimedia Commons с автором, своя графика). Сгенерированное не выдаётся за настоящее фото.",
   "Платные сервисы — только с согласия владельца, всегда с бесплатной альтернативой."])
S.append(PageBreak())

# ---------- 5. инструменты ----------
P("5. Инструменты и для чего они", h1)
P("Внешние сервисы и программы", h2)
T([["Инструмент", "Для чего", "Стоимость"],
   ["Claude (claude.ai, Claude Code)", "Разработка: пишет код, сверяет данные, собирает и публикует сайт. Работают два помощника: Claude A (сайт, электроника) и Claude B (транспорт, сверка телефонов)", "Подписка claude.ai"],
   ["GitHub + GitHub Actions", "Хранение, история, автоматические задачи с доступом в интернет", "0"],
   ["Python 3 (requests, Pillow, OpenCV, numpy)", "Все сборщики и обработка данных", "0"],
   ["PostgreSQL 16 + Docker Compose", "База каталога (схема в db/migrations)", "0"],
   ["BiRefNet, ISNet (нейросети)", "Удаление фона с фото товаров", "0, работает в Actions"],
   ["CLIP (нейросеть)", "Проверка, что на кадре именно устройство", "0"],
   ["Playwright (Chromium)", "Проверка сайта: скриншоты, скорость, ошибки", "0"],
   ["gltf-transform, model-viewer", "Сжатие и показ 3D-моделей", "0"],
   ["Kaggle (GPU), Cloudflare Workers AI, Gemini", "Тяжёлая обработка фото, ИИ-иллюстрации, переводы — бесплатные квоты", "0 в пределах квот"],
   ["HyperFrames, earshot, OpenMontage (tools/setup.sh)", "Задел медиафабрики: ролики и звук для соцсетей", "0"],
   ["Шрифты Geologica, JetBrains Mono", "Оформление сайта", "Свободные лицензии"]],
  [52, 93, 25])
P("Автоматические задачи GitHub Actions (35)", h2)
wf = [["Задача", "Что делает"],
      ["import-catalog (каждый пн)", "Скачивает источники, поднимает базу, полный импорт, выкладывает дамп базы и отчёт во вложения запуска"],
      ["yt (ежедневно), yt-extra (ежедневно), yt-channels (пн), yt-brand", "Видео с официальных каналов брендов (YouTube API)"],
      ["prices (ежедневно)", "Цены Apple по странам и магазинам → ветка prices"],
      ["presskit, presskit-apple, -apple-nr, -iphone, -iphone2, -samsung-in, -probe, samsung-list, apple-pages, render-gallery, fetch-pages", "Официальные фото и страницы производителей (Apple, Samsung, Google и др.)"],
      ["bg-remove, media2, hero-media", "Удаление фона (BiRefNet), студийные фоны, фото для витрины"],
      ["commons, fetch-media", "Фото с Wikimedia Commons с автором и лицензией"],
      ["sketchfab", "3D-модели со свободной лицензией"],
      ["wiki-models", "Страницы Википедии со списками моделей (для сверки)"],
      ["wd-catalog, wd-specs", "Каталог и характеристики из Wikidata"],
      ["epa, epa-tcl", "Характеристики авто США (EPA)"],
      ["veh-official, veh-wp, veh-yt", "Транспорт: официальные сайты, Википедия, видео"],
      ["gen-kaggle, ai-render", "ИИ-обработка фото на бесплатных GPU (проба)"],
      ["i18n", "Перевод интерфейса (Gemini)"],
      ["ci", "Автотесты при каждом изменении"]]
T(wf, [62, 108])
P("Папки с программами", h2)
T([["Папка", "Что там"],
   ["pipeline/atlas", "Ядро импорта: config.py (справочники, название бренда), db.py (миграции), loader.py, normalize.py, validate.py, validators/ (правдоподобие, дубли), importers/ (VehiclesDB, TechAPI, Wikidata, NHTSA vPIC, EPA, ручные сиды). Тесты: pytest pipeline/tests"],
   ["tools/media", "Фото, видео, 3D: пресс-киты (presskit*.py, smp.py — Samsung Mobile Press, carriers.py — T-Mobile/Verizon), упаковка (press_pack*.py, press_thumbs.py — миниатюры), удаление фона (bg_birefnet.py), фото владельца (owner_photos.py), видео (yt_*.py, videos_merge.py), 3D (sketchfab_fetch.py, phone3d_*.py)"],
   ["tools/site", "Сверка и правка каталога телефонов: phones_normalize*.py, phones_brand_fix.py, phones_manual_fix.py (правки по списку с источником), add_models.py, apply_specs.py, wiki_tables2.py / wiki_rowspec2.py (таблицы Википедии), move_category.py, motorola_dedup.py, restem.py (линейки моделей)"],
   ["tools/catalog, tools/vehicles", "Wikidata, NHTSA vPIC; транспорт (Claude B)"],
   ["tools/prices, tools/i18n, tools/gen", "Цены по странам; переводы; генерация на Kaggle"],
   ["web/prototype/v5", "Сайт-прототип: index.html, assets/app.js (вся логика), app.css, переводы; data/ — данные"],
   ["web/prototype/tools/export2.py", "Сборка данных сайта из базы (фильтр по году 2020+)"],
   ["data/seed", "Проверенные вручную списки и журналы всех правок (что, когда, по какому источнику)"],
   ["docs", "STATUS.md (журнал работ — читать первым), ARCHITECTURE, DATA_MODEL, SOURCE_REGISTER (источники и лицензии), CONTENT_POLICY, MEDIA_RIGHTS, COST_PLAN, отчёты по iPhone, Samsung, Google, транспорту"],
   ["brand", "Логотип в векторе и генераторы"],
   [".claude/skills", "Навыки для Claude (разработка, дизайн, видео, звук). Лицензии — THIRD_PARTY.md"]],
  [42, 128])

# ---------- 6. что работает ----------
P("6. Что работает, что нет", h1)
P("Работает", h2)
B(["Прототип сайта: каталог 29 категорий, поиск, фильтры, страницы моделей с характеристиками и сравнением с ровесниками, линейки поколений, сравнение, избранное, тёмная/светлая тема, выбор страны и валюты.",
   "Телефоны: 3 812 моделей, сверены с Википедией и официальными сайтами для Apple, Samsung, Google, Xiaomi, OPPO, Huawei, Motorola.",
   "Фото, видео и 3D для iPhone, Samsung и Google Pixel; цены Apple по странам.",
   "Автоматические сборщики в GitHub Actions; ежедневное обновление видео и цен.",
   "Восстановление из архивов проверено: сайт открывается."])
P("Не работает или не сделано", h2)
B(["Боевой сайт (Next.js), сервер, домен, оплата подписки Pro — ещё не развёрнуты. Сейчас есть только прототип.",
   "База PostgreSQL живёт только во время запуска задачи import-catalog; дамп лежит во вложениях запуска на GitHub 90 дней. Постоянной базы на сервере пока нет.",
   "Транспорт и прочие категории неполные (авто 399, наушники 3, дроны 7) — нужны сборщики на сервере.",
   "Фото нет у 64 моделей Samsung и у большинства моделей других брендов; у vivo, realme, HONOR сверка ещё впереди.",
   "Переводы интерфейса на 50 языков не получены; форум и лента советов — демо.",
   "Сайты GSMArena, магазин Samsung и подобные закрыты защитой от роботов — их не обходим."])
P("Что нужно от владельца", h2)
B(["Сохранить три архива минимум в двух местах (диск + облако) и ключи — в менеджере паролей.",
   "Решить: сделать репозиторий приватным (см. раздел 1).",
   "Фото Samsung для 64 моделей (список выдан ранее), по возможности — фото других брендов.",
   "Для запуска: создать сервер Oracle Cloud Always Free, купить домен (~10–15 $/год), позже — Paddle для подписок."])

# ---------- 7. продажа ----------
P("7. Если продавать проект", h1)
T([["Что передаётся", "Как"],
   ["Код, дизайн, логотип, документы, ручные списки", "Ваши — передаются вместе с репозиторием (Transfer ownership) или архивами"],
   ["Данные TechAPI (характеристики электроники)", "Лицензия CC BY-SA 4.0: можно использовать коммерчески, но с подписью «Data from TechAPI» и тем же условием для производных; нельзя продавать как закрытый платный API"],
   ["Данные VehiclesDB, Wikidata, Википедия, NHTSA, EPA", "Открытые лицензии (CC BY 4.0, CC0, CC BY-SA, общественное достояние) — с указанием источника"],
   ["Официальные фото производителей", "Права у производителей: используются как пресс-материалы о товаре. Покупателю передаётся право так же пользоваться, но не права на сами фото"],
   ["3D-модели со Sketchfab", "Лицензии CC BY / CC BY-SA / CC0, автор указан на сайте; указание автора обязательно сохранить"],
   ["Видео", "Не скачиваются, только встраивание плеером YouTube — переходят автоматически"],
   ["Ключи и аккаунты сервисов", "Не передаются: покупатель заводит свои, вы отзываете свои"]],
  [55, 115])
P("Порядок передачи: 1) сделать свежий архив и ветку-копию; 2) передать репозиторий новому владельцу на GitHub; "
  "3) покупатель заводит свои ключи в Settings → Secrets под теми же именами; 4) вы отзываете свои ключи на сайтах сервисов; "
  "5) переопубликовать сайт-прототип с аккаунта покупателя (или развернуть боевой сайт на его сервере).")


def foot(c, d):
    c.saveState(); c.setFont("D", 8); c.setFillColor(MUT)
    c.drawString(20 * mm, 10 * mm, "Smartgesta · паспорт проекта · 16.12.2026"); c.drawRightString(190 * mm, 10 * mm, str(d.page)); c.restoreState()

doc = SimpleDocTemplate(sys.argv[5], pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=18 * mm,
                        title="Smartgesta — паспорт проекта", author="Smartgesta")
doc.build(S, onFirstPage=foot, onLaterPages=foot)
