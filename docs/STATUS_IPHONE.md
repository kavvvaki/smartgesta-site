# iPhone — состояние работ (обновляется по ходу)
Дата: 2026-12-14

## Фото
- Источники по порядку: Apple Store (все цвета), страница сравнения Apple, Apple Newsroom, страницы iphone (apple-pages),
  магазины операторов США с официальными рендерами Apple: T-Mobile (спереди/сзади/слева/справа, прозрачный PNG) и Verizon (наборы ракурсов).
- Инструменты: `tools/media/carriers.py` → `carriers/carriers.json`; `tools/media/add_carriers.py` добавляет в merged/manifest.json;
  `tools/media/press_pack2.py` режет на кадры: нейросеть ISNet убирает фон, выпуклая заливка — экран и корпус не «съедаются»,
  растушёвки/крупные планы/срезы отбрасываются, CLIP проверяет, что в кадре аппарат, дубли одного цвета убираются,
  порядок для «Поворота»: экран → угол → торец → спинка.
- SE 2-го/3-го поколения у T-Mobile: слаги apple-iphone-se и apple-iphone-se-3rd-gen.
- Best Buy: у старых моделей только сторонние продавцы (их фото не берём); новые — дубли рендеров Apple, не нужны.

## Цены
- Ежедневно (prices.yml): Apple Store и Apple Refurbished по ~36 странам + Kaspi, Technodom, Sulpak, Flipkart, MediaMarkt, Currys
  → ветка prices → `web/prototype/v5/data/prices.txt` и `rates.txt` (курсы open.er-api.com) сразу в main.
- Не работают из-за защиты от роботов: Best Buy, eBay, Back Market, DNS, Ozon, Wildberries, М.Видео, Mechta.
  Нужно от владельца: бесплатные ключи eBay Browse API и Best Buy Developer API; для Amazon — партнёрская программа (PA-API).

## Итог 14.12 (опубликовано, версия 1797255262-095d)
- 31 iPhone, 453 кадра, все цвета; каждая лента просмотрена глазами, брак убран (`tools/media/press_refilter.py SITE id:кадр,…`).
- Меньше 10 кадров: 17e — 5, Duo — 7, 16e — 8, 18 Pro Max — 8 (официальных ракурсов больше нет нигде).
- У каждого фото на сайте подпись источника (Apple Store / Verizon / T-Mobile — рендер Apple) со ссылкой.

## Дальше
- Пересборка всех 31 iPhone, проверка каждой ленты глазами, публикация сайта.
- Потом Samsung (новые → старые).
