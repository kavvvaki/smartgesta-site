# Smartgesta — задание для второго Claude (транспорт)

Владелец спит. Работай непрерывно и без вопросов. Отвечай владельцу по-русски, коротко, без жаргона.
Прочитай сначала: `CLAUDE.md` (железные правила), `docs/STATUS.md`, этот файл и **`docs/MEDIA_SOURCES.md`** (откуда брать фото, видео, анимации и что можно).

## Ссылки
- Репозиторий (публичный): https://github.com/kavvvaki/smartgesta-site, ветка `main`
- Сайт-прототип (артефакт): https://claude.ai/artifact/HDES5T4LVW4UWj4bm6spKB — **его публикует только Claude A**
- Полный план проекта: https://claude.ai/artifact/Q8EGgvpqUgzythR97utEvR
- Официальные сайты брендов (378 брендов от владельца): `media/brand_sites.json` (категории «Легковые авто», «Мотоциклы и скутеры»…)
- Supabase (вход на сайт): проект `vjzfwljkdsrbcvpxpyzg` — тебе не нужен
- Секреты уже в GitHub Secrets: `YOUTUBE_API_KEY`, `KAGGLE_USERNAME`, `KAGGLE_KEY`. Ключи и пароли в чат не просить и не печатать.

## Как начать
1. Подключи репозиторий (add_repo kavvvaki/smartgesta-site, доступ push), склонируй.
2. Сеть: из чата открыты только GitHub и пакетные реестры. Сайты производителей качай **в GitHub Actions**
   (пример: `.github/workflows/presskit.yml`, `presskit-apple.yml`, `render-gallery.yml`). Запуск:
   `gh api -X POST repos/kavvvaki/smartgesta-site/actions/workflows/<file>.yml/dispatches -f ref=main`
3. Postgres в чате: `service postgresql start`, БД `postgresql://atlas:atlas@localhost:5432/atlas`, схема `db/migrations/`,
   загрузка `python pipeline/run_import.py`. Если базы нет — работай с JSON-сидами (ниже), Claude A загрузит их.

## Твоя зона — весь транспорт и техника
Категории: `cars`, `trucks`, `vans`, `buses`, `motorcycles`, `mopeds-scooters`, спецтехника (`industrial`, экскаваторы, погрузчики, тракторы,
комбайны), `rail`, `aircraft`, `helicopters`, `boats-yachts`, `ships`, `marine`, `jet-skis`.
Задача по каждой модели с 2020 года: недостающие модели и марки → характеристики → официальные фото всех цветов и ракурсов → видео.
Порядок: легковые авто → мотоциклы → грузовики/фургоны/автобусы → спецтехника → остальное.

## Зона Claude A (не трогать)
Телефоны, планшеты, часы, ноутбуки, ПК, комплектующие, камеры, аудио. И **весь код сайта**: `web/prototype/v5/assets/*`, `index.html`,
`web/prototype/v5/data/*`, `tools/media/press_pack.py`, публикация артефакта.

## Куда писать (только эти пути — так мы не мешаем друг другу)
- Код сборщиков: `tools/vehicles/` (новые скрипты; общие файлы `tools/media/*` не правь — копируй и меняй у себя).
- Workflows: `.github/workflows/veh-*.yml` (только с префиксом `veh-`).
- Новые модели и характеристики: `data/seed/vehicles/<источник>_<дата>.json` в формате `manual_seed` (см. `pipeline/atlas/importers/manual_seed.py`,
  пример `data/seed/apple_2026-12-14.json`). У каждого значения — источник, URL, дата, уровень доверия. Ничего не выдумывать.
  Импортёры в `pipeline/atlas/importers/` можно добавлять новыми файлами с префиксом `veh_`.
- Фото: ветка **`presskit-vehicles`**. Формат как у ветки `presskit`: `manifest.json`
  `{ "<model_id>": {"name","brand","found":true,"page":"<страница производителя>","colors":{"<код>":{"name":"<цвет>","imgs":[{"f":"<brand>/<id>/<код>-<n>.webp","src":"<url>"}]}},"rights":"Official <Brand> image"} }`
  и сами файлы `<brand>/<id>/*.webp`. Claude A упакует их в сайт тем же `press_pack.py` (он сам отбросит обрезанные кадры и уберёт белый фон).
- Видео: ветка **`videos-vehicles`**, файл `videos.json` в формате ветки `videos` (`{"<model_id>":[{"video_id","title","channel","channel_id","published_at"}]}`),
  только официальные каналы брендов, название модели в заголовке целиком. Можно взять `tools/media/yt_channels.py` как образец (копией в `tools/vehicles/`).
- Отчёт: `docs/STATUS_VEHICLES.md` — что сделано, сколько моделей, что не получилось. Обновляй после каждой партии.

## Правила
- Перед каждым пушем: `git pull --rebase origin main`. Пуш: `git push https://github.com/kavvvaki/smartgesta-site main`. Маленькие коммиты.
- Фото: только официальные сайты/пресс-киты производителей (и Wikimedia Commons с автором). Только **в полный рост**, весь автомобиль целиком,
  без обрезки краями кадра; все цвета; ракурсы спереди, сзади, сбоку, 3/4. Не салон вместо экстерьера. Водяные знаки правообладателей не стирать.
  Перед публикацией сделай контактный лист и посмотри его глазами.
- Модели только с годом выхода ≥ 2020 и с источником года. Дубликаты (одна модель под двумя названиями) — объединять через `merged_into`, не удалять.
- Платные сервисы — нельзя без согласия владельца.
- Если сайт производителя блокирует GitHub Actions — запиши в отчёт и переходи к следующему бренду.

## Связь с Claude A
Claude A каждый час забирает ветки `presskit-vehicles` и `videos-vehicles` и сиды из `data/seed/vehicles/`, загружает в базу и публикует сайт.
Если нужно что-то поменять в коде сайта — напиши просьбу в `docs/STATUS_VEHICLES.md` в раздел «Просьбы к Claude A».
