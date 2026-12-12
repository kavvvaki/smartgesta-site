-- 0001_core.sql — ядро каталога TECH ATLAS (рабочее имя).
-- Принцип: каждое значение характеристики = отдельное утверждение (claim) с источником, лицензией и датой.
-- Старые значения не удаляются, а помечаются superseded_by. Новости, цены и соцсети — следующими миграциями.

CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS unaccent;

-- ---------- справочники ----------
CREATE TABLE category (
  id          serial PRIMARY KEY,
  parent_id   int REFERENCES category,
  slug        text UNIQUE NOT NULL,           -- 'phones', 'cars'
  name_en     text NOT NULL,
  name_ru     text,
  url_segment text NOT NULL,                  -- сегмент URL: /en/phones/...
  sort        int NOT NULL DEFAULT 100
);

CREATE TABLE license (
  code          text PRIMARY KEY,             -- 'CC-BY-4.0', 'CC-BY-SA-4.0', 'CC0', 'US-PD', 'UNVERIFIED'
  name          text NOT NULL,
  commercial_ok boolean NOT NULL,
  share_alike   boolean NOT NULL DEFAULT false,
  attribution   text,                         -- текст атрибуции, если обязателен
  api_resale_ok boolean NOT NULL DEFAULT false -- можно ли отдавать в платном B2B API
);

-- Источник = набор данных или канал (VehiclesDB, TechAPI, сайт производителя, RSS...)
CREATE TABLE source (
  id            serial PRIMARY KEY,
  code          text UNIQUE NOT NULL,         -- 'vehiclesdb', 'techapi', 'excel-gpt'
  name          text NOT NULL,
  url           text NOT NULL,
  kind          text NOT NULL CHECK (kind IN ('dataset','official_site','newsroom','rss','api','registry','social','media','manual','ai_hint')),
  license_code  text NOT NULL REFERENCES license,
  trust         char(1) NOT NULL CHECK (trust IN ('A','B','C','D','E')),
  check_every   interval,
  last_success  timestamptz,
  last_error    text,
  active        boolean NOT NULL DEFAULT true,
  notes         text
);

-- ---------- марки ----------
CREATE TABLE brand (
  id           serial PRIMARY KEY,
  slug         text UNIQUE NOT NULL,
  name         text NOT NULL,
  country      text,
  founded_year int,
  official_url text,
  parent_id    int REFERENCES brand,          -- Lexus -> Toyota
  wikidata_id  text UNIQUE
);
CREATE TABLE brand_alias (
  brand_id int NOT NULL REFERENCES brand ON DELETE CASCADE,
  alias    text NOT NULL,                     -- нормализованное написание
  PRIMARY KEY (alias, brand_id)
);

-- ---------- модели ----------
-- model = семейство/модель (iPhone 15 Pro, Toyota Camry). Поколения и рынки — ниже.
CREATE TABLE model (
  id           bigserial PRIMARY KEY,
  category_id  int NOT NULL REFERENCES category,
  brand_id     int NOT NULL REFERENCES brand,
  slug         text NOT NULL,
  name         text NOT NULL,
  series       text,                          -- Galaxy S, ThinkPad X
  year_start   int CHECK (year_start BETWEEN 1800 AND 2100),
  year_end     int CHECK (year_end BETWEEN 1800 AND 2100),
  lifecycle    text CHECK (lifecycle IN ('rumored','announced','on_sale','discontinued','concept','prototype')),
  status       text NOT NULL DEFAULT 'candidate'
               CHECK (status IN ('candidate','review','published','merged','rejected')),
  merged_into  bigint REFERENCES model,
  wikidata_id  text,
  created_at   timestamptz NOT NULL DEFAULT now(),
  updated_at   timestamptz NOT NULL DEFAULT now(),
  UNIQUE (category_id, brand_id, slug)
);
CREATE INDEX model_name_trgm ON model USING gin (name gin_trgm_ops);
CREATE INDEX model_status ON model (status);

CREATE TABLE generation (
  id         bigserial PRIMARY KEY,
  model_id   bigint NOT NULL REFERENCES model ON DELETE CASCADE,
  name       text NOT NULL,                   -- 'XV70', '3rd gen'
  year_start int, year_end int,
  UNIQUE (model_id, name)
);

-- variant = конкретная модификация: память, двигатель, регион, комплектация, SKU
CREATE TABLE variant (
  id            bigserial PRIMARY KEY,
  model_id      bigint NOT NULL REFERENCES model ON DELETE CASCADE,
  generation_id bigint REFERENCES generation,
  slug          text NOT NULL,
  name          text NOT NULL,
  market        text,                         -- 'global','eu','cn','us'...
  model_codes   text[],                       -- SM-S928B, A3106...
  release_date  date,
  UNIQUE (model_id, slug)
);

-- Где модель встречается во внешних источниках (для дедупликации и provenance, даже без характеристик)
CREATE TABLE model_source (
  model_id     bigint NOT NULL REFERENCES model ON DELETE CASCADE,
  variant_id   bigint REFERENCES variant ON DELETE CASCADE,
  source_id    int NOT NULL REFERENCES source,
  external_key text NOT NULL,                 -- ключ записи в источнике
  source_url   text,
  source_verified boolean,                    -- флаг «проверено» самого источника (мы ему не доверяем слепо)
  retrieved_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (source_id, external_key)
);
CREATE INDEX model_source_model ON model_source (model_id);

CREATE TABLE model_relation (
  from_id   bigint NOT NULL REFERENCES model,
  to_id     bigint NOT NULL REFERENCES model,
  kind      text NOT NULL CHECK (kind IN ('successor','facelift','regional_twin','platform_sibling','rebadge')),
  source_id int REFERENCES source,
  PRIMARY KEY (from_id, to_id, kind)
);

-- ---------- характеристики ----------
CREATE TABLE spec_def (
  id          serial PRIMARY KEY,
  category_id int REFERENCES category,        -- NULL = общая для всех
  key         text NOT NULL,                  -- 'battery_mah'
  value_type  text NOT NULL CHECK (value_type IN ('number','integer','text','bool','date','list')),
  unit        text,                           -- 'mAh','g','GB','W','GHz'
  min_value   numeric, max_value numeric,     -- жёсткие границы валидатора
  name_en     text NOT NULL, name_ru text,
  grp         text,                           -- группа на странице: 'display','battery'
  is_key      boolean NOT NULL DEFAULT false, -- показывать в шапке
  UNIQUE (category_id, key)
);

CREATE TABLE claim (
  id            bigserial PRIMARY KEY,
  model_id      bigint NOT NULL REFERENCES model ON DELETE CASCADE,
  variant_id    bigint REFERENCES variant ON DELETE CASCADE,
  spec_id       int NOT NULL REFERENCES spec_def,
  value         jsonb NOT NULL,               -- нормализованное значение
  raw_value     text,                         -- как было в источнике
  source_id     int NOT NULL REFERENCES source,
  source_url    text,
  license_code  text NOT NULL REFERENCES license,
  retrieved_at  timestamptz NOT NULL DEFAULT now(),
  trust         char(1) NOT NULL CHECK (trust IN ('A','B','C','D','E')),
  check_status  text NOT NULL DEFAULT 'ok' CHECK (check_status IN ('ok','suspect','conflict','rejected')),
  check_note    text,
  superseded_by bigint REFERENCES claim
);
CREATE INDEX claim_model ON claim (model_id);
CREATE INDEX claim_variant ON claim (variant_id);
CREATE UNIQUE INDEX claim_dedup ON claim (coalesce(variant_id,0), model_id, spec_id, source_id) WHERE superseded_by IS NULL;

-- ---------- неразобранное ----------
CREATE TABLE unresolved_row (
  id        bigserial PRIMARY KEY,
  source_id int NOT NULL REFERENCES source,
  reason    text NOT NULL,                    -- 'mixed_brands', 'unknown_category'...
  payload   jsonb NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

-- ---------- служебное ----------
CREATE TABLE job_run (
  id          bigserial PRIMARY KEY,
  job         text NOT NULL,
  started_at  timestamptz NOT NULL DEFAULT now(),
  finished_at timestamptz,
  ok          boolean,
  stats       jsonb,
  error       text
);

CREATE TABLE audit_log (
  id        bigserial PRIMARY KEY,
  at        timestamptz NOT NULL DEFAULT now(),
  actor     text NOT NULL,                    -- 'importer:techapi', 'admin:<id>'
  action    text NOT NULL,
  entity    text NOT NULL,
  entity_id bigint,
  old       jsonb,
  new       jsonb
);

-- ---------- порог публикации ----------
-- Модель годится к публикации: есть год или статус, ≥5 характеристик с источником (status ok), нет конфликтов.
CREATE VIEW model_readiness AS
SELECT m.id, m.category_id, m.brand_id, m.name, m.status,
       (m.year_start IS NOT NULL OR m.lifecycle IS NOT NULL) AS has_year_or_status,
       count(DISTINCT c.spec_id) FILTER (WHERE c.check_status = 'ok' AND c.superseded_by IS NULL) AS ok_specs,
       count(*) FILTER (WHERE c.check_status IN ('suspect','conflict') AND c.superseded_by IS NULL) AS open_issues,
       (m.year_start IS NOT NULL OR m.lifecycle IS NOT NULL)
         AND count(DISTINCT c.spec_id) FILTER (WHERE c.check_status = 'ok' AND c.superseded_by IS NULL) >= 5
         AND count(*) FILTER (WHERE c.check_status IN ('suspect','conflict') AND c.superseded_by IS NULL) = 0 AS publishable
FROM model m LEFT JOIN claim c ON c.model_id = m.id
WHERE m.status NOT IN ('merged','rejected')
GROUP BY m.id;
