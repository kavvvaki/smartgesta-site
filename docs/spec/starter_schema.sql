-- Ядро каталога (PostgreSQL). Новости, цены и соцсети добавляются миграциями на своих этапах.
CREATE TABLE category(id serial PRIMARY KEY, parent_id int REFERENCES category, slug text UNIQUE NOT NULL, name_en text NOT NULL, name_ru text);
CREATE TABLE brand(id serial PRIMARY KEY, slug text UNIQUE NOT NULL, name text NOT NULL, country text, official_url text);
CREATE TABLE brand_alias(brand_id int NOT NULL REFERENCES brand, alias text NOT NULL, PRIMARY KEY(brand_id,alias));
CREATE TABLE source(id serial PRIMARY KEY, name text NOT NULL, url text NOT NULL, kind text NOT NULL, license text, trust char(1) CHECK(trust IN('A','B','C','D','E')), check_every interval, last_success timestamptz, last_error text, active boolean DEFAULT true);
CREATE TABLE model(id bigserial PRIMARY KEY, category_id int NOT NULL REFERENCES category, brand_id int NOT NULL REFERENCES brand, slug text NOT NULL, name text NOT NULL, year_start int, year_end int,
  status text NOT NULL DEFAULT 'candidate' CHECK(status IN('candidate','review','published','merged','rejected')), merged_into bigint REFERENCES model, UNIQUE(category_id,brand_id,slug));
CREATE TABLE variant(id bigserial PRIMARY KEY, model_id bigint NOT NULL REFERENCES model, name text NOT NULL, market text, model_code text, attrs jsonb NOT NULL DEFAULT '{}');
CREATE TABLE model_relation(from_id bigint REFERENCES model, to_id bigint REFERENCES model, kind text NOT NULL, source_id int REFERENCES source, PRIMARY KEY(from_id,to_id,kind));
CREATE TABLE spec_def(id serial PRIMARY KEY, category_id int REFERENCES category, key text NOT NULL, unit text, value_type text NOT NULL, name_en text, name_ru text, UNIQUE(category_id,key));
-- claim: каждое значение имеет источник и дату; старые значения не удаляются
CREATE TABLE claim(id bigserial PRIMARY KEY, model_id bigint NOT NULL REFERENCES model, variant_id bigint REFERENCES variant, spec_id int NOT NULL REFERENCES spec_def, value jsonb NOT NULL,
  source_id int NOT NULL REFERENCES source, source_url text, retrieved_at timestamptz NOT NULL DEFAULT now(), confidence text, superseded_by bigint REFERENCES claim);
CREATE TABLE audit_log(id bigserial PRIMARY KEY, at timestamptz DEFAULT now(), actor text NOT NULL, entity text NOT NULL, entity_id bigint, old jsonb, new jsonb);
