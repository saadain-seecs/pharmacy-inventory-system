"""Runs the 'wrong input' cases (constraint_cases.py) and a free-typed statement - always inside a transaction that is rolled back."""
import re

import mysql.connector

from .constraint_cases import CASES


def _drain(cur):
    """Read every result set so the connection is clean for the next statement (CALL returns several)."""
    try:
        cur.fetchall()
    except mysql.connector.Error:
        pass
    try:
        while cur.nextset():
            try:
                cur.fetchall()
            except mysql.connector.Error:
                pass
    except mysql.connector.Error:
        pass


def run_statements(db, statements):
    """Execute statements in one transaction and ROLL BACK at the end.
    Returns (error_or_None, index_of_failing_statement, rows_affected_of_last_ok_statement)."""
    if db.conn is None or not db.conn.is_connected():
        db.connect()
    conn = db.conn
    cur = conn.cursor(buffered=True)
    error, failed_at, affected = None, None, 0
    try:
        cur.execute("START TRANSACTION")
        max_sale = db.scalar("SELECT COALESCE(MAX(sale_id), 0) FROM sales")
        for i, sql in enumerate(statements):
            try:
                cur.execute(sql)
                affected = cur.rowcount
                _drain(cur)
            except mysql.connector.Error as err:
                error, failed_at = err, i
                break
    finally:
        try:
            conn.rollback()
            # A CALL starts its own transaction, which commits ours; if such a call wrongly SUCCEEDED, remove what it made.
            if error is None and any(s.lstrip().upper().startswith("CALL") for s in statements):
                c2 = conn.cursor()
                c2.execute("DELETE FROM sales WHERE sale_id > %s", (max_sale,))
                c2.close()
        finally:
            cur.close()
    return error, failed_at, affected


def run_case(db, case):
    group, title, statements, expect, rule = case
    error, at, affected = run_statements(db, statements)
    rejected = error is not None
    ok = rejected if expect == "reject" else not rejected
    if rejected:
        msg = f"Error {getattr(error, 'errno', '?')}: {getattr(error, 'msg', str(error))}"
        outcome = "BLOCKED" if expect == "reject" else "WRONGLY BLOCKED"
    else:
        msg = "Accepted (then rolled back)"
        outcome = "ACCEPTED" if expect == "accept" else "NOT BLOCKED"
    return dict(group=group, title=title, sql=statements, expect=expect, rule=rule, ok=ok, outcome=outcome,
                message=msg, errno=getattr(error, "errno", None), failed_at=at)


def run_all(db, cases=None):
    return [run_case(db, c) for c in (cases or CASES)]


FREE_RE = re.compile(r"^\s*(INSERT|UPDATE|DELETE)\b", re.I)


def run_free(db, sql):
    """The live 'type your own wrong input' box: a single INSERT / UPDATE / DELETE, always rolled back."""
    sql = (sql or "").strip().rstrip(";").strip()
    if not sql:
        return "Type one INSERT, UPDATE or DELETE statement first."
    if ";" in sql:
        return "Only one statement at a time, please."
    if not FREE_RE.match(sql):
        return "Only INSERT, UPDATE and DELETE are allowed here (nothing is ever saved)."
    error, _, affected = run_statements(db, [sql])
    if error is not None:
        return f"REJECTED by the database -> Error {getattr(error, 'errno', '?')}: {getattr(error, 'msg', str(error))}"
    return f"ACCEPTED - {affected} row(s) would be changed. (Rolled back: nothing was saved.)"
