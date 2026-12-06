-- =====================================================================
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

DROP TRIGGER IF EXISTS trg_categories_ai$$
CREATE TRIGGER trg_categories_ai AFTER INSERT ON categories FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('categories', NEW.category_id, 'INSERT', NULL, LEFT(CONCAT_WS('; ', CONCAT('category_name=', IFNULL(NEW.category_name, 'NULL')), CONCAT('description=', IFNULL(NEW.description, 'NULL'))), 255), LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
END$$
DROP TRIGGER IF EXISTS trg_categories_ad$$
CREATE TRIGGER trg_categories_ad AFTER DELETE ON categories FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('categories', OLD.category_id, 'DELETE', LEFT(CONCAT_WS('; ', CONCAT('category_name=', IFNULL(OLD.category_name, 'NULL')), CONCAT('description=', IFNULL(OLD.description, 'NULL'))), 255), NULL, LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
END$$
DROP TRIGGER IF EXISTS trg_categories_au$$
CREATE TRIGGER trg_categories_au AFTER UPDATE ON categories FOR EACH ROW
BEGIN
    DECLARE v_old VARCHAR(255);
    DECLARE v_new VARCHAR(255);
    SET v_old = LEFT(CONCAT_WS('; ', IF(OLD.category_name <=> NEW.category_name, NULL, CONCAT('category_name=', IFNULL(OLD.category_name, 'NULL'))), IF(OLD.description <=> NEW.description, NULL, CONCAT('description=', IFNULL(OLD.description, 'NULL')))), 255);
    SET v_new = LEFT(CONCAT_WS('; ', IF(OLD.category_name <=> NEW.category_name, NULL, CONCAT('category_name=', IFNULL(NEW.category_name, 'NULL'))), IF(OLD.description <=> NEW.description, NULL, CONCAT('description=', IFNULL(NEW.description, 'NULL')))), 255);
    IF v_new IS NOT NULL AND v_new <> '' THEN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('categories', NEW.category_id, 'UPDATE', v_old, v_new, LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
    END IF;
END$$
DROP TRIGGER IF EXISTS trg_suppliers_ai$$
CREATE TRIGGER trg_suppliers_ai AFTER INSERT ON suppliers FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('suppliers', NEW.supplier_id, 'INSERT', NULL, LEFT(CONCAT_WS('; ', CONCAT('name=', IFNULL(NEW.name, 'NULL')), CONCAT('phone=', IFNULL(NEW.phone, 'NULL')), CONCAT('address=', IFNULL(NEW.address, 'NULL')), CONCAT('is_active=', IFNULL(NEW.is_active, 'NULL'))), 255), LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
END$$
DROP TRIGGER IF EXISTS trg_suppliers_ad$$
CREATE TRIGGER trg_suppliers_ad AFTER DELETE ON suppliers FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('suppliers', OLD.supplier_id, 'DELETE', LEFT(CONCAT_WS('; ', CONCAT('name=', IFNULL(OLD.name, 'NULL')), CONCAT('phone=', IFNULL(OLD.phone, 'NULL')), CONCAT('address=', IFNULL(OLD.address, 'NULL')), CONCAT('is_active=', IFNULL(OLD.is_active, 'NULL'))), 255), NULL, LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
END$$
DROP TRIGGER IF EXISTS trg_suppliers_au$$
CREATE TRIGGER trg_suppliers_au AFTER UPDATE ON suppliers FOR EACH ROW
BEGIN
    DECLARE v_old VARCHAR(255);
    DECLARE v_new VARCHAR(255);
    SET v_old = LEFT(CONCAT_WS('; ', IF(OLD.name <=> NEW.name, NULL, CONCAT('name=', IFNULL(OLD.name, 'NULL'))), IF(OLD.phone <=> NEW.phone, NULL, CONCAT('phone=', IFNULL(OLD.phone, 'NULL'))), IF(OLD.address <=> NEW.address, NULL, CONCAT('address=', IFNULL(OLD.address, 'NULL'))), IF(OLD.is_active <=> NEW.is_active, NULL, CONCAT('is_active=', IFNULL(OLD.is_active, 'NULL')))), 255);
    SET v_new = LEFT(CONCAT_WS('; ', IF(OLD.name <=> NEW.name, NULL, CONCAT('name=', IFNULL(NEW.name, 'NULL'))), IF(OLD.phone <=> NEW.phone, NULL, CONCAT('phone=', IFNULL(NEW.phone, 'NULL'))), IF(OLD.address <=> NEW.address, NULL, CONCAT('address=', IFNULL(NEW.address, 'NULL'))), IF(OLD.is_active <=> NEW.is_active, NULL, CONCAT('is_active=', IFNULL(NEW.is_active, 'NULL')))), 255);
    IF v_new IS NOT NULL AND v_new <> '' THEN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('suppliers', NEW.supplier_id, 'UPDATE', v_old, v_new, LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
    END IF;
END$$
DROP TRIGGER IF EXISTS trg_products_ai$$
CREATE TRIGGER trg_products_ai AFTER INSERT ON products FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('products', NEW.product_id, 'INSERT', NULL, LEFT(CONCAT_WS('; ', CONCAT('name=', IFNULL(NEW.name, 'NULL')), CONCAT('generic_name=', IFNULL(NEW.generic_name, 'NULL')), CONCAT('manufacturer=', IFNULL(NEW.manufacturer, 'NULL')), CONCAT('category_id=', IFNULL(NEW.category_id, 'NULL')), CONCAT('unit_price=', IFNULL(NEW.unit_price, 'NULL')), CONCAT('reorder_level=', IFNULL(NEW.reorder_level, 'NULL')), CONCAT('requires_prescription=', IFNULL(NEW.requires_prescription, 'NULL'))), 255), LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
END$$
DROP TRIGGER IF EXISTS trg_products_ad$$
CREATE TRIGGER trg_products_ad AFTER DELETE ON products FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('products', OLD.product_id, 'DELETE', LEFT(CONCAT_WS('; ', CONCAT('name=', IFNULL(OLD.name, 'NULL')), CONCAT('generic_name=', IFNULL(OLD.generic_name, 'NULL')), CONCAT('manufacturer=', IFNULL(OLD.manufacturer, 'NULL')), CONCAT('category_id=', IFNULL(OLD.category_id, 'NULL')), CONCAT('unit_price=', IFNULL(OLD.unit_price, 'NULL')), CONCAT('reorder_level=', IFNULL(OLD.reorder_level, 'NULL')), CONCAT('requires_prescription=', IFNULL(OLD.requires_prescription, 'NULL'))), 255), NULL, LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
END$$
DROP TRIGGER IF EXISTS trg_products_au$$
CREATE TRIGGER trg_products_au AFTER UPDATE ON products FOR EACH ROW
BEGIN
    DECLARE v_old VARCHAR(255);
    DECLARE v_new VARCHAR(255);
    IF OLD.unit_price <> NEW.unit_price THEN
        INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
        VALUES ('products', NEW.product_id, 'PRICE_CHANGE', CAST(OLD.unit_price AS CHAR), CAST(NEW.unit_price AS CHAR), LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
    END IF;
    SET v_old = LEFT(CONCAT_WS('; ', IF(OLD.name <=> NEW.name, NULL, CONCAT('name=', IFNULL(OLD.name, 'NULL'))), IF(OLD.generic_name <=> NEW.generic_name, NULL, CONCAT('generic_name=', IFNULL(OLD.generic_name, 'NULL'))), IF(OLD.manufacturer <=> NEW.manufacturer, NULL, CONCAT('manufacturer=', IFNULL(OLD.manufacturer, 'NULL'))), IF(OLD.category_id <=> NEW.category_id, NULL, CONCAT('category_id=', IFNULL(OLD.category_id, 'NULL'))), IF(OLD.reorder_level <=> NEW.reorder_level, NULL, CONCAT('reorder_level=', IFNULL(OLD.reorder_level, 'NULL'))), IF(OLD.requires_prescription <=> NEW.requires_prescription, NULL, CONCAT('requires_prescription=', IFNULL(OLD.requires_prescription, 'NULL')))), 255);
    SET v_new = LEFT(CONCAT_WS('; ', IF(OLD.name <=> NEW.name, NULL, CONCAT('name=', IFNULL(NEW.name, 'NULL'))), IF(OLD.generic_name <=> NEW.generic_name, NULL, CONCAT('generic_name=', IFNULL(NEW.generic_name, 'NULL'))), IF(OLD.manufacturer <=> NEW.manufacturer, NULL, CONCAT('manufacturer=', IFNULL(NEW.manufacturer, 'NULL'))), IF(OLD.category_id <=> NEW.category_id, NULL, CONCAT('category_id=', IFNULL(NEW.category_id, 'NULL'))), IF(OLD.reorder_level <=> NEW.reorder_level, NULL, CONCAT('reorder_level=', IFNULL(NEW.reorder_level, 'NULL'))), IF(OLD.requires_prescription <=> NEW.requires_prescription, NULL, CONCAT('requires_prescription=', IFNULL(NEW.requires_prescription, 'NULL')))), 255);
    IF v_new IS NOT NULL AND v_new <> '' THEN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('products', NEW.product_id, 'UPDATE', v_old, v_new, LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
    END IF;
END$$
DROP TRIGGER IF EXISTS trg_customers_ai$$
CREATE TRIGGER trg_customers_ai AFTER INSERT ON customers FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('customers', NEW.customer_id, 'INSERT', NULL, LEFT(CONCAT_WS('; ', CONCAT('name=', IFNULL(NEW.name, 'NULL')), CONCAT('phone=', IFNULL(NEW.phone, 'NULL')), CONCAT('email=', IFNULL(NEW.email, 'NULL')), CONCAT('registered_on=', IFNULL(NEW.registered_on, 'NULL'))), 255), LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
END$$
DROP TRIGGER IF EXISTS trg_customers_ad$$
CREATE TRIGGER trg_customers_ad AFTER DELETE ON customers FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('customers', OLD.customer_id, 'DELETE', LEFT(CONCAT_WS('; ', CONCAT('name=', IFNULL(OLD.name, 'NULL')), CONCAT('phone=', IFNULL(OLD.phone, 'NULL')), CONCAT('email=', IFNULL(OLD.email, 'NULL')), CONCAT('registered_on=', IFNULL(OLD.registered_on, 'NULL'))), 255), NULL, LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
END$$
DROP TRIGGER IF EXISTS trg_customers_au$$
CREATE TRIGGER trg_customers_au AFTER UPDATE ON customers FOR EACH ROW
BEGIN
    DECLARE v_old VARCHAR(255);
    DECLARE v_new VARCHAR(255);
    SET v_old = LEFT(CONCAT_WS('; ', IF(OLD.name <=> NEW.name, NULL, CONCAT('name=', IFNULL(OLD.name, 'NULL'))), IF(OLD.phone <=> NEW.phone, NULL, CONCAT('phone=', IFNULL(OLD.phone, 'NULL'))), IF(OLD.email <=> NEW.email, NULL, CONCAT('email=', IFNULL(OLD.email, 'NULL'))), IF(OLD.registered_on <=> NEW.registered_on, NULL, CONCAT('registered_on=', IFNULL(OLD.registered_on, 'NULL')))), 255);
    SET v_new = LEFT(CONCAT_WS('; ', IF(OLD.name <=> NEW.name, NULL, CONCAT('name=', IFNULL(NEW.name, 'NULL'))), IF(OLD.phone <=> NEW.phone, NULL, CONCAT('phone=', IFNULL(NEW.phone, 'NULL'))), IF(OLD.email <=> NEW.email, NULL, CONCAT('email=', IFNULL(NEW.email, 'NULL'))), IF(OLD.registered_on <=> NEW.registered_on, NULL, CONCAT('registered_on=', IFNULL(NEW.registered_on, 'NULL')))), 255);
    IF v_new IS NOT NULL AND v_new <> '' THEN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('customers', NEW.customer_id, 'UPDATE', v_old, v_new, LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
    END IF;
END$$
DROP TRIGGER IF EXISTS trg_employees_ai$$
CREATE TRIGGER trg_employees_ai AFTER INSERT ON employees FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('employees', NEW.employee_id, 'INSERT', NULL, LEFT(CONCAT_WS('; ', CONCAT('name=', IFNULL(NEW.name, 'NULL')), CONCAT('role=', IFNULL(NEW.role, 'NULL')), CONCAT('phone=', IFNULL(NEW.phone, 'NULL')), CONCAT('hire_date=', IFNULL(NEW.hire_date, 'NULL')), CONCAT('is_active=', IFNULL(NEW.is_active, 'NULL'))), 255), LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
END$$
DROP TRIGGER IF EXISTS trg_employees_ad$$
CREATE TRIGGER trg_employees_ad AFTER DELETE ON employees FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('employees', OLD.employee_id, 'DELETE', LEFT(CONCAT_WS('; ', CONCAT('name=', IFNULL(OLD.name, 'NULL')), CONCAT('role=', IFNULL(OLD.role, 'NULL')), CONCAT('phone=', IFNULL(OLD.phone, 'NULL')), CONCAT('hire_date=', IFNULL(OLD.hire_date, 'NULL')), CONCAT('is_active=', IFNULL(OLD.is_active, 'NULL'))), 255), NULL, LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
END$$
DROP TRIGGER IF EXISTS trg_employees_au$$
CREATE TRIGGER trg_employees_au AFTER UPDATE ON employees FOR EACH ROW
BEGIN
    DECLARE v_old VARCHAR(255);
    DECLARE v_new VARCHAR(255);
    SET v_old = LEFT(CONCAT_WS('; ', IF(OLD.name <=> NEW.name, NULL, CONCAT('name=', IFNULL(OLD.name, 'NULL'))), IF(OLD.role <=> NEW.role, NULL, CONCAT('role=', IFNULL(OLD.role, 'NULL'))), IF(OLD.phone <=> NEW.phone, NULL, CONCAT('phone=', IFNULL(OLD.phone, 'NULL'))), IF(OLD.hire_date <=> NEW.hire_date, NULL, CONCAT('hire_date=', IFNULL(OLD.hire_date, 'NULL'))), IF(OLD.is_active <=> NEW.is_active, NULL, CONCAT('is_active=', IFNULL(OLD.is_active, 'NULL')))), 255);
    SET v_new = LEFT(CONCAT_WS('; ', IF(OLD.name <=> NEW.name, NULL, CONCAT('name=', IFNULL(NEW.name, 'NULL'))), IF(OLD.role <=> NEW.role, NULL, CONCAT('role=', IFNULL(NEW.role, 'NULL'))), IF(OLD.phone <=> NEW.phone, NULL, CONCAT('phone=', IFNULL(NEW.phone, 'NULL'))), IF(OLD.hire_date <=> NEW.hire_date, NULL, CONCAT('hire_date=', IFNULL(NEW.hire_date, 'NULL'))), IF(OLD.is_active <=> NEW.is_active, NULL, CONCAT('is_active=', IFNULL(NEW.is_active, 'NULL')))), 255);
    IF v_new IS NOT NULL AND v_new <> '' THEN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('employees', NEW.employee_id, 'UPDATE', v_old, v_new, LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
    END IF;
END$$
DROP TRIGGER IF EXISTS trg_pharmacists_ai$$
CREATE TRIGGER trg_pharmacists_ai AFTER INSERT ON pharmacists FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('pharmacists', NEW.employee_id, 'INSERT', NULL, LEFT(CONCAT_WS('; ', CONCAT('license_no=', IFNULL(NEW.license_no, 'NULL')), CONCAT('qualification=', IFNULL(NEW.qualification, 'NULL'))), 255), LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
END$$
DROP TRIGGER IF EXISTS trg_pharmacists_ad$$
CREATE TRIGGER trg_pharmacists_ad AFTER DELETE ON pharmacists FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('pharmacists', OLD.employee_id, 'DELETE', LEFT(CONCAT_WS('; ', CONCAT('license_no=', IFNULL(OLD.license_no, 'NULL')), CONCAT('qualification=', IFNULL(OLD.qualification, 'NULL'))), 255), NULL, LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
END$$
DROP TRIGGER IF EXISTS trg_pharmacists_au$$
CREATE TRIGGER trg_pharmacists_au AFTER UPDATE ON pharmacists FOR EACH ROW
BEGIN
    DECLARE v_old VARCHAR(255);
    DECLARE v_new VARCHAR(255);
    SET v_old = LEFT(CONCAT_WS('; ', IF(OLD.license_no <=> NEW.license_no, NULL, CONCAT('license_no=', IFNULL(OLD.license_no, 'NULL'))), IF(OLD.qualification <=> NEW.qualification, NULL, CONCAT('qualification=', IFNULL(OLD.qualification, 'NULL')))), 255);
    SET v_new = LEFT(CONCAT_WS('; ', IF(OLD.license_no <=> NEW.license_no, NULL, CONCAT('license_no=', IFNULL(NEW.license_no, 'NULL'))), IF(OLD.qualification <=> NEW.qualification, NULL, CONCAT('qualification=', IFNULL(NEW.qualification, 'NULL')))), 255);
    IF v_new IS NOT NULL AND v_new <> '' THEN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('pharmacists', NEW.employee_id, 'UPDATE', v_old, v_new, LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
    END IF;
END$$
DROP TRIGGER IF EXISTS trg_cashiers_ai$$
CREATE TRIGGER trg_cashiers_ai AFTER INSERT ON cashiers FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('cashiers', NEW.employee_id, 'INSERT', NULL, LEFT(CONCAT_WS('; ', CONCAT('shift=', IFNULL(NEW.shift, 'NULL')), CONCAT('counter_no=', IFNULL(NEW.counter_no, 'NULL'))), 255), LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
END$$
DROP TRIGGER IF EXISTS trg_cashiers_ad$$
CREATE TRIGGER trg_cashiers_ad AFTER DELETE ON cashiers FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('cashiers', OLD.employee_id, 'DELETE', LEFT(CONCAT_WS('; ', CONCAT('shift=', IFNULL(OLD.shift, 'NULL')), CONCAT('counter_no=', IFNULL(OLD.counter_no, 'NULL'))), 255), NULL, LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
END$$
DROP TRIGGER IF EXISTS trg_cashiers_au$$
CREATE TRIGGER trg_cashiers_au AFTER UPDATE ON cashiers FOR EACH ROW
BEGIN
    DECLARE v_old VARCHAR(255);
    DECLARE v_new VARCHAR(255);
    SET v_old = LEFT(CONCAT_WS('; ', IF(OLD.shift <=> NEW.shift, NULL, CONCAT('shift=', IFNULL(OLD.shift, 'NULL'))), IF(OLD.counter_no <=> NEW.counter_no, NULL, CONCAT('counter_no=', IFNULL(OLD.counter_no, 'NULL')))), 255);
    SET v_new = LEFT(CONCAT_WS('; ', IF(OLD.shift <=> NEW.shift, NULL, CONCAT('shift=', IFNULL(NEW.shift, 'NULL'))), IF(OLD.counter_no <=> NEW.counter_no, NULL, CONCAT('counter_no=', IFNULL(NEW.counter_no, 'NULL')))), 255);
    IF v_new IS NOT NULL AND v_new <> '' THEN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('cashiers', NEW.employee_id, 'UPDATE', v_old, v_new, LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
    END IF;
END$$
DROP TRIGGER IF EXISTS trg_purchase_orders_ai$$
CREATE TRIGGER trg_purchase_orders_ai AFTER INSERT ON purchase_orders FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('purchase_orders', NEW.po_id, 'INSERT', NULL, LEFT(CONCAT_WS('; ', CONCAT('supplier_id=', IFNULL(NEW.supplier_id, 'NULL')), CONCAT('order_date=', IFNULL(NEW.order_date, 'NULL')), CONCAT('status=', IFNULL(NEW.status, 'NULL')), CONCAT('total_cost=', IFNULL(NEW.total_cost, 'NULL'))), 255), LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
END$$
DROP TRIGGER IF EXISTS trg_purchase_orders_ad$$
CREATE TRIGGER trg_purchase_orders_ad AFTER DELETE ON purchase_orders FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('purchase_orders', OLD.po_id, 'DELETE', LEFT(CONCAT_WS('; ', CONCAT('supplier_id=', IFNULL(OLD.supplier_id, 'NULL')), CONCAT('order_date=', IFNULL(OLD.order_date, 'NULL')), CONCAT('status=', IFNULL(OLD.status, 'NULL')), CONCAT('total_cost=', IFNULL(OLD.total_cost, 'NULL'))), 255), NULL, LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
END$$
DROP TRIGGER IF EXISTS trg_purchase_orders_au$$
CREATE TRIGGER trg_purchase_orders_au AFTER UPDATE ON purchase_orders FOR EACH ROW
BEGIN
    DECLARE v_old VARCHAR(255);
    DECLARE v_new VARCHAR(255);
    SET v_old = LEFT(CONCAT_WS('; ', IF(OLD.supplier_id <=> NEW.supplier_id, NULL, CONCAT('supplier_id=', IFNULL(OLD.supplier_id, 'NULL'))), IF(OLD.order_date <=> NEW.order_date, NULL, CONCAT('order_date=', IFNULL(OLD.order_date, 'NULL'))), IF(OLD.status <=> NEW.status, NULL, CONCAT('status=', IFNULL(OLD.status, 'NULL')))), 255);
    SET v_new = LEFT(CONCAT_WS('; ', IF(OLD.supplier_id <=> NEW.supplier_id, NULL, CONCAT('supplier_id=', IFNULL(NEW.supplier_id, 'NULL'))), IF(OLD.order_date <=> NEW.order_date, NULL, CONCAT('order_date=', IFNULL(NEW.order_date, 'NULL'))), IF(OLD.status <=> NEW.status, NULL, CONCAT('status=', IFNULL(NEW.status, 'NULL')))), 255);
    IF v_new IS NOT NULL AND v_new <> '' THEN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('purchase_orders', NEW.po_id, 'UPDATE', v_old, v_new, LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
    END IF;
END$$
DROP TRIGGER IF EXISTS trg_stock_batches_ai$$
CREATE TRIGGER trg_stock_batches_ai AFTER INSERT ON stock_batches FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('stock_batches', NEW.batch_id, 'INSERT', NULL, LEFT(CONCAT_WS('; ', CONCAT('product_id=', IFNULL(NEW.product_id, 'NULL')), CONCAT('po_id=', IFNULL(NEW.po_id, 'NULL')), CONCAT('batch_no=', IFNULL(NEW.batch_no, 'NULL')), CONCAT('received_qty=', IFNULL(NEW.received_qty, 'NULL')), CONCAT('expiry_date=', IFNULL(NEW.expiry_date, 'NULL')), CONCAT('cost_price=', IFNULL(NEW.cost_price, 'NULL'))), 255), LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
END$$
DROP TRIGGER IF EXISTS trg_stock_batches_ad$$
CREATE TRIGGER trg_stock_batches_ad AFTER DELETE ON stock_batches FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('stock_batches', OLD.batch_id, 'DELETE', LEFT(CONCAT_WS('; ', CONCAT('product_id=', IFNULL(OLD.product_id, 'NULL')), CONCAT('po_id=', IFNULL(OLD.po_id, 'NULL')), CONCAT('batch_no=', IFNULL(OLD.batch_no, 'NULL')), CONCAT('received_qty=', IFNULL(OLD.received_qty, 'NULL')), CONCAT('expiry_date=', IFNULL(OLD.expiry_date, 'NULL')), CONCAT('cost_price=', IFNULL(OLD.cost_price, 'NULL'))), 255), NULL, LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
END$$
DROP TRIGGER IF EXISTS trg_stock_batches_au$$
CREATE TRIGGER trg_stock_batches_au AFTER UPDATE ON stock_batches FOR EACH ROW
BEGIN
    DECLARE v_old VARCHAR(255);
    DECLARE v_new VARCHAR(255);
    SET v_old = LEFT(CONCAT_WS('; ', IF(OLD.batch_no <=> NEW.batch_no, NULL, CONCAT('batch_no=', IFNULL(OLD.batch_no, 'NULL'))), IF(OLD.received_qty <=> NEW.received_qty, NULL, CONCAT('received_qty=', IFNULL(OLD.received_qty, 'NULL'))), IF(OLD.expiry_date <=> NEW.expiry_date, NULL, CONCAT('expiry_date=', IFNULL(OLD.expiry_date, 'NULL'))), IF(OLD.cost_price <=> NEW.cost_price, NULL, CONCAT('cost_price=', IFNULL(OLD.cost_price, 'NULL')))), 255);
    SET v_new = LEFT(CONCAT_WS('; ', IF(OLD.batch_no <=> NEW.batch_no, NULL, CONCAT('batch_no=', IFNULL(NEW.batch_no, 'NULL'))), IF(OLD.received_qty <=> NEW.received_qty, NULL, CONCAT('received_qty=', IFNULL(NEW.received_qty, 'NULL'))), IF(OLD.expiry_date <=> NEW.expiry_date, NULL, CONCAT('expiry_date=', IFNULL(NEW.expiry_date, 'NULL'))), IF(OLD.cost_price <=> NEW.cost_price, NULL, CONCAT('cost_price=', IFNULL(NEW.cost_price, 'NULL')))), 255);
    IF v_new IS NOT NULL AND v_new <> '' THEN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('stock_batches', NEW.batch_id, 'UPDATE', v_old, v_new, LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
    END IF;
END$$
DROP TRIGGER IF EXISTS trg_sales_ai$$
CREATE TRIGGER trg_sales_ai AFTER INSERT ON sales FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('sales', NEW.sale_id, 'INSERT', NULL, LEFT(CONCAT_WS('; ', CONCAT('customer_id=', IFNULL(NEW.customer_id, 'NULL')), CONCAT('employee_id=', IFNULL(NEW.employee_id, 'NULL')), CONCAT('sale_date=', IFNULL(NEW.sale_date, 'NULL')), CONCAT('payment_method=', IFNULL(NEW.payment_method, 'NULL')), CONCAT('total_amount=', IFNULL(NEW.total_amount, 'NULL'))), 255), LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
END$$
DROP TRIGGER IF EXISTS trg_sales_ad$$
CREATE TRIGGER trg_sales_ad AFTER DELETE ON sales FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('sales', OLD.sale_id, 'DELETE', LEFT(CONCAT_WS('; ', CONCAT('customer_id=', IFNULL(OLD.customer_id, 'NULL')), CONCAT('employee_id=', IFNULL(OLD.employee_id, 'NULL')), CONCAT('sale_date=', IFNULL(OLD.sale_date, 'NULL')), CONCAT('payment_method=', IFNULL(OLD.payment_method, 'NULL')), CONCAT('total_amount=', IFNULL(OLD.total_amount, 'NULL'))), 255), NULL, LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
END$$
DROP TRIGGER IF EXISTS trg_sales_au$$
CREATE TRIGGER trg_sales_au AFTER UPDATE ON sales FOR EACH ROW
BEGIN
    DECLARE v_old VARCHAR(255);
    DECLARE v_new VARCHAR(255);
    SET v_old = LEFT(CONCAT_WS('; ', IF(OLD.customer_id <=> NEW.customer_id, NULL, CONCAT('customer_id=', IFNULL(OLD.customer_id, 'NULL'))), IF(OLD.employee_id <=> NEW.employee_id, NULL, CONCAT('employee_id=', IFNULL(OLD.employee_id, 'NULL'))), IF(OLD.sale_date <=> NEW.sale_date, NULL, CONCAT('sale_date=', IFNULL(OLD.sale_date, 'NULL'))), IF(OLD.payment_method <=> NEW.payment_method, NULL, CONCAT('payment_method=', IFNULL(OLD.payment_method, 'NULL')))), 255);
    SET v_new = LEFT(CONCAT_WS('; ', IF(OLD.customer_id <=> NEW.customer_id, NULL, CONCAT('customer_id=', IFNULL(NEW.customer_id, 'NULL'))), IF(OLD.employee_id <=> NEW.employee_id, NULL, CONCAT('employee_id=', IFNULL(NEW.employee_id, 'NULL'))), IF(OLD.sale_date <=> NEW.sale_date, NULL, CONCAT('sale_date=', IFNULL(NEW.sale_date, 'NULL'))), IF(OLD.payment_method <=> NEW.payment_method, NULL, CONCAT('payment_method=', IFNULL(NEW.payment_method, 'NULL')))), 255);
    IF v_new IS NOT NULL AND v_new <> '' THEN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('sales', NEW.sale_id, 'UPDATE', v_old, v_new, LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
    END IF;
END$$
DROP TRIGGER IF EXISTS trg_app_users_ai$$
CREATE TRIGGER trg_app_users_ai AFTER INSERT ON app_users FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('app_users', NEW.user_id, 'SIGNUP', NULL, LEFT(CONCAT_WS('; ', CONCAT('username=', IFNULL(NEW.username, 'NULL')), CONCAT('full_name=', IFNULL(NEW.full_name, 'NULL')), CONCAT('is_active=', IFNULL(NEW.is_active, 'NULL'))), 255), LEFT(COALESCE(@app_user, NEW.username), 80));
END$$
DROP TRIGGER IF EXISTS trg_app_users_au$$
CREATE TRIGGER trg_app_users_au AFTER UPDATE ON app_users FOR EACH ROW
BEGIN
    DECLARE v_old VARCHAR(255);
    DECLARE v_new VARCHAR(255);
    IF OLD.password_hash <> NEW.password_hash THEN
        INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
        VALUES ('app_users', NEW.user_id, 'PASSWORD_CHANGE', NULL, CONCAT('username=', NEW.username), LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
    END IF;
    SET v_old = LEFT(CONCAT_WS('; ', IF(OLD.full_name <=> NEW.full_name, NULL, CONCAT('full_name=', IFNULL(OLD.full_name, 'NULL'))), IF(OLD.is_active <=> NEW.is_active, NULL, CONCAT('is_active=', IFNULL(OLD.is_active, 'NULL')))), 255);
    SET v_new = LEFT(CONCAT_WS('; ', IF(OLD.full_name <=> NEW.full_name, NULL, CONCAT('full_name=', IFNULL(NEW.full_name, 'NULL'))), IF(OLD.is_active <=> NEW.is_active, NULL, CONCAT('is_active=', IFNULL(NEW.is_active, 'NULL')))), 255);
    IF v_new IS NOT NULL AND v_new <> '' THEN
        INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
        VALUES ('app_users', NEW.user_id, 'UPDATE', v_old, v_new, LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
    END IF;
END$$
DROP TRIGGER IF EXISTS trg_app_users_ad$$
CREATE TRIGGER trg_app_users_ad AFTER DELETE ON app_users FOR EACH ROW
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, old_value, new_value, changed_by)
    VALUES ('app_users', OLD.user_id, 'DELETE', LEFT(CONCAT_WS('; ', CONCAT('username=', IFNULL(OLD.username, 'NULL')), CONCAT('full_name=', IFNULL(OLD.full_name, 'NULL')), CONCAT('is_active=', IFNULL(OLD.is_active, 'NULL'))), 255), NULL, LEFT(COALESCE(@app_user, CURRENT_USER()), 80));
END$$

DELIMITER ;
