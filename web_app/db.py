"""PostgreSQL access for the PharmaCare web app: one connection per request, schema introspection, friendly errors."""
import os
from contextlib import contextmanager

import psycopg2
import psycopg2.extras
from flask import g, session

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://postgres:pg@127.0.0.1/webtest")


def connect():
    return psycopg2.connect(DATABASE_URL, cursor_factory=psycopg2.extras.RealDictCursor, connect_timeout=20)


def conn():
    if "db" not in g or g.db.closed:
        g.db = connect()
    return g.db


def close(_exc=None):
    c = g.pop("db", None)
    if c is not None and not c.closed:
        try:
            c.rollback()
        finally:
            c.close()


def q(sql, args=None):
    """Read rows (list of dicts). The read transaction is ended immediately."""
    c = conn()
    try:
        with c.cursor() as cur:
            cur.execute(sql, args)
            rows = cur.fetchall() if cur.description else []
        return rows
    finally:
        c.rollback()


def one(sql, args=None):
    rows = q(sql, args)
    return rows[0] if rows else None


def scalar(sql, args=None):
    r = one(sql, args)
    return next(iter(r.values())) if r else None


@contextmanager
def tx(user=None):
    """A write transaction. The signed-in admin is passed to the database (set_config 'app.user', local to the
    transaction) so the audit triggers can record WHO did it. Commits on success, rolls back on any error."""
    c = conn()
    cur = c.cursor()
    try:
        cur.execute("SELECT set_config('app.user', %s, true)", (user if user is not None else session.get("user", ""),))
        yield cur
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        cur.close()


# ----------------------------------------------------------------------------------------- schema introspection
_cache = {}


def table_info(table):
    if table in _cache:
        return _cache[table]
    cols = q("""SELECT column_name AS name, data_type, udt_name, is_nullable = 'YES' AS nullable, column_default IS NOT NULL AS has_default, COALESCE(column_default, '') AS default_text,
                       is_identity = 'YES' AS identity, is_generated = 'ALWAYS' AS generated, character_maximum_length AS maxlen
                FROM information_schema.columns WHERE table_schema = 'public' AND table_name = %s ORDER BY ordinal_position""", (table,))
    fks = {r["col"]: (r["ref_table"], r["ref_col"]) for r in q("""
        SELECT a.attname AS col, cf.relname AS ref_table, af.attname AS ref_col
        FROM pg_constraint k JOIN pg_class c ON c.oid = k.conrelid JOIN pg_class cf ON cf.oid = k.confrelid
        JOIN pg_attribute a ON a.attrelid = k.conrelid AND a.attnum = k.conkey[1]
        JOIN pg_attribute af ON af.attrelid = k.confrelid AND af.attnum = k.confkey[1]
        WHERE k.contype = 'f' AND c.relname = %s AND array_length(k.conkey, 1) = 1""", (table,))}
    for c in cols:
        c["fk"] = fks.get(c["name"])
        c["enum"] = None
        if c["data_type"] == "USER-DEFINED":
            c["enum"] = [r["enumlabel"] for r in q("""SELECT e.enumlabel FROM pg_enum e JOIN pg_type t ON t.oid = e.enumtypid
                                                       WHERE t.typname = %s ORDER BY e.enumsortorder""", (c["udt_name"],))]
    _cache[table] = cols
    return cols


def fk_options(ref_table, ref_col):
    cols = [c["name"] for c in table_info(ref_table)]
    label = next((c for c in ("name", "category_name") if c in cols), ref_col)
    # table / column names come from the catalog, never from the user
    return q(f'SELECT "{ref_col}" AS value, "{label}" AS label FROM "{ref_table}" ORDER BY 2')


# ----------------------------------------------------------------------------------------- friendly errors
def friendly(err):
    """(message for the user, technical detail) for a psycopg2 error."""
    code = getattr(err, "pgcode", None)
    d = getattr(err, "diag", None)
    prim = (d.message_primary if d is not None and d.message_primary else str(err)).strip()
    col = getattr(d, "column_name", None) if d is not None else None
    cons = getattr(d, "constraint_name", None) if d is not None else None
    detail = prim + (f" ({d.message_detail})" if d is not None and d.message_detail else "")
    if code == "23502":
        return f"'{col or 'A required field'}' is required and cannot be empty.", detail
    if code == "23503":
        if "still referenced" in (d.message_detail or "") or "update or delete" in prim:
            return "This record is used by other records, so it cannot be deleted.", detail
        return "The related record you selected does not exist.", detail
    if code == "23505":
        return "That value already exists - it must be unique.", detail
    if code == "23514":
        return f"A value breaks a database rule ({cons or 'CHECK constraint'}).", detail
    if code in ("22P02", "22003", "22007", "22008"):
        return "One of the values has the wrong type or format.", detail
    if code == "22001":
        return "A text value is too long.", detail
    if code == "P0001":
        return prim, ""                      # a rule of the database (trigger / procedure) - its own message is the best one
    if code == "57014":
        return "The statement took too long and was stopped.", detail
    return "The database refused the request.", detail
