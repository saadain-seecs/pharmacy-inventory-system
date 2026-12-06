"""Audit Log: the history of every add / change / delete made in the database (table audit_log, filled by triggers)."""
import csv
from tkinter import filedialog

import customtkinter as ctk

from .. import theme as T
from ..widgets import DataTable, StatCard, button, info_dialog, search_bar
from .base import Page
from .crud_pages import C
from .stock import combo

PERIODS = {"All time": None, "Today": "CURDATE()", "Last 7 days": "DATE_SUB(NOW(), INTERVAL 7 DAY)", "Last 30 days": "DATE_SUB(NOW(), INTERVAL 30 DAY)"}
TAGS = {"DELETE": "danger", "INSERT": "ok", "SIGNUP": "ok", "UPDATE": "warn", "PRICE_CHANGE": "warn", "PASSWORD_CHANGE": "warn"}
LIMIT = 5000


class AuditLogPage(Page):
    title, subtitle = "Audit Log", "Who added, changed or deleted what, and when - recorded by database triggers"

    def __init__(self, master, app):
        super().__init__(master, app)
        self.schema.require("audit_log", ["log_id", "table_name", "record_id", "action", "old_value", "new_value", "changed_at", "changed_by"])
        button(self.actions, "Export CSV", self.export, "ghost", width=110).pack(side="right")
        cards = ctk.CTkFrame(self.body, fg_color="transparent")
        cards.pack(fill="x")
        for i in range(4):
            cards.grid_columnconfigure(i, weight=1, uniform="c")
        self.c_total = StatCard(cards, "Entries in view", "≡", T.BLUE, T.BLUE_SOFT)
        self.c_add = StatCard(cards, "Added", "+", T.GREEN, T.GREEN_SOFT)
        self.c_upd = StatCard(cards, "Changed", "✎", T.ORANGE, T.ORANGE_SOFT)
        self.c_del = StatCard(cards, "Deleted", "✖", T.RED, T.RED_SOFT)
        for i, c in enumerate((self.c_total, self.c_add, self.c_upd, self.c_del)):
            c.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 8, 0))
        bar = ctk.CTkFrame(self.body, fg_color="transparent")
        bar.pack(fill="x", pady=(12, 8))
        search_bar(bar, lambda s: self.grid_.filter(s), "Search user, record, old or new value...", 300).pack(side="left")
        self.f_table = combo(bar, ["All tables"], self.on_show, 170)
        self.f_table.pack(side="left", padx=(8, 0))
        self.f_action = combo(bar, ["All actions", "INSERT", "UPDATE", "DELETE", "PRICE_CHANGE", "SIGNUP", "PASSWORD_CHANGE"], self.on_show, 160)
        self.f_action.pack(side="left", padx=8)
        self.f_period = combo(bar, list(PERIODS), self.on_show, 130)
        self.f_period.pack(side="left")
        button(bar, "⟳ Refresh", self.on_show, "ghost", width=100).pack(side="left", padx=8)
        self.grid_ = DataTable(self.body, [C("log_id", "#", 55, "e", stretch=False), C("changed_at", "When", 165, stretch=False), C("changed_by", "Who", 130, stretch=False),
                                           C("table_name", "Table", 120, stretch=False), C("record_id", "Record ID", 80, "e", stretch=False), C("action", "Action", 120, stretch=False),
                                           C("old_value", "Before", 300), C("new_value", "After", 300)],
                               on_double=self.details, row_tag=lambda r: TAGS.get(r["action"]))
        self.grid_.pack(fill="both", expand=True)

    def on_show(self):
        where, args = [], []
        if self.f_table.get() != "All tables":
            where.append("table_name = %s"); args.append(self.f_table.get())
        if self.f_action.get() != "All actions":
            where.append("action = %s"); args.append(self.f_action.get())
        period = PERIODS[self.f_period.get()]
        if period:
            where.append(f"changed_at >= {period}")
        sql = "SELECT log_id, changed_at, changed_by, table_name, record_id, action, old_value, new_value FROM audit_log" + \
              (" WHERE " + " AND ".join(where) if where else "") + f" ORDER BY log_id DESC LIMIT {LIMIT}"
        rows = self.guard(self.db.query, sql, args)
        if rows is None:
            return
        for r in rows:
            r["changed_at"] = str(r["changed_at"])[:19]
        self.rows = rows
        self.grid_.load(rows)
        self.c_total.set(f"{len(rows):,}", f"newest {LIMIT:,} shown" if len(rows) >= LIMIT else "matching the filters")
        self.c_add.set(sum(r["action"] in ("INSERT", "SIGNUP") for r in rows), "inserts and sign-ups")
        self.c_upd.set(sum(r["action"] in ("UPDATE", "PRICE_CHANGE", "PASSWORD_CHANGE") for r in rows), "updates and price changes")
        self.c_del.set(sum(r["action"] == "DELETE" for r in rows), "deletions")
        tables = ["All tables"] + [r["table_name"] for r in self.db.query("SELECT DISTINCT table_name FROM audit_log ORDER BY table_name")]
        if list(self.f_table.cget("values")) != tables:
            keep = self.f_table.get()
            self.f_table.configure(values=tables)
            self.f_table.set(keep if keep in tables else "All tables")

    def details(self, row):
        info_dialog(self, f"Audit entry #{row['log_id']}", [
            f"When    : {row['changed_at']}", f"Who     : {row['changed_by']}", f"Table   : {row['table_name']}   (record {row['record_id']})",
            f"Action  : {row['action']}", "", "BEFORE:", f"  {row['old_value'] or '-'}", "", "AFTER:", f"  {row['new_value'] or '-'}"], 620, 380)

    def export(self):
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".csv", initialfile="audit_log.csv", filetypes=[("CSV file", "*.csv")])
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.writer(fh)
            w.writerow(["log_id", "changed_at", "changed_by", "table_name", "record_id", "action", "old_value", "new_value"])
            for r in self.grid_.view:
                w.writerow([r[k] for k in ("log_id", "changed_at", "changed_by", "table_name", "record_id", "action", "old_value", "new_value")])
        self.notify(f"Exported {len(self.grid_.view)} entries.")
