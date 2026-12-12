"""Импорт стартового каталога.

  python pipeline/run_import.py --vehiclesdb path/vehicles.csv --techapi path/TechAPI/data --excel path/GLOBAL.xlsx

Каждый шаг пишет job_run со статистикой. Повторный запуск безопасен (upsert).
Пути можно не указывать: по умолчанию берутся из папки .cache/ (её заполняет tools/fetch_sources.sh).
"""
import argparse
import json
import sys
import time
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from atlas.db import connect, migrate, ROOT  # noqa: E402
from atlas.seed import seed  # noqa: E402
from atlas.loader import load  # noqa: E402
from atlas.normalize import key  # noqa: E402
from atlas.importers import vehiclesdb, techapi, excel_gpt  # noqa: E402

CACHE = ROOT / ".cache"


def job(conn, name, fn):
    jid = conn.execute("INSERT INTO job_run(job) VALUES (%s) RETURNING id", (name,)).fetchone()[0]
    conn.commit()
    t = time.time()
    try:
        stats = fn()
        stats["seconds"] = round(time.time() - t, 1)
        conn.execute("UPDATE job_run SET finished_at=now(), ok=true, stats=%s WHERE id=%s", (json.dumps(stats), jid))
        conn.commit()
        print(name, stats, flush=True)
    except Exception as e:
        conn.rollback()
        conn.execute("UPDATE job_run SET finished_at=now(), ok=false, error=%s WHERE id=%s", (repr(e), jid))
        conn.commit()
        raise


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vehiclesdb", default=str(CACHE / "vehiclesdb/dist/vehicles.csv"))
    ap.add_argument("--techapi", default=str(CACHE / "techapi/data"))
    ap.add_argument("--excel", default=str(ROOT / "data/seed/GLOBAL_TECH_DATABASE_FILLED_MODELS_V2.xlsx"))
    a = ap.parse_args()
    with connect() as conn:
        migrate(conn)
        seed(conn)
        job(conn, "import:vehiclesdb", lambda: load(conn, vehiclesdb.build(a.vehiclesdb)))
        job(conn, "import:techapi", lambda: load(conn, techapi.build(a.techapi)))
        known = {(c, key(bn), key(mn)): (c, bs, ms) for c, bs, ms, bn, mn in conn.execute(
            """SELECT c.slug, b.slug, m.slug, b.name, m.name FROM model m
               JOIN brand b ON b.id=m.brand_id JOIN category c ON c.id=m.category_id""")}
        job(conn, "import:excel-gpt", lambda: load(conn, excel_gpt.build(a.excel, known)))


if __name__ == "__main__":
    main()
