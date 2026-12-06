"""PharmaCare WEB - the Pharmacy Inventory & Sales Management System as a website (Flask + PostgreSQL).
Every business rule stays in the database (constraints, triggers, procedures); the pages only show the database's answers."""
import csv
import io
import json
import os
import re
import secrets
from datetime import date, datetime
from decimal import Decimal
from functools import wraps

import psycopg2
from markupsafe import Markup
from flask import Flask, Response, abort, flash, g, redirect, render_template, request, session, url_for

import auth
import db
from constraint_cases import CASES

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)      # set SECRET_KEY in production so logins survive restarts
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=bool((os.environ.get("RENDER") or os.environ.get("VERCEL"))),
                  MAX_CONTENT_LENGTH=1024 * 1024)
app.teardown_appcontext(db.close)

NAV = [("dashboard", "Dashboard", "dashboard"), ("sales", "Sales & Billing", "sales"), ("crud_list", "Medicines", "medicines"),
       ("crud_list", "Categories", "categories"), ("crud_list", "Suppliers", "suppliers"), ("purchases", "Purchases", "purchases"),
       ("stock", "Stock", "stock"), ("expiry", "Expiry", "expiry"), ("crud_list", "Customers", "customers"), ("crud_list", "Staff", "staff"),
       ("reports", "Reports", "reports"), ("audit", "Audit Log", "audit"), ("constraints", "Constraint Tester", "constraints")]


# ------------------------------------------------------------------------------------------------ helpers
@app.template_filter("money")
def money(v):
    return "-" if v is None else f"Rs {Decimal(v):,.2f}"


@app.template_filter("fmt")
def fmt(v):
    if v is None:
        return "-"
    if isinstance(v, bool):
        return "Yes" if v else "No"
    if isinstance(v, datetime):
        return v.strftime("%Y-%m-%d %H:%M")
    if isinstance(v, Decimal):
        return f"{v:,.2f}"
    return str(v)


@app.template_filter("pretty")
def pretty(key):
    return str(key).replace("_", " ").strip().capitalize() if key != "id" else "#"


@app.context_processor
def inject():
    return dict(NAV=NAV, csrf_field=lambda: Markup(f'<input type="hidden" name="_csrf" value="{csrf_token()}">'), user=session.get("user"), full_name=session.get("full_name"), today=date.today())


def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


@app.before_request
def guard():
    if request.method == "POST" and not secrets.compare_digest(request.form.get("_csrf", ""), session.get("csrf", "x")):
        abort(400, "Security token missing or expired - go back, refresh the page and try again.")
    if request.endpoint in ("login", "static", "health") or request.endpoint is None:
        return None
    if "user" not in session:
        return redirect(url_for("login", next=request.path))


@app.errorhandler(psycopg2.OperationalError)
def db_down(_e):
    return render_template("error.html", title="Database not reachable",
                           message="The database could not be reached. If it is a free plan it may be waking up - wait a few seconds and refresh."), 503


@app.errorhandler(400)
@app.errorhandler(404)
def http_error(e):
    return render_template("error.html", title=f"{e.code} {e.name}", message=e.description), e.code


def db_error(e, back=None):
    msg, detail = db.friendly(e)
    flash(msg + (f"  [database says: {detail}]" if detail else ""), "err")


def csv_response(rows, name):
    out = io.StringIO()
    w = csv.writer(out)
    if rows:
        w.writerow(rows[0].keys())
        for r in rows:
            w.writerow(["" if v is None else v for v in r.values()])
    return Response(out.getvalue(), mimetype="text/csv", headers={"Content-Disposition": f"attachment; filename={name}.csv"})


# ------------------------------------------------------------------------------------------------ account
@app.route("/health")
def health():
    return "ok"


@app.route("/login", methods=["GET", "POST"])
def login():
    first_run = not auth.has_users()
    mode = request.values.get("mode", "signup" if first_run else "signin")
    if first_run:
        mode = "signup"
    if request.method == "POST":
        f = request.form
        try:
            if mode == "signup":
                if f.get("password") != f.get("confirm"):
                    raise auth.AuthError("The two passwords do not match.")
                auth.create_account(f.get("username", "").strip(), f.get("password", ""), f.get("full_name", "").strip(), f.get("code"))
            row = auth.login(f.get("username", "").strip(), f.get("password", ""))
            session.clear()
            session.update(user=row["username"], full_name=row["full_name"] or row["username"], csrf=secrets.token_hex(16))
            nxt = request.args.get("next", "")
            return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else url_for("dashboard"))
        except auth.AuthError as e:
            flash(str(e), "err")
    return render_template("login.html", mode=mode, first_run=first_run, need_code=bool(auth.signup_code()) and not first_run)


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/password", methods=["GET", "POST"])
def password():
    if request.method == "POST":
        f = request.form
        try:
            if f.get("new") != f.get("confirm"):
                raise auth.AuthError("The two new passwords do not match.")
            auth.change_password(session["user"], f.get("current"), f.get("new"))
            flash("Password changed.", "ok")
            return redirect(url_for("dashboard"))
        except auth.AuthError as e:
            flash(str(e), "err")
    return render_template("password.html", title="Change password")


# ------------------------------------------------------------------------------------------------ dashboard
@app.route("/")
def dashboard():
    k = db.one("""SELECT (SELECT COALESCE(SUM(total_amount), 0) FROM sales) AS revenue, (SELECT COUNT(*) FROM sales) AS bills,
                         (SELECT COUNT(*) FROM products) AS medicines, (SELECT COUNT(*) FROM v_low_stock) AS low,
                         (SELECT COUNT(*) FROM v_expiring_30_days) AS near, (SELECT COUNT(*) FROM v_expired_stock) AS expired,
                         (SELECT COALESCE(SUM(quantity * cost_price), 0) FROM stock_batches WHERE expiry_date >= CURRENT_DATE) AS stock_value""")
    days = list(reversed(db.q("SELECT sale_day, revenue, bills FROM v_daily_sales_summary ORDER BY sale_day DESC LIMIT 14")))
    top = db.q("""SELECT p.name, SUM(si.quantity) AS units, SUM(si.line_total) AS revenue FROM sale_items si JOIN products p ON p.product_id = si.product_id
                  GROUP BY p.product_id, p.name ORDER BY units DESC LIMIT 5""")
    low = db.q("SELECT product_name, on_hand, reorder_level FROM v_low_stock ORDER BY shortage DESC LIMIT 6")
    recent = db.q("SELECT changed_at, changed_by, table_name, action FROM audit_log ORDER BY log_id DESC LIMIT 6")
    peak = max([float(d["revenue"]) for d in days] or [1])
    return render_template("dashboard.html", title="Dashboard", k=k, days=days, top=top, low=low, recent=recent, peak=peak)


# ------------------------------------------------------------------------------------------------ generic CRUD
ENT = {
    "medicines": dict(table="products", pk="product_id", one="medicine", title="Medicines",
                      sql="""SELECT p.product_id AS id, p.name, p.generic_name, p.manufacturer, c.category_name AS category, p.unit_price AS price,
                             p.reorder_level, p.requires_prescription AS rx, COALESCE(s.on_hand, 0) AS in_stock
                             FROM products p JOIN categories c ON c.category_id = p.category_id LEFT JOIN v_product_stock s ON s.product_id = p.product_id ORDER BY p.name"""),
    "categories": dict(table="categories", pk="category_id", one="category", title="Categories",
                       sql="""SELECT c.category_id AS id, c.category_name AS name, c.description, COUNT(p.product_id) AS medicines
                              FROM categories c LEFT JOIN products p ON p.category_id = c.category_id GROUP BY c.category_id ORDER BY c.category_name"""),
    "suppliers": dict(table="suppliers", pk="supplier_id", one="supplier", title="Suppliers",
                      sql="SELECT supplier_id AS id, name, phone, address, is_active AS active FROM suppliers ORDER BY name"),
    "customers": dict(table="customers", pk="customer_id", one="customer", title="Customers",
                      sql="SELECT customer_id AS id, name, phone, email, registered_on AS registered FROM customers ORDER BY name"),
    "staff": dict(table="employees", pk="employee_id", one="employee", title="Staff",
                  sql="""SELECT e.employee_id AS id, e.name, e.role, e.phone, e.hire_date, e.is_active AS active,
                         COALESCE(p.license_no, 'shift ' || c.shift || ', counter ' || c.counter_no, '') AS details
                         FROM employees e LEFT JOIN pharmacists p ON p.employee_id = e.employee_id LEFT JOIN cashiers c ON c.employee_id = e.employee_id ORDER BY e.name"""),
}


def get_ent(name):
    if name not in ENT:
        abort(404)
    return ENT[name]


def form_fields(ent, row=None):
    """Form field descriptions built from the database catalog (types, NOT NULL, ENUM, FOREIGN KEY)."""
    fields = []
    for c in db.table_info(ent["table"]):
        if c["identity"] or c["generated"]:
            continue
        f = dict(c)
        f["label"] = (c["name"][:-3] if c["fk"] and c["name"].endswith("_id") else c["name"]).replace("_", " ").capitalize()
        f["required"] = not c["nullable"] and not c["has_default"]
        f["options"] = None
        if c["fk"]:
            f["options"] = [(str(o["value"]), o["label"]) for o in db.fk_options(*c["fk"])]
        elif c["enum"]:
            f["options"] = [(v, v) for v in c["enum"]]
        f["kind"] = ("select" if f["options"] is not None else "checkbox" if c["data_type"] == "boolean" else "date" if c["data_type"] == "date"
                     else "number" if c["data_type"] in ("integer", "numeric", "smallint", "bigint") else "text")
        f["value"] = None if row is None else row.get(c["name"])
        fields.append(f)
    return fields


def extra_fields(ent_name, row=None):
    """Staff only: the subclass columns (pharmacists / cashiers)."""
    if ent_name != "staff":
        return []
    out = []
    for table, role in (("pharmacists", "Pharmacist"), ("cashiers", "Cashier")):
        for c in db.table_info(table):
            if c["name"] == "employee_id":
                continue
            f = dict(c)
            f.update(label=c["name"].replace("_", " ").capitalize(), role=role, name=f"{table}.{c['name']}", options=[(v, v) for v in c["enum"]] if c["enum"] else None,
                     required=False, kind="select" if c["enum"] else "number" if c["data_type"] in ("integer", "smallint") else "text",
                     value=(row or {}).get(f"{table}.{c['name']}"))
            out.append(f)
    return out


def collect(fields, form, for_update=False):
    """Posted form -> {column: value}.  Blank means NULL (or 'use the default' when the column has one), so the DATABASE judges it."""
    data = {}
    for f in fields:
        key = f["name"]
        if f["kind"] == "checkbox":
            data[key] = key in form
            continue
        v = (form.get(key) or "").strip()
        if v == "":
            if f["has_default"] and not for_update:
                continue
            v = None
        data[key] = v
    return data


@app.route("/<ent_name>")
def crud_list(ent_name):
    ent = get_ent(ent_name)
    rows = db.q(ent["sql"])
    term = request.args.get("q", "").strip().lower()
    if term:
        rows = [r for r in rows if any(term in str(v).lower() for v in r.values())]
    if request.args.get("csv"):
        return csv_response(rows, ent_name)
    return render_template("crud_list.html", title=ent["title"], ent=ent, ent_name=ent_name, rows=rows, term=term)


def staff_row(eid):
    row = db.one("SELECT * FROM employees WHERE employee_id = %s", (eid,))
    if row:
        for t in ("pharmacists", "cashiers"):
            sub = db.one(f"SELECT * FROM {t} WHERE employee_id = %s", (eid,))
            for k, v in (sub or {}).items():
                row[f"{t}.{k}"] = v
    return row


def load_row(ent_name, ent, rid):
    row = staff_row(rid) if ent_name == "staff" else db.one(f'SELECT * FROM "{ent["table"]}" WHERE "{ent["pk"]}" = %s', (rid,))
    if row is None:
        abort(404)
    return row


@app.route("/<ent_name>/new", methods=["GET", "POST"])
def crud_new(ent_name):
    return crud_form(ent_name, None)


@app.route("/<ent_name>/<int:rid>/edit", methods=["GET", "POST"])
def crud_edit(ent_name, rid):
    return crud_form(ent_name, rid)


def crud_form(ent_name, rid):
    ent = get_ent(ent_name)
    row = load_row(ent_name, ent, rid) if rid else None
    fields = form_fields(ent, row)
    extras = extra_fields(ent_name, row)
    if request.method == "POST":
        data = collect(fields, request.form, for_update=bool(rid))
        sub = {f["name"]: request.form.get(f["name"], "").strip() or None for f in extras}
        try:
            with db.tx() as cur:
                cols = list(data)
                if rid:
                    cur.execute(f'UPDATE "{ent["table"]}" SET ' + ", ".join(f'"{c}" = %s' for c in cols) + f' WHERE "{ent["pk"]}" = %s', [data[c] for c in cols] + [rid])
                else:
                    cur.execute(f'INSERT INTO "{ent["table"]}" (' + ", ".join(f'"{c}"' for c in cols) + ") VALUES (" + ", ".join(["%s"] * len(cols)) + f') RETURNING "{ent["pk"]}"', [data[c] for c in cols])
                    rid_new = cur.fetchone()[ent["pk"]]
                if ent_name == "staff":
                    save_staff_subclass(cur, rid or rid_new, data.get("role"), sub)
            flash(f"{ent['one'].capitalize()} {'updated' if rid else 'added'}.", "ok")
            return redirect(url_for("crud_list", ent_name=ent_name))
        except psycopg2.Error as e:
            db_error(e)
            for f in fields + extras:                                   # keep what the user typed
                f["value"] = request.form.get(f["name"]) if f["kind"] != "checkbox" else f["name"] in request.form
    return render_template("crud_form.html", title=("Edit " if rid else "New ") + ent["one"], ent=ent, ent_name=ent_name, fields=fields, extras=extras, rid=rid)


def save_staff_subclass(cur, eid, role, sub):
    """EER specialization: Pharmacist -> pharmacists row, Cashier -> cashiers row (the database triggers check the role)."""
    cur.execute("DELETE FROM pharmacists WHERE employee_id = %s AND %s IS DISTINCT FROM 'Pharmacist'", (eid, role))
    cur.execute("DELETE FROM cashiers WHERE employee_id = %s AND %s IS DISTINCT FROM 'Cashier'", (eid, role))
    if role == "Pharmacist":
        cur.execute("""INSERT INTO pharmacists (employee_id, license_no, qualification) VALUES (%s, %s, COALESCE(%s, 'Pharm-D'))
                       ON CONFLICT (employee_id) DO UPDATE SET license_no = EXCLUDED.license_no, qualification = EXCLUDED.qualification""",
                    (eid, sub.get("pharmacists.license_no"), sub.get("pharmacists.qualification")))
    elif role == "Cashier":
        cur.execute("""INSERT INTO cashiers (employee_id, shift, counter_no) VALUES (%s, COALESCE(%s, 'Morning')::shift_t, %s)
                       ON CONFLICT (employee_id) DO UPDATE SET shift = EXCLUDED.shift, counter_no = EXCLUDED.counter_no""",
                    (eid, sub.get("cashiers.shift"), sub.get("cashiers.counter_no")))


@app.route("/<ent_name>/<int:rid>/delete", methods=["POST"])
def crud_delete(ent_name, rid):
    ent = get_ent(ent_name)
    try:
        with db.tx() as cur:
            cur.execute(f'DELETE FROM "{ent["table"]}" WHERE "{ent["pk"]}" = %s', (rid,))
        flash(f"{ent['one'].capitalize()} deleted.", "ok")
    except psycopg2.Error as e:
        db_error(e)
    return redirect(url_for("crud_list", ent_name=ent_name))


# ------------------------------------------------------------------------------------------------ sales
def lines_from(form, keys):
    """Parallel input lists (product_id[], qty[], ...) -> list of dicts; completely empty rows are skipped."""
    cols = {k: form.getlist(k) for k in keys}
    n = max((len(v) for v in cols.values()), default=0)
    out = []
    for i in range(n):
        row = {k: (cols[k][i].strip() if i < len(cols[k]) else "") for k in keys}
        if any(row.values()):
            out.append(row)
    return out


@app.route("/sales", methods=["GET", "POST"])
def sales():
    if request.method == "POST":
        items = []
        try:
            for ln in lines_from(request.form, ["product_id", "qty"]):
                items.append({"product_id": int(ln["product_id"]), "qty": int(ln["qty"])})
        except ValueError:
            flash("Every bill line needs a medicine and a whole-number quantity.", "err")
            return redirect(url_for("sales"))
        try:
            with db.tx() as cur:
                cur.execute("SELECT sp_checkout(%s, %s, %s, %s::jsonb) AS sale_id",
                            (request.form.get("customer_id") or None, request.form.get("employee_id") or None, request.form.get("payment_method"), json.dumps(items)))
                sale_id = cur.fetchone()["sale_id"]
            flash(f"Bill #{sale_id} saved. Stock was reduced automatically (oldest expiry first).", "ok")
            return redirect(url_for("bill", sale_id=sale_id))
        except psycopg2.Error as e:
            db_error(e)
            return redirect(url_for("sales"))
    products = db.q("""SELECT p.product_id, p.name, p.unit_price, p.requires_prescription AS rx, COALESCE(s.on_hand, 0) AS on_hand
                       FROM products p LEFT JOIN v_product_stock s ON s.product_id = p.product_id ORDER BY p.name""")
    customers = db.q("SELECT customer_id, name FROM customers ORDER BY name")
    staff = db.q("SELECT employee_id, name, role FROM employees WHERE is_active AND role IN ('Pharmacist', 'Cashier') ORDER BY name")
    history = db.q("""SELECT s.sale_id AS id, s.sale_date, c.name AS customer, e.name AS served_by, s.payment_method, s.total_amount AS total
                      FROM sales s JOIN customers c ON c.customer_id = s.customer_id JOIN employees e ON e.employee_id = s.employee_id ORDER BY s.sale_id DESC LIMIT 40""")
    methods = next(c["enum"] for c in db.table_info("sales") if c["name"] == "payment_method")
    return render_template("sales.html", title="Sales & Billing", products=products, customers=customers, staff=staff, history=history, methods=methods)


@app.route("/sales/<int:sale_id>")
def bill(sale_id):
    lines = db.q("SELECT * FROM v_sale_details WHERE sale_id = %s ORDER BY product", (sale_id,))
    if not lines:
        abort(404, "That bill does not exist (or has no lines).")
    batches = db.q("""SELECT p.name AS medicine, b.batch_no, b.expiry_date, a.quantity FROM sale_allocations a JOIN stock_batches b ON b.batch_id = a.batch_id
                      JOIN products p ON p.product_id = a.product_id WHERE a.sale_id = %s ORDER BY p.name, b.expiry_date""", (sale_id,))
    return render_template("bill.html", title=f"Bill #{sale_id}", lines=lines, batches=batches, total=sum(l["line_total"] for l in lines), sale_id=sale_id)


@app.route("/sales/<int:sale_id>/delete", methods=["POST"])
def bill_delete(sale_id):
    try:
        with db.tx() as cur:
            cur.execute("DELETE FROM sales WHERE sale_id = %s", (sale_id,))
        flash(f"Bill #{sale_id} deleted - its stock was put back by a trigger.", "ok")
    except psycopg2.Error as e:
        db_error(e)
    return redirect(url_for("sales"))


# ------------------------------------------------------------------------------------------------ purchases / stock / expiry
@app.route("/purchases", methods=["GET", "POST"])
def purchases():
    if request.method == "POST":
        try:
            items = [{"product_id": int(l["product_id"]), "qty": int(l["qty"]), "cost_price": l["cost_price"], "expiry_date": l["expiry_date"], "batch_no": l["batch_no"]}
                     for l in lines_from(request.form, ["product_id", "qty", "cost_price", "expiry_date", "batch_no"])]
        except (ValueError, KeyError):
            flash("Every line needs a medicine, quantity, cost price, expiry date and batch number.", "err")
            return redirect(url_for("purchases"))
        try:
            with db.tx() as cur:
                cur.execute("SELECT sp_receive_stock(%s, %s, %s::jsonb) AS po", (request.form.get("supplier_id") or None, request.form.get("order_date") or None, json.dumps(items)))
                po = cur.fetchone()["po"]
            flash(f"Purchase order #{po} received - the new batches are on the shelf.", "ok")
        except psycopg2.Error as e:
            db_error(e)
        return redirect(url_for("purchases"))
    orders = db.q("""SELECT po.po_id AS id, s.name AS supplier, po.order_date, po.status, po.total_cost, COUNT(b.batch_id) AS batches
                     FROM purchase_orders po JOIN suppliers s ON s.supplier_id = po.supplier_id LEFT JOIN stock_batches b ON b.po_id = po.po_id
                     GROUP BY po.po_id, s.name ORDER BY po.po_id DESC LIMIT 60""")
    return render_template("purchases.html", title="Purchases", orders=orders, suppliers=db.q("SELECT supplier_id, name FROM suppliers WHERE is_active ORDER BY name"),
                           products=db.q("SELECT product_id, name FROM products ORDER BY name"))


@app.route("/purchases/<int:po_id>")
def purchase(po_id):
    po = db.one("SELECT po.*, s.name AS supplier FROM purchase_orders po JOIN suppliers s ON s.supplier_id = po.supplier_id WHERE po_id = %s", (po_id,))
    if not po:
        abort(404)
    batches = db.q("""SELECT p.name AS medicine, b.batch_no, b.received_qty, b.quantity AS left_now, b.cost_price, b.expiry_date FROM stock_batches b
                      JOIN products p ON p.product_id = b.product_id WHERE b.po_id = %s ORDER BY p.name""", (po_id,))
    return render_template("purchase.html", title=f"Purchase order #{po_id}", po=po, batches=batches)


@app.route("/purchases/<int:po_id>/cancel", methods=["POST"])
def purchase_cancel(po_id):
    try:
        with db.tx() as cur:
            cur.execute("UPDATE purchase_orders SET status = 'Cancelled' WHERE po_id = %s", (po_id,))
        flash(f"Purchase order #{po_id} cancelled.", "ok")
    except psycopg2.Error as e:
        db_error(e)
    return redirect(url_for("purchases"))


@app.route("/stock")
def stock():
    rows = db.q("""SELECT product_id AS id, product_name AS medicine, category_name AS category, on_hand, reorder_level, expired_qty,
                   CASE WHEN on_hand = 0 THEN 'Out of stock' WHEN on_hand < reorder_level THEN 'Low' ELSE 'OK' END AS status FROM v_product_stock ORDER BY product_name""")
    flt = request.args.get("status", "")
    if flt:
        rows = [r for r in rows if r["status"] == flt]
    term = request.args.get("q", "").strip().lower()
    if term:
        rows = [r for r in rows if term in r["medicine"].lower() or term in r["category"].lower()]
    return render_template("stock.html", title="Stock", rows=rows, flt=flt, term=term)


@app.route("/expiry", methods=["GET", "POST"])
def expiry():
    if request.method == "POST":
        try:
            with db.tx() as cur:
                cur.execute("CALL sp_refresh_stock_alerts()")
            flash("Alerts refreshed by the stored procedure.", "ok")
        except psycopg2.Error as e:
            db_error(e)
        return redirect(url_for("expiry"))
    return render_template("expiry.html", title="Expiry", near=db.q("SELECT * FROM v_expiring_30_days ORDER BY expiry_date"),
                           expired=db.q("SELECT * FROM v_expired_stock ORDER BY expiry_date"),
                           alerts=db.q("SELECT alert_type, message, created_at FROM stock_alerts ORDER BY alert_id DESC LIMIT 40"))


# ------------------------------------------------------------------------------------------------ reports
REPORTS = {
    "Daily sales summary": 'SELECT sale_day AS "Day", bills AS "Bills", units_sold AS "Units", revenue AS "Revenue", avg_bill AS "Average bill" FROM v_daily_sales_summary ORDER BY sale_day DESC',
    "Monthly sales and profit": """SELECT to_char(s.sale_date, 'YYYY-MM') AS "Month", SUM(a.quantity*si.unit_price) AS "Revenue", SUM(a.quantity*a.cost_price) AS "Cost",
        SUM(a.quantity*(si.unit_price-a.cost_price)) AS "Profit", ROUND(100*SUM(a.quantity*(si.unit_price-a.cost_price))/SUM(a.quantity*si.unit_price), 2) AS "Margin %"
        FROM sale_allocations a JOIN sales s ON s.sale_id=a.sale_id JOIN sale_items si ON si.sale_id=a.sale_id AND si.product_id=a.product_id
        GROUP BY to_char(s.sale_date, 'YYYY-MM') ORDER BY 1""",
    "Top 10 best-selling medicines": """SELECT p.name AS "Medicine", SUM(si.quantity) AS "Units sold", SUM(si.line_total) AS "Revenue" FROM sale_items si
        JOIN products p ON p.product_id=si.product_id GROUP BY p.product_id, p.name ORDER BY 2 DESC, 3 DESC LIMIT 10""",
    "Profit per medicine": """SELECT p.name AS "Medicine", SUM(a.quantity) AS "Units", SUM(a.quantity*si.unit_price) AS "Revenue", SUM(a.quantity*a.cost_price) AS "Cost",
        SUM(a.quantity*(si.unit_price-a.cost_price)) AS "Profit" FROM sale_allocations a JOIN sale_items si ON si.sale_id=a.sale_id AND si.product_id=a.product_id
        JOIN products p ON p.product_id=a.product_id GROUP BY p.product_id, p.name ORDER BY 5 DESC""",
    "Revenue by category": """SELECT c.category_name AS "Category", SUM(si.quantity) AS "Units", SUM(si.line_total) AS "Revenue" FROM sale_items si
        JOIN products p ON p.product_id=si.product_id JOIN categories c ON c.category_id=p.category_id GROUP BY c.category_id, c.category_name ORDER BY 3 DESC""",
    "Supplier-wise purchase cost": """SELECT s.name AS "Supplier", COUNT(po.po_id) AS "Received orders", COALESCE(SUM(po.total_cost), 0) AS "Total cost" FROM suppliers s
        LEFT JOIN purchase_orders po ON po.supplier_id=s.supplier_id AND po.status='Received' GROUP BY s.supplier_id, s.name ORDER BY 3 DESC""",
    "Top customers by spending": """SELECT c.name AS "Customer", COUNT(s.sale_id) AS "Bills", SUM(s.total_amount) AS "Total spent" FROM customers c
        JOIN sales s ON s.customer_id=c.customer_id GROUP BY c.customer_id, c.name ORDER BY 3 DESC LIMIT 15""",
    "Staff performance": """SELECT e.name AS "Employee", e.role AS "Role", COUNT(s.sale_id) AS "Bills", COALESCE(SUM(s.total_amount), 0) AS "Revenue" FROM employees e
        LEFT JOIN sales s ON s.employee_id=e.employee_id GROUP BY e.employee_id, e.name, e.role ORDER BY 4 DESC""",
    "Stock value by category (at cost)": """SELECT c.category_name AS "Category", SUM(b.quantity) AS "Units on shelf", SUM(b.quantity*b.cost_price) AS "Value at cost" FROM stock_batches b
        JOIN products p ON p.product_id=b.product_id JOIN categories c ON c.category_id=p.category_id WHERE b.expiry_date>=CURRENT_DATE AND b.quantity>0
        GROUP BY c.category_id, c.category_name ORDER BY 3 DESC""",
    "Medicines never sold": """SELECT p.product_id AS "ID", p.name AS "Medicine", p.unit_price AS "Price" FROM products p
        WHERE NOT EXISTS (SELECT 1 FROM sale_items si WHERE si.product_id=p.product_id) ORDER BY p.name""",
}


@app.route("/reports")
def reports():
    name = request.args.get("name", next(iter(REPORTS)))
    if name not in REPORTS:
        abort(404)
    rows = db.q(REPORTS[name])
    if request.args.get("csv"):
        return csv_response(rows, re.sub(r"\W+", "_", name))
    monthly = None
    y, m = request.args.get("year", ""), request.args.get("month", "")
    if y or m:
        try:
            monthly = dict(summary=db.one("SELECT * FROM fn_monthly_report(%s, %s)", (y, m)), top=db.q("SELECT * FROM fn_monthly_top_products(%s, %s, 5)", (y, m)), year=y, month=m)
        except psycopg2.Error as e:
            db_error(e)
    return render_template("reports.html", title="Reports", names=list(REPORTS), name=name, rows=rows, monthly=monthly, year=y or "2026", month=m or "10")


# ------------------------------------------------------------------------------------------------ audit log
PERIODS = {"": None, "today": "CURRENT_DATE", "7": "now() - interval '7 days'", "30": "now() - interval '30 days'"}


@app.route("/audit")
def audit():
    tbl, act, per, term = (request.args.get(k, "") for k in ("table", "action", "period", "q"))
    where, args = [], []
    if tbl:
        where.append("table_name = %s"); args.append(tbl)
    if act:
        where.append("action = %s"); args.append(act)
    if PERIODS.get(per):
        where.append(f"changed_at >= {PERIODS[per]}")
    if term:
        where.append("(changed_by ILIKE %s OR old_value ILIKE %s OR new_value ILIKE %s OR table_name ILIKE %s OR record_id::text = %s)")
        args += [f"%{term}%"] * 4 + [term]
    sql = "SELECT log_id, changed_at, changed_by, table_name, record_id, action, old_value, new_value FROM audit_log" + (" WHERE " + " AND ".join(where) if where else "") + " ORDER BY log_id DESC LIMIT 500"
    rows = db.q(sql, args)
    if request.args.get("csv"):
        return csv_response(rows, "audit_log")
    stats = {"INSERT": 0, "CHANGE": 0, "DELETE": 0}
    for r in rows:
        stats["INSERT" if r["action"] in ("INSERT", "SIGNUP") else "DELETE" if r["action"] == "DELETE" else "CHANGE"] += 1
    return render_template("audit.html", title="Audit Log", rows=rows, tables=[r["table_name"] for r in db.q("SELECT DISTINCT table_name FROM audit_log ORDER BY 1")],
                           f=dict(table=tbl, action=act, period=per, q=term), stats=stats)


# ------------------------------------------------------------------------------------------------ constraint tester
def run_statements(c, statements):
    """Run statements in ONE transaction and ROLL IT BACK.  Returns (error or None, index of the failing statement)."""
    cur = c.cursor()
    err, at = None, None
    try:
        cur.execute("SET LOCAL statement_timeout = 8000")
        for i, s in enumerate(statements):
            try:
                cur.execute(s)
                if cur.description:
                    cur.fetchall()
            except psycopg2.Error as e:
                err, at = e, i
                break
    finally:
        c.rollback()
        cur.close()
    return err, at


def explain(err):
    d = err.diag
    return f"Error {err.pgcode}: {(d.message_primary or str(err)).strip()}" + (f" ({d.message_detail})" if d.message_detail else "")


FREE_RE = re.compile(r"^\s*(INSERT|UPDATE|DELETE)\b", re.I)


@app.route("/constraints", methods=["GET", "POST"])
def constraints():
    results, free = None, None
    if request.method == "POST":
        c = db.connect()
        try:
            if request.form.get("action") == "free":
                sql = request.form.get("sql", "").strip().rstrip(";").strip()
                if not sql:
                    free = ("info", "Type one INSERT, UPDATE or DELETE statement first.")
                elif ";" in sql or not FREE_RE.match(sql):
                    free = ("info", "Only ONE INSERT, UPDATE or DELETE statement is allowed here (nothing is ever saved).")
                else:
                    err, _ = run_statements(c, [sql])
                    free = ("ok", "REJECTED by the database -> " + explain(err)) if err else ("err", "ACCEPTED - the statement is valid. (It was rolled back: nothing was saved.)")
            else:
                results = []
                for i, (group, title, stmts, expect, rule) in enumerate(CASES):
                    err, at = run_statements(c, stmts)
                    ok = (err is not None) == (expect == "reject")
                    results.append(dict(n=i + 1, group=group, title=title, sql=stmts, rule=rule, ok=ok, expect=expect, failed_at=at,
                                        outcome=("BLOCKED" if err else "NOT BLOCKED") if expect == "reject" else ("WRONGLY BLOCKED" if err else "ACCEPTED"),
                                        message=explain(err) if err else "Accepted (then rolled back)"))
        finally:
            c.close()
    shown = results or [dict(n=i + 1, group=g, title=t, sql=s, rule=r, ok=None, expect=e, outcome="not run", message="") for i, (g, t, s, e, r) in enumerate(CASES)]
    return render_template("constraints.html", title="Constraint Tester", results=shown, ran=results is not None, good=sum(1 for r in shown if r["ok"]),
                           bad=sum(1 for r in shown if r["ok"] is False), free=free, sql=request.form.get("sql", ""))


if __name__ == "__main__":
    app.run(debug=bool(os.environ.get("FLASK_DEBUG")), port=int(os.environ.get("PORT", 5000)))
