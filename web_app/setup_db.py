"""Creates the pharmacy database objects in ANY PostgreSQL (your laptop, Neon, Render ...).

    set DATABASE_URL=postgresql://user:password@host/dbname?sslmode=require      (Windows)
    python setup_db.py

It runs postgres/pg_01 ... pg_03 and pg_06 on the database in DATABASE_URL.  The psql-only lines
(\\connect, CREATE DATABASE ...) are skipped, because the database already exists.
WARNING: the tables are dropped and re-created, so run it on an EMPTY database or when you want a fresh start.
"""
import os
import re
import sys
from pathlib import Path

import psycopg2

SQL_DIR = Path(__file__).resolve().parent.parent / "postgres"
FILES = ["pg_01_schema.sql", "pg_02_programmability.sql", "pg_03_sample_data.sql", "pg_06_web_extras.sql"]


def clean(sql: str) -> str:
    out = []
    for line in sql.splitlines():
        t = line.strip()
        if t.startswith("\\"):                                   # psql meta commands: \connect, \set, \dt ...
            continue
        if re.match(r"(?i)^(DROP|CREATE)\s+DATABASE\b", t):
            continue
        out.append(line)
    return "\n".join(out)


def main():
    url = os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("Set DATABASE_URL first, e.g.  set DATABASE_URL=postgresql://user:pass@host/db?sslmode=require")
    conn = psycopg2.connect(url)
    conn.autocommit = True
    cur = conn.cursor()
    # start from a clean slate (all objects of the pharmacy schema)
    cur.execute("""DO $$ DECLARE r RECORD; BEGIN
        FOR r IN SELECT tablename FROM pg_tables WHERE schemaname = 'public' LOOP EXECUTE 'DROP TABLE IF EXISTS ' || quote_ident(r.tablename) || ' CASCADE'; END LOOP;
        FOR r IN SELECT matviewname FROM pg_matviews WHERE schemaname = 'public' LOOP EXECUTE 'DROP MATERIALIZED VIEW IF EXISTS ' || quote_ident(r.matviewname) || ' CASCADE'; END LOOP;
        FOR r IN SELECT typname FROM pg_type t JOIN pg_namespace n ON n.oid = t.typnamespace WHERE n.nspname = 'public' AND t.typtype = 'e' LOOP EXECUTE 'DROP TYPE IF EXISTS ' || quote_ident(r.typname) || ' CASCADE'; END LOOP;
        FOR r IN SELECT p.oid::regprocedure AS sig FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace WHERE n.nspname = 'public' LOOP EXECUTE 'DROP ROUTINE IF EXISTS ' || r.sig || ' CASCADE'; END LOOP;
    END $$;""")
    for name in FILES:
        print("running", name, "...", flush=True)
        cur.execute(clean((SQL_DIR / name).read_text(encoding="utf-8")))
    cur.execute("SELECT (SELECT COUNT(*) FROM products), (SELECT COUNT(*) FROM sales), (SELECT COUNT(*) FROM audit_log)")
    p, s, a = cur.fetchone()
    print(f"Done. products={p}, sales={s}, audit_log={a} (sample data is not logged, so audit_log starts at 0).")
    conn.close()


if __name__ == "__main__":
    main()
