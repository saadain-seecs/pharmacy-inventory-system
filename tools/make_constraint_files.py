#!/usr/bin/env python3
"""Builds mysql/09_wrong_inputs_demo.sql and docs/WRONG_INPUTS_CHEATSHEET.md from gui_app/app/constraint_cases.py.
The cheat sheet contains the REAL error messages: they are collected by running every case against the live database."""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "gui_app"))
os.environ.setdefault("PHARMACY_SOCKET", "/run/mysqld/mysqld.sock")
os.environ.setdefault("PHARMACY_USER", "root"); os.environ.setdefault("PHARMACY_PASSWORD", "")
from app.config import load_config
from app.constraint_cases import CASES
from app.constraint_runner import run_all
from app.database import Database

# ---------------------------------------------------------------- SQL demo
out = ["""-- =====================================================================
--  File 9 : WRONG-INPUT DEMO - proves the database rejects bad data (Weeks 3-5, 11-14)
--  Every test is wrapped in START TRANSACTION ... ROLLBACK, so nothing is ever saved.
--  HOW TO RUN in MySQL Workbench:
--    1. Query menu -> UNTICK "Stop Script Execution on Errors" (errors are expected!)
--    2. Run the whole file (lightning bolt).  Read the Output panel: every test except the last 3
--       must end with a red error line - that error IS the proof that the constraint works.
--    3. The last 3 tests are VALID inputs (controls) and must succeed.
-- =====================================================================
USE pharmacy_db;
SET @s = NULL;
"""]
for i, (group, title, stmts, expect, rule) in enumerate(CASES, 1):
    verdict = "EXPECTED ERROR" if expect == "reject" else "MUST SUCCEED"
    out.append(f"\n-- ---- Test {i}: [{group}] {title}\n-- Rule: {rule}")
    out.append(f"SELECT 'Test {i} [{group}] {title.replace(chr(39), '')}  ->  {verdict}' AS test;")
    out.append("START TRANSACTION;")
    out += [s + ";" for s in stmts]
    out.append("ROLLBACK;")
out.append("\nSELECT 'Finished - nothing was changed. Row counts:' AS note;\nSELECT (SELECT COUNT(*) FROM products) AS products, (SELECT COUNT(*) FROM sales) AS sales, (SELECT COUNT(*) FROM stock_batches) AS batches;")
(ROOT / "mysql" / "09_wrong_inputs_demo.sql").write_text("\n".join(out) + "\n", encoding="utf-8")

# ---------------------------------------------------------------- cheat sheet (real messages)
db = Database(load_config()); db.connect()
res = run_all(db)
bad = [r for r in res if not r["ok"]]
lines = ["# Wrong-input cheat sheet (for the viva)", "",
         f"{len(res)} tests, **{len(res) - len(bad)} behaved correctly** - run on the real database, every change rolled back.", "",
         "Show it live: open **Constraint Tester** in the app and press *Run all tests*, or run `mysql/09_wrong_inputs_demo.sql` in Workbench.", ""]
group = None
for i, r in enumerate(res, 1):
    if r["group"] != group:
        group = r["group"]
        lines += ["", f"## {group}", "", "| # | Wrong input | SQL | What the database answers |", "|---|---|---|---|"]
    sql = "<br>".join(f"`{s}`".replace("|", "\\|") for s in r["sql"])
    lines.append(f"| {i} | {r['title']} | {sql} | {r['message'].replace('|', '/')} |")
lines += ["", "## How to explain it in two sentences", "",
          "The rules live **inside the database** (CHECK, NOT NULL, UNIQUE, PRIMARY/FOREIGN KEY, ENUM, triggers, transactions), so no program - the GUI, the Python menu, or a hand-typed SQL statement - can store bad data.",
          "The application only translates the database's error into a friendly message."]
(ROOT / "docs" / "WRONG_INPUTS_CHEATSHEET.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("tests", len(res), "bad", len(bad))
