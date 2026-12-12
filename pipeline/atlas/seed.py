"""Загружает справочники из config.py. Идемпотентно: повторный запуск обновляет, а не дублирует."""
from . import config
from .db import connect, migrate


def seed(conn):
    with conn.cursor() as cur:
        cur.executemany(
            """INSERT INTO license(code,name,commercial_ok,share_alike,attribution,api_resale_ok) VALUES (%s,%s,%s,%s,%s,%s)
               ON CONFLICT (code) DO UPDATE SET name=excluded.name, commercial_ok=excluded.commercial_ok,
               share_alike=excluded.share_alike, attribution=excluded.attribution, api_resale_ok=excluded.api_resale_ok""",
            config.LICENSES)
        cur.executemany(
            """INSERT INTO source(code,name,url,kind,license_code,trust,notes) VALUES (%s,%s,%s,%s,%s,%s,%s)
               ON CONFLICT (code) DO UPDATE SET name=excluded.name, url=excluded.url, kind=excluded.kind,
               license_code=excluded.license_code, trust=excluded.trust, notes=excluded.notes""",
            config.SOURCES)
        for i, (slug, parent, en, ru, seg) in enumerate(config.CATEGORIES):
            cur.execute(
                """INSERT INTO category(slug,parent_id,name_en,name_ru,url_segment,sort)
                   VALUES (%s,(SELECT id FROM category WHERE slug=%s),%s,%s,%s,%s)
                   ON CONFLICT (slug) DO UPDATE SET parent_id=excluded.parent_id, name_en=excluded.name_en,
                   name_ru=excluded.name_ru, url_segment=excluded.url_segment, sort=excluded.sort""",
                (slug, parent, en, ru, seg, i))
        cur.executemany(
            """INSERT INTO spec_def(category_id,key,value_type,unit,min_value,max_value,name_en,name_ru,grp,is_key)
               VALUES ((SELECT id FROM category WHERE slug=%s),%s,%s,%s,%s,%s,%s,%s,%s,%s)
               ON CONFLICT (category_id,key) DO UPDATE SET value_type=excluded.value_type, unit=excluded.unit,
               min_value=excluded.min_value, max_value=excluded.max_value, name_en=excluded.name_en,
               name_ru=excluded.name_ru, grp=excluded.grp, is_key=excluded.is_key""",
            config.SPEC_DEFS)
    conn.commit()


if __name__ == "__main__":
    with connect() as c:
        print("migrations:", migrate(c))
        seed(c)
        print("seed ok")
