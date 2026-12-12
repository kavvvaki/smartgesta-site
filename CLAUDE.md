# Smartgesta — правила для Claude

Международная энциклопедия техники: каталог моделей и модификаций, новинки и новости, сравнение,
«Где купить», цены по странам, подписка Smartgesta Pro, медиафабрика для соцсетей.
Языки сайта: волна 1 (~22) с запуска, волна 2 (~25) сразу следом; ядро поддерживает любое число языков и RTL.
Название хранится в одной настройке (`pipeline/atlas/config.py: BRAND_NAME`, позже env `SITE_NAME`).

Владелец общается по-русски. Отвечай по-русски, коротко, без жаргона.
Полный план: https://claude.ai/artifact/Q8EGgvpqUgzythR97utEvR. Текущее состояние: `docs/STATUS.md` (читать первым).

## Железные правила
1. Ничего не выдумывать: ни характеристики, ни даты, ни цены, ни магазины, ни отзывы. Неизвестное = пусто.
2. Каждое значение = claim: источник, URL, лицензия, дата, уровень доверия (A–E), статус проверки.
3. Старые значения не удаляются: новая версия через `superseded_by`. Все изменения в `audit_log`.
4. Слух ≠ факт. Утечки и слухи публикуются только со статусом. Противоречия → очередь проверки, не «выбрать любое».
5. Страница индексируется только выше порога (`model_readiness.publishable`): год или статус, ≥5 проверенных
   характеристик, нет открытых suspect/conflict. Пустых SEO-страниц не делать.
6. Медиа: 3D не делаем. Фото — разрешённые пресс-киты, Wikimedia Commons с автором, своя графика. Видео на сайте —
   встраивание официальных роликов через плеер YouTube; чужие ролики не скачиваем и не перезаливаем.
   ИИ можно: апскейл, фон, свет, кадрирование, иллюстрации с меткой «Иллюстрация». Нельзя: генерировать «новые ракурсы
   и детали» реального товара и выдавать за настоящие.
7. Лицензии: VehiclesDB CC BY 4.0 (атрибуция), TechAPI CC BY-SA 4.0 («Data from TechAPI», share-alike — не в платный API),
   Excel от GPT = только подсказка (UNVERIFIED). Медиа без понятных прав не публиковать.
8. Перед любым платным сервисом показать владельцу цену и бесплатную альтернативу.
9. Секреты только в GitHub Secrets / .env (не коммитить). Демо-данные помечать DEMO.
10. Этап закрыт только после тестов и отчёта: что работает, что нет, что нужно от владельца. Обновить docs/STATUS.md.

## Где что лежит
- `db/migrations/` — схема PostgreSQL (применяется `pipeline/atlas/db.py: migrate`).
- `pipeline/` — Python: справочники (`atlas/config.py`), нормализация, валидаторы, загрузчик, импортёры источников.
  Запуск: `python pipeline/run_import.py` (источники в `.cache/`, качает `tools/fetch_sources.sh`). Тесты: `pytest pipeline/tests`.
- `web/` — сайт и админка на Next.js (этап 1).
- `docs/` — STATUS, ARCHITECTURE, DATA_MODEL, SOURCE_REGISTER, CONTENT_POLICY, COST_PLAN.
- `.claude/skills/` — навыки: процесс разработки (addyosmani), контекст-инжиниринг (`ctx-*`), дизайн (ui-ux-pro-max),
  видео (hyperframes*), звук (earshot, real-sound, sfx-sound-effects), стили роликов (lemo-opuscar). Лицензии: `THIRD_PARTY.md`.
- `tools/setup.sh` — ставит тяжёлые инструменты (HyperFrames CLI, earshot, библиотеку стилей Opuscar, OpenMontage).

## Сеть
В чате claude.ai интернет открыт только для GitHub и пакетных реестров. Wikidata, EPA, NHTSA, EPREL, сайты производителей
доступны в GitHub Actions и на сервере — сборщики пишутся так, чтобы работать там. Workflows запускать через REST:
`gh api -X POST repos/soavtorapp-art/smartgesta/actions/workflows/<file>.yml/dispatches -f ref=main` (GraphQL из чата не работает).

## Стек
Next.js + TypeScript, PostgreSQL + Drizzle, pg-boss (очереди в Postgres), поиск Postgres FTS + pg_trgm,
Cloudflare (CDN, R2 для медиа), Docker Compose на бесплатном сервере Oracle Cloud Always Free (Arm, 2 ядра/12 ГБ), Python для импорта. Redis/Meilisearch — только при нагрузке.
ИИ: сменный провайдер с цепочкой бесплатных квот (Gemini, Groq, Mistral, OpenRouter, Workers AI, Claude) и кэшем.

## Соцсети
Основной язык — английский, ежедневно во всех сетях. Раз в неделю выпуск на другом языке (пн RU, вт ES, ср JA, чт PT, пт KO,
сб DE, вс ZH) с субтитрами и подписью на этом языке; на YouTube — дополнительные звуковые дорожки. Русский — ежедневно в отдельном Telegram-канале.

## Деньги
Free / Smartgesta Pro (4,99 $/мес, 39 $/год) / Business (от 49 $/мес). Подписки через Paddle (merchant of record).
Плюс партнёрские ссылки, AdSense, помеченные платные места магазинов, заявки дилерам, API.
