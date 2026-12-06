#!/usr/bin/env python3
"""Generates mysql/08_audit_triggers.sql : INSERT / UPDATE / DELETE history in the existing audit_log table."""
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

SPEC = [
    ("categories", "category_id", ["category_name", "description"], ["category_name", "description"]),
    ("suppliers", "supplier_id", ["name", "phone", "address", "is_active"], ["name", "phone", "address", "is_active"]),
    ("products", "product_id", ["name", "generic_name", "manufacturer", "category_id", "unit_price", "reorder_level", "requires_prescription"],
     ["name", "generic_name", "manufacturer", "category_id", "reorder_level", "requires_prescription"]),
    ("customers", "customer_id", ["name", "phone", "email", "registered_on"], ["name", "phone", "email", "registered_on"]),
    ("employees", "employee_id", ["name", "role", "phone", "hire_date", "is_active"], ["name", "role", "phone", "hire_date", "is_active"]),
    ("pharmacists", "employee_id", ["license_no", "qualification"], ["license_no", "qualification"]),
    ("cashiers", "employee_id", ["shift", "counter_no"], ["shift", "counter_no"]),
    ("purchase_orders", "po_id", ["supplier_id", "order_date", "status", "total_cost"], ["supplier_id", "order_date", "status"]),
    ("stock_batches", "batch_id", ["product_id", "po_id", "batch_no", "received_qty", "expiry_date", "cost_price"], ["batch_no", "received_qty", "expiry_date", "cost_price"]),
    ("sales", "sale_id", ["customer_id", "employee_id", "sale_date", "payment_method", "total_amount"], ["customer_id", "employee_id", "sale_date", "payment_method"]),
]
APP_USERS = ("app_users", "user_id", ["username", "full_name", "is_active"], ["full_name", "is_active"])
WHO = "LEFT(COALESCE(@app_user, CURRENT_USER()), 80)"


def summary(row, cols):
    return "LEFT(CONCAT_WS('; ', " + ", ".join(f"CONCAT('{c}=', IFNULL({row}.{c}, 'NULL'))" for c in cols) + "), 255)"


def changed(cols, side):
    return "LEFT(CONCAT_WS('; ', " + ", ".join(
        f"IF(OLD.{c} <=> NEW.{c}, NULL, CONCAT('{c}=', IFNULL({side}.{c}, 'NULL')))" for c in cols) + "), 255)"


def ins(table, key, action, old, new, row, who=WHO):
    return (f"    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)\n"
            f"    VALUES ('{table}', {row}.{key}, '{action}', {old}, {new}, {who});")


def block(table, key, show, cmp_, extra_update=""):
    n = "trg_" + table
    out = [f"DROP TRIGGER IF EXISTS {n}_ai$$",
           f"CREATE TRIGGER {n}_ai AFTER INSERT ON {table} FOR EACH ROW\nBEGIN",
           ins(table, key, "INSERT", "NULL", summary("NEW", show), "NEW"), "END$$",
           f"DROP TRIGGER IF EXISTS {n}_ad$$",
           f"CREATE TRIGGER {n}_ad AFTER DELETE ON {table} FOR EACH ROW\nBEGIN",
           ins(table, key, "DELETE", summary("OLD", show), "NULL", "OLD"), "END$$"]
    upd = [f"DROP TRIGGER IF EXISTS {n}_au$$", f"CREATE TRIGGER {n}_au AFTER UPDATE ON {table} FOR EACH ROW\nBEGIN",
           "    DECLARE v_old VARCHAR(255);\n    DECLARE v_new VARCHAR(255);"]
    if extra_update:
        upd.append(extra_update)
    upd += [f"    SET v_old = {changed(cmp_, 'OLD')};", f"    SET v_new = {changed(cmp_, 'NEW')};",
            "    IF v_new IS NOT NULL AND v_new <> '' THEN",
            ins(table, key, "UPDATE", "v_old", "v_new", "NEW"),
            "    END IF;", "END$$"]
    return "\n".join(out + upd)


parts = ["""-- =====================================================================
--  File 8 : AUDIT HISTORY - who added, changed or deleted what, and when
--  Writes INSERT / UPDATE / DELETE rows into the EXISTING table audit_log (no table is changed).
--  Run AFTER 03_sample_data.sql and 07_admin_users.sql (so the sample data load is not logged).
--  changed_by = the signed-in admin of the GUI (session variable @app_user) or the MySQL user.
--  Not logged on purpose (maintained automatically by other triggers): batch quantity,
--  purchase-order total, bill total and bill lines (the bill itself is logged).
--  Note: MySQL does not fire triggers for rows removed by a FOREIGN KEY cascade.
-- =====================================================================
USE pharmacy_db;
DELIMITER $$
"""]
for table, key, show, cmp_ in SPEC:
    if table == "products":
        extra = ("    IF OLD.unit_price <> NEW.unit_price THEN\n"
                 "        INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)\n"
                 f"        VALUES ('products', NEW.product_id, 'PRICE_CHANGE', CAST(OLD.unit_price AS CHAR), CAST(NEW.unit_price AS CHAR), {WHO});\n"
                 "    END IF;")
        parts.append(block(table, key, show, cmp_, extra))
    else:
        parts.append(block(table, key, show, cmp_))
t, k, show, cmp_ = APP_USERS
parts.append(f"""DROP TRIGGER IF EXISTS trg_app_users_ai$$
CREATE TRIGGER trg_app_users_ai AFTER INSERT ON app_users FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('app_users', NEW.user_id, 'SIGNUP', NULL, {summary('NEW', show)}, LEFT(COALESCE(@app_user, NEW.username), 80));
END$$
DROP TRIGGER IF EXISTS trg_app_users_au$$
CREATE TRIGGER trg_app_users_au AFTER UPDATE ON app_users FOR EACH ROW
BEGIN
    DECLARE v_old VARCHAR(255);
    DECLARE v_new VARCHAR(255);
    IF OLD.password_hash <> NEW.password_hash THEN
        INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
        VALUES ('app_users', NEW.user_id, 'PASSWORD_CHANGE', NULL, CONCAT('username=', NEW.username), {WHO});
    END IF;
    SET v_old = {changed(cmp_, 'OLD')};
    SET v_new = {changed(cmp_, 'NEW')};
    IF v_new IS NOT NULL AND v_new <> '' THEN
        INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
        VALUES ('app_users', NEW.user_id, 'UPDATE', v_old, v_new, {WHO});
    END IF;
END$$
DROP TRIGGER IF EXISTS trg_app_users_ad$$
CREATE TRIGGER trg_app_users_ad AFTER DELETE ON app_users FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('app_users', OLD.user_id, 'DELETE', {summary('OLD', show)}, NULL, {WHO});
END$$

DELIMITER ;
""")
(ROOT / "mysql" / "08_audit_triggers.sql").write_text("\n".join(parts))
print("written", len(SPEC) + 1, "tables")
