import os
import pathlib
import psycopg

ROOT = pathlib.Path(__file__).resolve().parents[2]


def connect():
    url = os.environ.get("DATABASE_URL", "postgresql://atlas:atlas@localhost:5432/atlas")
    return psycopg.connect(url)


def migrate(conn):
    """Применяет db/migrations/*.sql по порядку; применённые записываются в schema_migrations."""
    conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations(name text PRIMARY KEY, applied_at timestamptz DEFAULT now())")
    done = {r[0] for r in conn.execute("SELECT name FROM schema_migrations")}
    applied = []
    for f in sorted((ROOT / "db" / "migrations").glob("*.sql")):
        if f.name in done:
            continue
        conn.execute(f.read_text())
        conn.execute("INSERT INTO schema_migrations(name) VALUES (%s)", (f.name,))
        applied.append(f.name)
    conn.commit()
    return applied
