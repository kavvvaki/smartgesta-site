"""Пакетная загрузка в БД через COPY во временные таблицы + идемпотентные upsert.

Импортёр собирает Batch (словари с естественными ключами category/brand/model/variant),
loader сам сопоставляет id. Повторный запуск того же импорта не создаёт дублей.
"""
import json
from dataclasses import dataclass, field

from .validate import check_range


@dataclass
class Batch:
    source: str
    brands: dict = field(default_factory=dict)      # slug -> {name, country, founded_year}
    models: dict = field(default_factory=dict)      # (cat, brand, model_slug) -> {name, year_start, year_end, lifecycle}
    variants: dict = field(default_factory=dict)    # (cat, brand, model_slug, variant_slug) -> {name, market, codes, release_date}
    refs: list = field(default_factory=list)        # (cat, brand, model, variant|None, external_key, url, verified)
    claims: list = field(default_factory=list)      # (cat, brand, model, variant|None, spec, value, raw, url, status, note)
    unresolved: list = field(default_factory=list)  # (reason, payload)

    def brand(self, slug, name, **kw):
        b = self.brands.setdefault(slug, {"name": name})
        for k, v in kw.items():
            if v and not b.get(k):
                b[k] = v

    def model(self, k, name, year_start=None, year_end=None, lifecycle=None):
        m = self.models.get(k)
        if m is None:
            self.models[k] = {"name": name, "year_start": year_start, "year_end": year_end, "lifecycle": lifecycle}
            return
        if len(name) < len(m["name"]):
            m["name"] = name                           # короткое имя семейства лучше длинного варианта
        if year_start and (not m["year_start"] or year_start < m["year_start"]):
            m["year_start"] = year_start
        if year_end and (not m["year_end"] or year_end > m["year_end"]):
            m["year_end"] = year_end
        m["lifecycle"] = m["lifecycle"] or lifecycle


def _copy(cur, table, cols, rows):
    with cur.copy(f"COPY {table} ({', '.join(cols)}) FROM STDIN") as cp:
        for r in rows:
            cp.write_row(r)


def load(conn, b: Batch) -> dict:
    stats = {}
    with conn.cursor() as cur:
        src_id, lic = cur.execute("SELECT id, license_code FROM source WHERE code=%s", (b.source,)).fetchone()
        trust = cur.execute("SELECT trust FROM source WHERE id=%s", (src_id,)).fetchone()[0]

        # --- марки (не перетираем то, что уже заполнено)
        cur.executemany(
            """INSERT INTO brand(slug,name,country,founded_year) VALUES (%s,%s,%s,%s)
               -- имя марки не перетираем: первым пришёл более надёжный источник
               ON CONFLICT (slug) DO UPDATE SET country=coalesce(brand.country, excluded.country),
               founded_year=coalesce(brand.founded_year, excluded.founded_year)""",
            [(s, v["name"], v.get("country"), v.get("founded_year")) for s, v in b.brands.items()])
        cur.executemany(
            "INSERT INTO brand_alias(brand_id, alias) SELECT id, %s FROM brand WHERE slug=%s ON CONFLICT DO NOTHING",
            [(_alias(v["name"]), s) for s, v in b.brands.items()])
        stats["brands"] = len(b.brands)

        # --- модели
        cur.execute("CREATE TEMP TABLE st_model(cat text, brand text, slug text, name text, ys int, ye int, lc text) ON COMMIT DROP")
        _copy(cur, "st_model", ["cat", "brand", "slug", "name", "ys", "ye", "lc"],
              [(k[0], k[1], k[2], v["name"], v["year_start"], v["year_end"], v["lifecycle"]) for k, v in b.models.items()])
        cur.execute(
            """INSERT INTO model(category_id,brand_id,slug,name,year_start,year_end,lifecycle)
               SELECT c.id, br.id, s.slug, s.name, s.ys, s.ye, s.lc FROM st_model s
               JOIN category c ON c.slug=s.cat JOIN brand br ON br.slug=s.brand
               ON CONFLICT (category_id,brand_id,slug) DO UPDATE SET
                 year_start=coalesce(least(model.year_start, excluded.year_start), model.year_start, excluded.year_start),
                 year_end=coalesce(greatest(model.year_end, excluded.year_end), model.year_end, excluded.year_end),
                 lifecycle=coalesce(model.lifecycle, excluded.lifecycle), updated_at=now()""")
        stats["models"] = len(b.models)
        cur.execute(
            """CREATE TEMP TABLE mk ON COMMIT DROP AS
               SELECT m.id, c.slug cat, br.slug brand, m.slug FROM model m
               JOIN category c ON c.id=m.category_id JOIN brand br ON br.id=m.brand_id
               JOIN (SELECT DISTINCT cat, brand, slug FROM st_model) s ON s.cat=c.slug AND s.brand=br.slug AND s.slug=m.slug""")
        cur.execute("CREATE INDEX ON mk(cat,brand,slug)")

        # --- модификации
        cur.execute("CREATE TEMP TABLE st_var(cat text, brand text, model text, slug text, name text, market text, codes text[], rd date) ON COMMIT DROP")
        _copy(cur, "st_var", ["cat", "brand", "model", "slug", "name", "market", "codes", "rd"],
              [(*k, v["name"], v.get("market"), v.get("codes"), v.get("release_date")) for k, v in b.variants.items()])
        cur.execute(
            """INSERT INTO variant(model_id,slug,name,market,model_codes,release_date)
               SELECT mk.id, s.slug, s.name, s.market, s.codes, s.rd FROM st_var s
               JOIN mk ON mk.cat=s.cat AND mk.brand=s.brand AND mk.slug=s.model
               ON CONFLICT (model_id,slug) DO UPDATE SET name=excluded.name, market=excluded.market,
                 model_codes=excluded.model_codes, release_date=excluded.release_date""")
        stats["variants"] = len(b.variants)

        # --- ссылки на источник
        cur.execute("CREATE TEMP TABLE st_ref(cat text, brand text, model text, var text, ext text, url text, ver boolean) ON COMMIT DROP")
        _copy(cur, "st_ref", ["cat", "brand", "model", "var", "ext", "url", "ver"], b.refs)
        cur.execute(
            """INSERT INTO model_source(model_id,variant_id,source_id,external_key,source_url,source_verified)
               SELECT DISTINCT ON (s.ext) mk.id, v.id, %s, s.ext, s.url, s.ver FROM st_ref s
               JOIN mk ON mk.cat=s.cat AND mk.brand=s.brand AND mk.slug=s.model
               LEFT JOIN variant v ON v.model_id=mk.id AND v.slug=s.var
               ON CONFLICT (source_id, external_key) DO UPDATE SET model_id=excluded.model_id,
                 variant_id=excluded.variant_id, source_url=excluded.source_url,
                 source_verified=excluded.source_verified, retrieved_at=now()""", (src_id,))
        stats["refs"] = len(b.refs)

        # --- утверждения (характеристики)
        specs = {(r[0], r[1]): (r[2], r[3], r[4]) for r in cur.execute(
            "SELECT c.slug, d.key, d.id, d.min_value, d.max_value FROM spec_def d JOIN category c ON c.id=d.category_id")}
        rows, rejected = [], 0
        for cat, brand, model, var, spec, value, raw, url, status, note in b.claims:
            sd = specs.get((cat, spec))
            if sd is None:
                continue
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                st, n = check_range(value, sd[1], sd[2])
                if st == "rejected":
                    rejected += 1
                    b.unresolved.append(("claim_rejected", {"cat": cat, "brand": brand, "model": model, "variant": var,
                                                            "spec": spec, "value": value, "why": n}))
                    continue
            rows.append((cat, brand, model, var, sd[0], json.dumps(value, ensure_ascii=False), raw, url, status, note))
        cur.execute("""CREATE TEMP TABLE st_claim(cat text, brand text, model text, var text, spec int, val jsonb,
                       raw text, url text, st text, note text) ON COMMIT DROP""")
        _copy(cur, "st_claim", ["cat", "brand", "model", "var", "spec", "val", "raw", "url", "st", "note"], rows)
        cur.execute(
            """INSERT INTO claim(model_id,variant_id,spec_id,value,raw_value,source_id,source_url,license_code,trust,check_status,check_note)
               SELECT DISTINCT ON (coalesce(v.id,0), mk.id, s.spec)
                      mk.id, v.id, s.spec, s.val, s.raw, %s, s.url, %s, %s, s.st, s.note FROM st_claim s
               JOIN mk ON mk.cat=s.cat AND mk.brand=s.brand AND mk.slug=s.model
               LEFT JOIN variant v ON v.model_id=mk.id AND v.slug=s.var
               ON CONFLICT (coalesce(variant_id,0), model_id, spec_id, source_id) WHERE superseded_by IS NULL
               DO UPDATE SET value=excluded.value, raw_value=excluded.raw_value, source_url=excluded.source_url,
                 check_status=excluded.check_status, check_note=excluded.check_note, retrieved_at=now()""",
            (src_id, lic, trust))
        stats["claims"] = len(rows)
        stats["claims_rejected"] = rejected

        # --- неразобранное: пересоздаём для этого источника
        cur.execute("DELETE FROM unresolved_row WHERE source_id=%s", (src_id,))
        cur.executemany("INSERT INTO unresolved_row(source_id,reason,payload) VALUES (%s,%s,%s)",
                        [(src_id, r, json.dumps(p, ensure_ascii=False, default=str)) for r, p in b.unresolved])
        stats["unresolved"] = len(b.unresolved)
        cur.execute("UPDATE source SET last_success=now(), last_error=NULL WHERE id=%s", (src_id,))
    conn.commit()
    return stats


def _alias(name):
    from .normalize import key
    return key(name)
