# Модель данных

Источник истины — `db/migrations/*.sql`. Кратко:

- `category` (дерево) → `spec_def` (схема характеристик категории: тип, единица, границы, подписи EN/RU).
- `brand` (+ `brand_alias`) → `model` (семейство: категория, марка, годы, жизненный цикл, статус публикации)
  → `generation` → `variant` (модификация: рынок, коды, дата выхода).
- `claim` — значение характеристики для модели или модификации: value + raw_value + source + URL + license + trust
  + check_status (ok/suspect/conflict/rejected) + superseded_by (история).
- `model_source` — где модель встречается во внешних источниках (ключ записи, URL, флаг verified источника).
- `model_relation` — преемник, рестайлинг, региональный близнец, платформа.
- `source`, `license` — реестр источников и условий.
- `unresolved_row` — что не удалось разобрать автоматически (склеенные марки, отклонённые значения).
- `job_run`, `audit_log` — журналы.
- `model_readiness` — представление «можно ли публиковать».

Следующие миграции: news/news_source/news_model (этап 3), retailer/offer/price_observation/affiliate_* (этапы 5–6),
user/favorite/comparison/alert (этап 2+), social_account/social_post/video_project (этап 7).
