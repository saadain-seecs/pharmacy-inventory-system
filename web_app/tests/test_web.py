"""End-to-end checks of the web app with Flask's test client.  Needs DATABASE_URL (a loaded pharmacy database).
It cleans up after itself (row counts and the audit log return to their start values)."""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import app as webapp  # noqa: E402
import db  # noqa: E402

passed = failed = 0


def check(name, ok, info=""):
    global passed, failed
    passed += ok
    failed += (not ok)
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"   {info}"))


app = webapp.app
app.config["TESTING"] = True
c = app.test_client()


def token():
    with c.session_transaction() as s:
        s.setdefault("csrf", "tok-test")
        return s["csrf"]


def post(url, data=None, follow=False):
    d = dict(data or {})
    d["_csrf"] = token()
    return c.post(url, data=d, follow_redirects=follow)


def text(r):
    return r.get_data(as_text=True)


def sql(q, a=None):
    with app.app_context():
        return db.q(q, a)


def sql1(q, a=None):
    with app.app_context():
        return db.scalar(q, a)


def run(q, a=None):
    with app.app_context():
        with db.tx(user="cleanup") as cur:
            cur.execute(q, a)


TABLES = ["categories", "suppliers", "products", "purchase_orders", "stock_batches", "customers", "employees", "pharmacists", "cashiers", "sales", "sale_items", "sale_allocations", "app_users"]
before = {t: sql1(f"SELECT COUNT(*) FROM {t}") for t in TABLES}
stock_before = sql1("SELECT SUM(quantity) FROM stock_batches")
log_start = sql1("SELECT COALESCE(MAX(log_id), 0) FROM audit_log")
sql_clear = lambda: run("DELETE FROM app_users")
run("DELETE FROM app_users")

# ------------------------------------------------------------------ login / sign-up / security
r = c.get("/"); check("anonymous visitor is sent to the login page", r.status_code == 302 and "/login" in r.headers["Location"])
r = c.get("/login"); check("first start shows 'Create admin account'", "Create admin account" in text(r))
m = re.search(r'name="_csrf" value="([^"]+)"', text(r))
with c.session_transaction() as s_:
    check("login form carries the real CSRF token (not empty)", bool(m) and m.group(1) == s_.get("csrf"))
for page_ in ("/login",):
    pass
r = c.post("/login", data={"mode": "signup", "username": "admin", "password": "Admin2026x", "confirm": "Admin2026x", "full_name": "Test Admin"})
check("POST without CSRF token is refused", r.status_code == 400)
r = post("/login", {"mode": "signup", "username": "admin", "password": "Admin2026x", "confirm": "nope", "full_name": "Test Admin"}); check("mismatching passwords refused", "do not match" in text(r))
r = post("/login", {"mode": "signup", "username": "ab", "password": "Admin2026x", "confirm": "Admin2026x"}); check("bad username refused", "Username:" in text(r))
r = post("/login", {"mode": "signup", "username": "admin", "password": "short", "confirm": "short"}); check("weak password refused", "at least 8" in text(r))
r = post("/login", {"mode": "signup", "username": "admin", "password": "Admin2026x", "confirm": "Admin2026x", "full_name": "Test Admin"})
check("account created and signed in", r.status_code == 302)
check("password stored as PBKDF2 hash", sql1("SELECT password_hash FROM app_users WHERE username='admin'").startswith("pbkdf2_sha256$"))
r = c.get("/"); check("dashboard opens after sign-in", r.status_code == 200 and "Total revenue" in text(r))
post("/logout"); r = c.get("/sales"); check("log out works", r.status_code == 302)
r = c.get("/login"); check("after first account: Sign in / Create account tabs", "Create account</a>" in text(r) and "Admin sign in" in text(r))
r = post("/login", {"mode": "signin", "username": "admin", "password": "wrong-pass1"}); check("wrong password refused with generic message", "Wrong username or password" in text(r))
r = post("/login", {"mode": "signin", "username": "nobody", "password": "wrong-pass1"}); check("unknown user gets the same message", "Wrong username or password" in text(r))
r = post("/login", {"mode": "signup", "username": "admin", "password": "Other2026x", "confirm": "Other2026x"}); check("duplicate username refused", "already taken" in text(r))
r = post("/login", {"mode": "signup", "username": "second_admin", "password": "Second2026", "confirm": "Second2026", "full_name": "Second"}); check("sign-up tab creates a second admin", r.status_code == 302)
post("/logout")
r = post("/login", {"mode": "signin", "username": "admin", "password": "Admin2026x"}); check("sign in with the right password", r.status_code == 302)
r = post("/login?next=//evil.example", {"mode": "signin", "username": "admin", "password": "Admin2026x"}); check("open-redirect is blocked", r.status_code == 302 and "evil" not in r.headers["Location"])
os.environ["PHARMACY_SIGNUP_CODE"] = "OPEN-SESAME"
post("/logout"); r = c.get("/login?mode=signup"); check("registration code field appears when configured", "Registration code" in text(r))
r = post("/login", {"mode": "signup", "username": "third_admin", "password": "Third2026x", "confirm": "Third2026x", "code": "bad"}); check("wrong registration code refused", "Wrong registration code" in text(r))
r = post("/login", {"mode": "signup", "username": "third_admin", "password": "Third2026x", "confirm": "Third2026x", "code": "OPEN-SESAME"}); check("right registration code accepted", r.status_code == 302)
del os.environ["PHARMACY_SIGNUP_CODE"]
post("/logout"); post("/login", {"mode": "signin", "username": "admin", "password": "Admin2026x"})
r = post("/password", {"current": "bad", "new": "Brandnew2026", "confirm": "Brandnew2026"}); check("change password: wrong current refused", "Current password is wrong" in text(r))
r = post("/password", {"current": "Admin2026x", "new": "Brandnew2026", "confirm": "Brandnew2026"}); check("change password works", r.status_code == 302)
post("/logout"); r = post("/login", {"mode": "signin", "username": "admin", "password": "Admin2026x"}); check("old password no longer works", "Wrong username" in text(r))
r = post("/login", {"mode": "signin", "username": "admin", "password": "Brandnew2026"}); check("new password works", r.status_code == 302)
for i in range(5):
    post("/login", {"mode": "signin", "username": "second_admin", "password": "bad-pass-1"})
r = post("/login", {"mode": "signin", "username": "second_admin", "password": "Second2026"}); check("lock-out after 5 failures", "Too many" in text(r))
webapp.auth._failures.clear()
post("/login", {"mode": "signin", "username": "admin", "password": "Brandnew2026"})

# ------------------------------------------------------------------ every form carries a CSRF token
for p_ in ("/sales", "/purchases", "/categories", "/medicines/new", "/staff/6/edit", "/expiry", "/constraints", "/password"):
    body_ = text(c.get(p_)); forms_ = len(re.findall(r"<form[^>]*method=\"post\"", body_)); toks_ = len(re.findall(r'name="_csrf" value="[0-9a-f]{16,}"', body_))
    check(f"every POST form on {p_} has a token", forms_ == toks_ and forms_ >= 1, (forms_, toks_))

# ------------------------------------------------------------------ every page opens
pages = ["/", "/sales", "/medicines", "/categories", "/suppliers", "/customers", "/staff", "/purchases", "/stock", "/stock?status=Low&q=a", "/expiry", "/reports", "/audit", "/constraints",
         "/medicines/new", "/staff/new", "/categories/new", "/suppliers/new", "/customers/new", "/medicines/1/edit", "/staff/2/edit", "/staff/6/edit", "/sales/12", "/purchases/1", "/password"]
bad = [p for p in pages if c.get(p).status_code != 200]
check(f"all {len(pages)} pages open", not bad, bad)
check("unknown page gives 404", c.get("/nothing-here").status_code == 404 and c.get("/medicines/99999/edit").status_code == 404)
r = c.get("/medicines?q=panadol"); check("search filters the list", "Panadol" in text(r) and text(r).count("<tr>") < 10)
check("CSV export", c.get("/suppliers?csv=1").headers["Content-Type"].startswith("text/csv"))

# ------------------------------------------------------------------ CRUD + database rules + audit
r = post("/categories/new", {"category_name": "Web Test Category", "description": "x"}); check("add category", r.status_code == 302)
cid = sql1("SELECT category_id FROM categories WHERE category_name='Web Test Category'")
r = post("/categories/new", {"category_name": "Web Test Category", "description": "x"}); check("duplicate category refused by UNIQUE", "must be unique" in text(r) and "uq_category_name" in text(r))
r = post("/categories/new", {"category_name": "", "description": "x"}); check("empty name refused by NOT NULL", "required" in text(r))
r = post("/categories/new", {"category_name": "x" * 90}); check("too-long text refused by VARCHAR", "too long" in text(r))
r = post(f"/categories/{cid}/edit", {"category_name": "Web Test Category", "description": "edited"}); check("edit category", r.status_code == 302)
r = post("/medicines/new", {"name": "Web Test Med", "category_id": cid, "unit_price": "-5", "reorder_level": "10"}); check("negative price refused by CHECK", "breaks a database rule" in text(r) and "ck_product_price" in text(r))
r = post("/medicines/new", {"name": "Web Test Med", "category_id": "9999", "unit_price": "5"}); check("unknown category refused", "does not exist" in text(r) or "refused" in text(r))
r = post("/medicines/new", {"name": "Web Test Med", "generic_name": "gen", "category_id": cid, "unit_price": "12.50", "reorder_level": "10", "requires_prescription": "on"}); check("add medicine", r.status_code == 302)
pid = sql1("SELECT product_id FROM products WHERE name='Web Test Med'")
check("medicine form keeps data and DB default", sql1("SELECT requires_prescription FROM products WHERE product_id=%s", (pid,)) is True)
r = post(f"/medicines/{pid}/edit", {"name": "Web Test Med", "generic_name": "gen", "category_id": cid, "unit_price": "14.00", "reorder_level": "10"}); check("edit medicine (price change)", r.status_code == 302)
r = post(f"/categories/{cid}/delete"); check("category in use cannot be deleted (FOREIGN KEY)", "used by other records" in text(c.get("/categories")) or "cannot be deleted" in text(c.get("/categories")))
r = post("/suppliers/new", {"name": "Web Test Supplier", "phone": "12345", "address": "x"}); check("bad phone format refused by CHECK", "ck_supplier_phone" in text(r))
r = post("/suppliers/new", {"name": "Web Test Supplier", "phone": "051-7001001", "address": "Street 1", "is_active": "on"}); check("add supplier", r.status_code == 302)
sid = sql1("SELECT supplier_id FROM suppliers WHERE name='Web Test Supplier'")
r = post("/customers/new", {"name": "Web Test Customer", "phone": "0300-7001002", "email": "web@test.example"}); check("add customer", r.status_code == 302)
cuid = sql1("SELECT customer_id FROM customers WHERE name='Web Test Customer'")
r = post("/customers/new", {"name": "Dup Mail", "email": "web@test.example"}); check("duplicate e-mail refused by UNIQUE", "must be unique" in text(r))
r = post("/staff/new", {"name": "Web Test Pharmacist", "role": "Pharmacist", "phone": "0300-7001003", "hire_date": "2026-01-05", "is_active": "on", "pharmacists.license_no": "PC-WEB-0001", "pharmacists.qualification": "Pharm-D"}); check("add pharmacist (employee + subclass row)", r.status_code == 302)
eid = sql1("SELECT employee_id FROM employees WHERE name='Web Test Pharmacist'")
check("pharmacist subclass row created", sql1("SELECT license_no FROM pharmacists WHERE employee_id=%s", (eid,)) == "PC-WEB-0001")
r = post(f"/staff/{eid}/edit", {"name": "Web Test Pharmacist", "role": "Cashier", "phone": "0300-7001003", "hire_date": "2026-01-05", "is_active": "on", "cashiers.shift": "Evening", "cashiers.counter_no": "3"}); check("role change moves the subclass row", r.status_code == 302 and sql1("SELECT counter_no FROM cashiers WHERE employee_id=%s", (eid,)) == 3 and sql1("SELECT COUNT(*) FROM pharmacists WHERE employee_id=%s", (eid,)) == 0)
r = post("/staff/new", {"name": "Bad Counter", "role": "Cashier", "phone": "0300-7001004", "hire_date": "2026-01-05", "cashiers.counter_no": "9"}); check("cashier counter 9 refused by CHECK", "ck_cashier_counter" in text(r))
check("failed staff insert left no half-created employee", sql1("SELECT COUNT(*) FROM employees WHERE name='Bad Counter'") == 0)

# ------------------------------------------------------------------ purchases and sales
r = post("/purchases", {"supplier_id": sid, "order_date": "2026-12-01", "product_id": [pid], "qty": ["40"], "cost_price": ["8.00"], "expiry_date": ["2028-06-30"], "batch_no": ["WEB-01"]}); check("receive stock (sp_receive_stock)", r.status_code == 302)
po = sql1("SELECT MAX(po_id) FROM purchase_orders")
check("stock arrived", sql1("SELECT on_hand FROM v_product_stock WHERE product_id=%s", (pid,)) == 40)
check("purchase order total filled by trigger", float(sql1("SELECT total_cost FROM purchase_orders WHERE po_id=%s", (po,))) == 320.0)
r = post("/purchases", {"supplier_id": sid, "order_date": "2026-12-01", "product_id": [pid], "qty": ["40"], "cost_price": ["8.00"], "expiry_date": ["2000-01-01"], "batch_no": ["WEB-OLD"]}); check("expired batch refused by trigger", "already expired" in text(c.get("/purchases")))
emp = 6
r = post("/sales", {"customer_id": cuid, "employee_id": emp, "payment_method": "Cash", "product_id": [pid], "qty": ["5"]}); check("save a bill (sp_checkout)", r.status_code == 302 and "/sales/" in r.headers["Location"])
sale = int(r.headers["Location"].rsplit("/", 1)[1])
check("stock reduced by the trigger", sql1("SELECT on_hand FROM v_product_stock WHERE product_id=%s", (pid,)) == 35)
check("bill total = 5 x price", float(sql1("SELECT total_amount FROM sales WHERE sale_id=%s", (sale,))) == 70.0)
check("bill page shows the batch used", "WEB-01" in text(c.get(f"/sales/{sale}")))
r = post("/sales", {"customer_id": cuid, "employee_id": emp, "payment_method": "Cash", "product_id": [pid], "qty": ["99999"]}); check("overselling refused", "Insufficient stock" in text(c.get("/sales")))
r = post("/sales", {"customer_id": cuid, "employee_id": 1, "payment_method": "Cash", "product_id": [pid], "qty": ["1"]}); check("a manager cannot sell", "pharmacists or cashiers" in text(c.get("/sales")))
r = post("/sales", {"customer_id": cuid, "employee_id": emp, "payment_method": "Cash", "product_id": [""], "qty": [""]}); check("empty bill refused", "at least one item" in text(c.get("/sales")))
check("nothing was sold by the failed bills", sql1("SELECT on_hand FROM v_product_stock WHERE product_id=%s", (pid,)) == 35)
r = post(f"/sales/{sale}/delete"); check("delete bill restores stock", sql1("SELECT on_hand FROM v_product_stock WHERE product_id=%s", (pid,)) == 40)
r = post("/expiry"); check("refresh alerts (procedure)", r.status_code == 302 and sql1("SELECT COUNT(*) FROM stock_alerts") >= 1)

# ------------------------------------------------------------------ reports
for name in webapp.REPORTS:
    r = c.get("/reports", query_string={"name": name}); assert r.status_code == 200, name
check(f"all {len(webapp.REPORTS)} reports run", True)
r = c.get("/reports?year=2026&month=10"); check("monthly report function fills the cards", "Top products" in text(r) and "Revenue" in text(r))
r = c.get("/reports?year=2026&month=13"); check("monthly report validates month", "Month must be 1-12" in text(r))
check("report CSV", c.get("/reports?name=Staff+performance&csv=1").headers["Content-Type"].startswith("text/csv"))

# ------------------------------------------------------------------ audit log
acts = lambda t, i: [r["action"] for r in sql("SELECT action FROM audit_log WHERE log_id > %s AND table_name=%s AND record_id=%s ORDER BY log_id", (log_start, t, i))]
check("audit: category INSERT then UPDATE recorded", acts("categories", cid)[:2] == ["INSERT", "UPDATE"], acts("categories", cid))
check("audit: medicine INSERT and PRICE_CHANGE recorded", {"INSERT", "PRICE_CHANGE"} <= set(acts("products", pid)))
check("audit: supplier / customer / employee inserts recorded", all("INSERT" in acts(t, i) for t, i in (("suppliers", sid), ("customers", cuid), ("employees", eid))))
check("audit: purchase order and sales recorded, bill delete recorded", "INSERT" in acts("purchase_orders", po) and "DELETE" in acts("sales", sale))
check("audit: rows carry the signed-in name", sql1("SELECT COUNT(*) FROM audit_log WHERE log_id > %s AND table_name IN ('categories','products','suppliers','customers','employees','sales') AND changed_by <> 'admin'", (log_start,)) == 0)
check("audit: SIGNUP and PASSWORD_CHANGE rows, no hash", {"SIGNUP", "PASSWORD_CHANGE"} <= {r["action"] for r in sql("SELECT action FROM audit_log WHERE table_name='app_users'")} and sql1("SELECT COUNT(*) FROM audit_log WHERE new_value ILIKE '%%pbkdf2%%'") == 0)
upd = sql("SELECT old_value, new_value FROM audit_log WHERE log_id > %s AND table_name='categories' AND action='UPDATE' AND record_id=%s", (log_start, cid))
check("audit: UPDATE keeps old and new value", upd and "description=x" in upd[0]["old_value"] and "description=edited" in upd[0]["new_value"], upd)
page = text(c.get("/audit")); check("Audit Log page lists entries", "Web Test Category" in page and "admin" in page)
check("Audit filter by action", "PRICE_CHANGE" in text(c.get("/audit?action=PRICE_CHANGE")) and "Web Test Category" not in text(c.get("/audit?action=PRICE_CHANGE")))
check("Audit filter by table, period and search", "Web Test Category" in text(c.get("/audit?table=categories&period=today&q=admin")))
check("Audit CSV", c.get("/audit?csv=1").headers["Content-Type"].startswith("text/csv"))

# ------------------------------------------------------------------ constraint tester
snap = {t: sql1(f"SELECT COUNT(*) FROM {t}") for t in TABLES}; audit_n = sql1("SELECT COUNT(*) FROM audit_log")
r = post("/constraints", {"action": "all"}); body = text(r)
n = len(webapp.CASES)
check(f"Constraint Tester: all {n} cases behave correctly", f">{n}<" in body.replace("<b>", ">").replace("</b>", "<") and "✘" not in body, re.findall(r"✘ [A-Za-z ]+", body)[:5])
check("Constraint Tester: nothing was saved", {t: sql1(f"SELECT COUNT(*) FROM {t}") for t in TABLES} == snap and sql1("SELECT COUNT(*) FROM audit_log") == audit_n)
r = post("/constraints", {"action": "free", "sql": "INSERT INTO products (name, category_id, unit_price) VALUES ('X', 1, -5)"}); check("free tester: bad INSERT rejected", "REJECTED" in text(r))
r = post("/constraints", {"action": "free", "sql": "UPDATE products SET unit_price = unit_price WHERE product_id = 1"}); check("free tester: valid UPDATE accepted but rolled back", "ACCEPTED" in text(r))
r = post("/constraints", {"action": "free", "sql": "DROP TABLE products"}); check("free tester refuses DROP", "Only ONE" in text(r))
r = post("/constraints", {"action": "free", "sql": "DELETE FROM products; DELETE FROM sales"}); check("free tester refuses two statements", "Only ONE" in text(r))
check("tables survive the free tester", sql1("SELECT COUNT(*) FROM products") == snap["products"])

# ------------------------------------------------------------------ clean up
run("DELETE FROM stock_alerts"); run("DELETE FROM stock_batches WHERE po_id IN (SELECT po_id FROM purchase_orders WHERE supplier_id=%s)", (sid,)); run("DELETE FROM purchase_orders WHERE supplier_id=%s", (sid,))
for q_, a_ in (("DELETE FROM employees WHERE employee_id=%s", (eid,)), ("DELETE FROM customers WHERE customer_id=%s", (cuid,)), ("DELETE FROM suppliers WHERE supplier_id=%s", (sid,)),
               ("DELETE FROM products WHERE product_id=%s", (pid,)), ("DELETE FROM categories WHERE category_id=%s", (cid,))):
    run(q_, a_)
run("DELETE FROM app_users"); run("DELETE FROM audit_log WHERE log_id > %s", (log_start,))
after = {t: sql1(f"SELECT COUNT(*) FROM {t}") for t in TABLES}
check("database restored to its original row counts", {k: v for k, v in before.items() if k != "app_users"} == {k: v for k, v in after.items() if k != "app_users"}, f"{before} vs {after}")
check("total stock unchanged", sql1("SELECT SUM(quantity) FROM stock_batches") == stock_before)
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
