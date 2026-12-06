"""Constraint Tester: feeds WRONG data to the database on purpose and shows how it defends itself."""
import customtkinter as ctk

from .. import theme as T
from ..constraint_cases import CASES
from ..constraint_runner import run_case, run_free
from ..widgets import DataTable, StatCard, button, info_dialog, search_bar
from .base import Page
from .crud_pages import C
from .stock import combo


class ConstraintTesterPage(Page):
    title, subtitle = "Constraint Tester", "Try wrong inputs on purpose - the database must refuse every one of them. Nothing is ever saved."

    def __init__(self, master, app):
        super().__init__(master, app)
        self.results = {}
        button(self.actions, "▶  Run all tests", self.run_all, "primary", width=150).pack(side="right")
        button(self.actions, "Run selected", self.run_selected, "ghost", width=120).pack(side="right", padx=8)
        cards = ctk.CTkFrame(self.body, fg_color="transparent")
        cards.pack(fill="x")
        for i in range(3):
            cards.grid_columnconfigure(i, weight=1, uniform="c")
        self.c_total = StatCard(cards, "Tests available", "≡", T.BLUE, T.BLUE_SOFT)
        self.c_pass = StatCard(cards, "Behaved correctly", "✔", T.GREEN, T.GREEN_SOFT)
        self.c_fail = StatCard(cards, "Problems", "!", T.RED, T.RED_SOFT)
        for i, c in enumerate((self.c_total, self.c_pass, self.c_fail)):
            c.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 8, 0))
        self.c_total.set(len(CASES), "wrong inputs + valid controls")
        self.c_pass.set("-", "press Run all tests")
        self.c_fail.set("-", "")
        bar = ctk.CTkFrame(self.body, fg_color="transparent")
        bar.pack(fill="x", pady=(12, 8))
        search_bar(bar, lambda s: self.grid_.filter(s), "Search the tests...", 280).pack(side="left")
        groups = ["All rules"] + list(dict.fromkeys(c[0] for c in CASES))
        self.f_group = combo(bar, groups, self.show_rows, 190)
        self.f_group.pack(side="left", padx=8)
        ctk.CTkLabel(bar, text="Double-click a row to see the SQL and the full database answer.", font=T.font(11), text_color=T.MUTED).pack(side="left", padx=8)
        self.grid_ = DataTable(self.body, [C("n", "#", 45, "e", stretch=False), C("group", "Rule type", 120, stretch=False), C("title", "Wrong input tried", 330),
                                           C("result", "Result", 120, stretch=False), C("message", "What the database answered", 430)],
                               on_double=self.details, row_tag=lambda r: {"BLOCKED": "ok", "ACCEPTED": "ok", "NOT BLOCKED": "danger", "WRONGLY BLOCKED": "danger"}.get(r["_outcome"]), height=9)
        self.grid_.pack(fill="both", expand=True)
        free = ctk.CTkFrame(self.body, fg_color=T.CARD, corner_radius=12, border_width=1, border_color=T.BORDER)
        free.pack(fill="x", pady=(10, 0))
        ctk.CTkLabel(free, text="Try your own wrong input (one INSERT / UPDATE / DELETE - it is always rolled back)", font=T.font(12, "bold"), text_color=T.NAVY, anchor="w").pack(fill="x", padx=14, pady=(10, 4))
        row = ctk.CTkFrame(free, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=(0, 6))
        self.sql = ctk.CTkEntry(row, height=38, corner_radius=8, border_color=T.BORDER, fg_color="#F8FAFC", font=ctk.CTkFont(family="Courier New", size=12),
                                placeholder_text="INSERT INTO products (name, category_id, unit_price) VALUES ('Test', 1, -5)")
        self.sql.pack(side="left", fill="x", expand=True)
        self.sql.bind("<Return>", lambda e: self.run_free())
        button(row, "Try it", self.run_free, "navy", width=90).pack(side="left", padx=(8, 0))
        self.free_out = ctk.CTkLabel(free, text="", font=T.font(12, "bold"), text_color=T.MUTED, anchor="w", justify="left", wraplength=1000)
        self.free_out.pack(fill="x", padx=14, pady=(0, 10))
        self.show_rows()

    # ------------------------------------------------------------------ table
    def show_rows(self):
        g = self.f_group.get()
        rows = []
        for i, case in enumerate(CASES):
            if g != "All rules" and case[0] != g:
                continue
            r = self.results.get(i)
            rows.append(dict(n=i + 1, idx=i, group=case[0], title=case[1], result=("✔ " + r["outcome"].title() if r["ok"] else "✘ " + r["outcome"].title()) if r else "not run",
                             message=r["message"] if r else "", _outcome=r["outcome"] if r else None))
        self.grid_.load(rows)

    def summary(self):
        done = list(self.results.values())
        good = sum(r["ok"] for r in done)
        self.c_pass.set(good, f"of {len(done)} tests run")
        self.c_fail.set(len(done) - good, "a rule did not work!" if len(done) - good else "none - all rules hold")

    def _run(self, indexes):
        for i in indexes:
            self.results[i] = run_case(self.db, CASES[i])
            if i % 5 == 0:
                self.update_idletasks()
        self.show_rows()
        self.summary()
        self.notify("All changes were rolled back - your data is untouched.")

    def run_all(self):
        self.guard(self._run, range(len(CASES)))

    def run_selected(self):
        row = self.grid_.selected()
        if not row:
            return self.notify("Select a test first.", "warn")
        self.guard(self._run, [row["idx"]])

    def details(self, row):
        case, res = CASES[row["idx"]], self.results.get(row["idx"])
        lines = [f"Rule type : {case[0]}", f"Rule      : {case[4]}", f"Expected  : {'the database must REFUSE this' if case[3] == 'reject' else 'valid data - must be accepted'}", "", "SQL tried:"]
        lines += [f"  {s};" for s in case[2]] + [""]
        lines += ["Database answer:", f"  {res['message']}", "", "Verdict: " + ("correct behaviour" if res["ok"] else "PROBLEM")] if res else ["Not run yet - press 'Run selected'."]
        info_dialog(self, f"Test {row['n']}: {row['title']}", lines, 760, 430)

    def run_free(self):
        out = self.guard(run_free, self.db, self.sql.get())
        if out:
            self.free_out.configure(text=out, text_color=T.RED if out.startswith("REJECTED") or "Only" in out or "Type" in out else T.GREEN_DARK)
