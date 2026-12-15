# Google Pixel — состояние (16.12.2026, Claude B)

- Каталог: **28 телефонов Pixel с 2020 года** (`data/seed/google_models.json`). Добавлены Pixel 11 и Pixel 11 Pro Fold (Made by Google, 12.08.2026,
  в продаже с 20.08.2026), имена исправлены (4a 5G, 8a, 9a), дубли Pixel Fold / 9 Pro Fold убраны из «Планшетов» (`tools/site/google_catalog_fix.py`,
  журнал `data/seed/google_catalog_overrides.json`).
- Фото: архив владельца `фотки_гугл.zip`, все 28 моделей, без изменений кадров. Перепутанные папки исправлены: Pixel 5 (2 снимка из 5a),
  Pixel 8a (4 снимка из 8 Pro), Pixel 6 Pro (2 снимка из Pixel 6, белый цвет есть только у 6 Pro), Pixel 9 Pro (1 из Pixel 9). Убран снимок с экраном iodé.
  Фон убран BiRefNet у 4 снимков (Pixel 7 ×3, групповой Pixel 9 Pro). Журнал: `data/seed/google_owner_photos_sort.json`.
- 3D: присланные GLB — приблизительные «коробки» (сам архив пишет, что это не настоящие модели), не поставлены.
  С Sketchfab (CC BY, автор указан): Pixel 7 Pro, Pixel 6 Pro, Pixel 6a (`data/seed/google_3d_sketchfab.json`). Для остальных подходящих свободных моделей нет.
- Видео: официальные каналы Made by Google, Google, Google India/Japan/Australia/Canada/Deutschland — у всех 28 (`data/seed/yt_google.json`).
- Характеристики: у всех ≥ 9; новые — из Википедии (`data/seed/google_wiki_specs_2026-12-16.json`).
- Файлов сайта 502 из 512 — дальше медиа только через ассеты артефакта.
