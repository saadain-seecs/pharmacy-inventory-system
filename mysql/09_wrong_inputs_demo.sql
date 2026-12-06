-- =====================================================================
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


-- ---- Test 1: [CHECK] Medicine with a NEGATIVE price (-10)
-- Rule: ck_product_price: unit_price >= 0
SELECT 'Test 1 [CHECK] Medicine with a NEGATIVE price (-10)  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO products (name, category_id, unit_price) VALUES ('Wrong Price Medicine', 1, -10);
ROLLBACK;

-- ---- Test 2: [CHECK] Medicine with a NEGATIVE reorder level (-5)
-- Rule: ck_product_reorder: reorder_level >= 0
SELECT 'Test 2 [CHECK] Medicine with a NEGATIVE reorder level (-5)  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO products (name, category_id, unit_price, reorder_level) VALUES ('Wrong Reorder Medicine', 1, 10, -5);
ROLLBACK;

-- ---- Test 3: [CHECK] Supplier phone in a wrong format ('12345')
-- Rule: ck_supplier_phone: phone must look like 0300-1234567 or 051-1234567
SELECT 'Test 3 [CHECK] Supplier phone in a wrong format (12345)  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO suppliers (name, phone, address) VALUES ('Bad Phone Supplier', '12345', 'Street 1');
ROLLBACK;

-- ---- Test 4: [CHECK] Customer phone containing letters
-- Rule: ck_customer_phone: digits only, pattern 0300-1234567
SELECT 'Test 4 [CHECK] Customer phone containing letters  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO customers (name, phone) VALUES ('Bad Phone Customer', 'abcd-efghijk');
ROLLBACK;

-- ---- Test 5: [CHECK] Employee phone in a wrong format
-- Rule: ck_employee_phone: pattern 0300-1234567
SELECT 'Test 5 [CHECK] Employee phone in a wrong format  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO employees (name, role, phone, hire_date) VALUES ('Bad Phone Employee', 'Manager', '0300 1234567', CURDATE());
ROLLBACK;

-- ---- Test 6: [CHECK] Cashier at counter number 9 (only 1-6 exist)
-- Rule: ck_cashier_counter: counter_no BETWEEN 1 AND 6
SELECT 'Test 6 [CHECK] Cashier at counter number 9 (only 1-6 exist)  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
UPDATE cashiers SET counter_no = 9 WHERE employee_id = 6;
ROLLBACK;

-- ---- Test 7: [CHECK] Stock batch with received quantity 0
-- Rule: ck_batch_received: received_qty > 0
SELECT 'Test 7 [CHECK] Stock batch with received quantity 0  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
UPDATE stock_batches SET received_qty = 0, quantity = 0 WHERE batch_id = 1;
ROLLBACK;

-- ---- Test 8: [CHECK] Stock batch holding MORE units than were received
-- Rule: ck_batch_quantity: 0 <= quantity <= received_qty
SELECT 'Test 8 [CHECK] Stock batch holding MORE units than were received  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
UPDATE stock_batches SET quantity = received_qty + 10 WHERE batch_id = 1;
ROLLBACK;

-- ---- Test 9: [CHECK] Stock batch with a NEGATIVE quantity
-- Rule: ck_batch_quantity: quantity >= 0
SELECT 'Test 9 [CHECK] Stock batch with a NEGATIVE quantity  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
UPDATE stock_batches SET quantity = -1 WHERE batch_id = 1;
ROLLBACK;

-- ---- Test 10: [CHECK] Stock batch with a NEGATIVE cost price
-- Rule: ck_batch_cost: cost_price >= 0
SELECT 'Test 10 [CHECK] Stock batch with a NEGATIVE cost price  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
UPDATE stock_batches SET cost_price = -5 WHERE batch_id = 1;
ROLLBACK;

-- ---- Test 11: [CHECK] Bill with a NEGATIVE total
-- Rule: ck_sales_total: total_amount >= 0
SELECT 'Test 11 [CHECK] Bill with a NEGATIVE total  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
UPDATE sales SET total_amount = -1 WHERE sale_id = 12;
ROLLBACK;

-- ---- Test 12: [CHECK] Purchase order with a NEGATIVE total cost
-- Rule: ck_po_total: total_cost >= 0
SELECT 'Test 12 [CHECK] Purchase order with a NEGATIVE total cost  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
UPDATE purchase_orders SET total_cost = -100 WHERE po_id = 1;
ROLLBACK;

-- ---- Test 13: [CHECK] Sale line with quantity 0
-- Rule: ck_item_quantity: quantity > 0
SELECT 'Test 13 [CHECK] Sale line with quantity 0  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO sale_items (sale_id, product_id, quantity, unit_price) VALUES (12, 2, 0, 10);
ROLLBACK;

-- ---- Test 14: [NOT NULL] Medicine without a name (NULL)
-- Rule: products.name is NOT NULL
SELECT 'Test 14 [NOT NULL] Medicine without a name (NULL)  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO products (name, category_id, unit_price) VALUES (NULL, 1, 10);
ROLLBACK;

-- ---- Test 15: [NOT NULL] Medicine without a category
-- Rule: products.category_id is NOT NULL (every medicine needs a category)
SELECT 'Test 15 [NOT NULL] Medicine without a category  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO products (name, category_id, unit_price) VALUES ('No Category Medicine', NULL, 10);
ROLLBACK;

-- ---- Test 16: [NOT NULL] Supplier without an address
-- Rule: suppliers.address is NOT NULL
SELECT 'Test 16 [NOT NULL] Supplier without an address  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO suppliers (name, phone, address) VALUES ('No Address Supplier', '051-7000001', NULL);
ROLLBACK;

-- ---- Test 17: [NOT NULL] Employee without a hire date
-- Rule: employees.hire_date is NOT NULL
SELECT 'Test 17 [NOT NULL] Employee without a hire date  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO employees (name, role, phone, hire_date) VALUES ('No Date Employee', 'Manager', '0300-7000002', NULL);
ROLLBACK;

-- ---- Test 18: [NOT NULL] Stock batch without an expiry date
-- Rule: stock_batches.expiry_date is NOT NULL
SELECT 'Test 18 [NOT NULL] Stock batch without an expiry date  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO stock_batches (product_id, po_id, batch_no, received_qty, expiry_date, cost_price) VALUES (1, 1, 'NOEXP-1', 10, NULL, 5);
ROLLBACK;

-- ---- Test 19: [UNIQUE] Second medicine with an existing name
-- Rule: uq_product_name: product names are unique
SELECT 'Test 19 [UNIQUE] Second medicine with an existing name  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO products (name, category_id, unit_price) SELECT name, 1, 10 FROM products WHERE product_id = 1;
ROLLBACK;

-- ---- Test 20: [UNIQUE] Second category with an existing name
-- Rule: uq_category_name
SELECT 'Test 20 [UNIQUE] Second category with an existing name  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO categories (category_name) SELECT category_name FROM categories WHERE category_id = 1;
ROLLBACK;

-- ---- Test 21: [UNIQUE] Second supplier with an existing phone number
-- Rule: uq_supplier_phone
SELECT 'Test 21 [UNIQUE] Second supplier with an existing phone number  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO suppliers (name, phone, address) SELECT 'Copy Supplier', phone, 'Street 2' FROM suppliers WHERE supplier_id = 1;
ROLLBACK;

-- ---- Test 22: [UNIQUE] Two customers with the same e-mail
-- Rule: uq_customer_email
SELECT 'Test 22 [UNIQUE] Two customers with the same e-mail  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO customers (name, email) VALUES ('First Customer', 'same@example.com');
INSERT INTO customers (name, email) VALUES ('Second Customer', 'same@example.com');
ROLLBACK;

-- ---- Test 23: [UNIQUE] Two pharmacists with the same licence number
-- Rule: uq_pharmacist_lic
SELECT 'Test 23 [UNIQUE] Two pharmacists with the same licence number  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
UPDATE pharmacists SET license_no = (SELECT l FROM (SELECT license_no AS l FROM pharmacists WHERE employee_id = 2) t) WHERE employee_id = 3;
ROLLBACK;

-- ---- Test 24: [UNIQUE] Same batch number twice for one medicine
-- Rule: uq_batch_lot: (product_id, batch_no) is unique
SELECT 'Test 24 [UNIQUE] Same batch number twice for one medicine  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO stock_batches (product_id, po_id, batch_no, received_qty, quantity, expiry_date, cost_price) SELECT product_id, po_id, batch_no, 10, 10, '2031-01-01', 5 FROM stock_batches WHERE batch_id = 1;
ROLLBACK;

-- ---- Test 25: [PRIMARY KEY] Category with an ID that already exists
-- Rule: PRIMARY KEY: category_id cannot repeat
SELECT 'Test 25 [PRIMARY KEY] Category with an ID that already exists  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO categories (category_id, category_name) VALUES (1, 'Duplicate ID Category');
ROLLBACK;

-- ---- Test 26: [FOREIGN KEY] Medicine in a category that does not exist (ID 9999)
-- Rule: fk_products_category: category must exist
SELECT 'Test 26 [FOREIGN KEY] Medicine in a category that does not exist (ID 9999)  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO products (name, category_id, unit_price) VALUES ('Ghost Category Medicine', 9999, 10);
ROLLBACK;

-- ---- Test 27: [FOREIGN KEY] Bill for a customer that does not exist
-- Rule: fk_sales_customer: customer must exist
SELECT 'Test 27 [FOREIGN KEY] Bill for a customer that does not exist  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO sales (customer_id, employee_id) VALUES (99999, 6);
ROLLBACK;

-- ---- Test 28: [FOREIGN KEY] Stock batch for a purchase order that does not exist
-- Rule: fk_batch_po: purchase order must exist
SELECT 'Test 28 [FOREIGN KEY] Stock batch for a purchase order that does not exist  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO stock_batches (product_id, po_id, batch_no, received_qty, expiry_date, cost_price) VALUES (1, 99999, 'GHOST-PO', 10, '2031-01-01', 5);
ROLLBACK;

-- ---- Test 29: [FOREIGN KEY] Stock alert for a medicine that does not exist
-- Rule: fk_alert_product: medicine must exist
SELECT 'Test 29 [FOREIGN KEY] Stock alert for a medicine that does not exist  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO stock_alerts (alert_type, product_id, message) VALUES ('LOW_STOCK', 9999, 'ghost');
ROLLBACK;

-- ---- Test 30: [FOREIGN KEY] Delete a category that still has medicines
-- Rule: fk_products_category is RESTRICT: parent rows in use cannot be deleted
SELECT 'Test 30 [FOREIGN KEY] Delete a category that still has medicines  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
DELETE FROM categories WHERE category_id = 1;
ROLLBACK;

-- ---- Test 31: [FOREIGN KEY] Delete a supplier that has purchase orders
-- Rule: fk_po_supplier is RESTRICT
SELECT 'Test 31 [FOREIGN KEY] Delete a supplier that has purchase orders  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
DELETE FROM suppliers WHERE supplier_id = 1;
ROLLBACK;

-- ---- Test 32: [FOREIGN KEY] Delete a medicine that was sold
-- Rule: fk_item_product is RESTRICT: sales history must stay intact
SELECT 'Test 32 [FOREIGN KEY] Delete a medicine that was sold  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
DELETE FROM products WHERE product_id = 17;
ROLLBACK;

-- ---- Test 33: [FOREIGN KEY] Delete a customer who has bills
-- Rule: fk_sales_customer is RESTRICT
SELECT 'Test 33 [FOREIGN KEY] Delete a customer who has bills  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
DELETE FROM customers WHERE customer_id = (SELECT customer_id FROM sales LIMIT 1);
ROLLBACK;

-- ---- Test 34: [FOREIGN KEY] Delete an employee who served customers
-- Rule: fk_sales_employee is RESTRICT
SELECT 'Test 34 [FOREIGN KEY] Delete an employee who served customers  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
DELETE FROM employees WHERE employee_id = 6;
ROLLBACK;

-- ---- Test 35: [ENUM] Employee with the role 'Janitor' (not in the list)
-- Rule: role is an ENUM: Pharmacist, Cashier, Manager, Inventory Clerk
SELECT 'Test 35 [ENUM] Employee with the role Janitor (not in the list)  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO employees (name, role, phone, hire_date) VALUES ('Wrong Role', 'Janitor', '0300-7000003', CURDATE());
ROLLBACK;

-- ---- Test 36: [ENUM] Bill paid with 'Bitcoin'
-- Rule: payment_method is an ENUM: Cash, Card, Mobile Wallet
SELECT 'Test 36 [ENUM] Bill paid with Bitcoin  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO sales (customer_id, employee_id, payment_method) VALUES (3, 6, 'Bitcoin');
ROLLBACK;

-- ---- Test 37: [ENUM] Purchase order with the status 'Lost'
-- Rule: status is an ENUM: Pending, Received, Cancelled
SELECT 'Test 37 [ENUM] Purchase order with the status Lost  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO purchase_orders (supplier_id, status) VALUES (1, 'Lost');
ROLLBACK;

-- ---- Test 38: [DATA TYPE] Text ('abc') typed into a price column
-- Rule: unit_price is DECIMAL(10,2)
SELECT 'Test 38 [DATA TYPE] Text (abc) typed into a price column  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO products (name, category_id, unit_price) VALUES ('Text Price Medicine', 1, 'abc');
ROLLBACK;

-- ---- Test 39: [DATA TYPE] A 300-character category name (limit is 60)
-- Rule: category_name is VARCHAR(60)
SELECT 'Test 39 [DATA TYPE] A 300-character category name (limit is 60)  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO categories (category_name) VALUES (REPEAT('x', 300));
ROLLBACK;

-- ---- Test 40: [DATA TYPE] An impossible date (31 February)
-- Rule: order_date is a DATE
SELECT 'Test 40 [DATA TYPE] An impossible date (31 February)  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO purchase_orders (supplier_id, order_date) VALUES (1, '2026-02-31');
ROLLBACK;

-- ---- Test 41: [TRIGGER] A cashier registered as a pharmacist
-- Rule: trg_pharmacists_bi: only employees whose role is Pharmacist
SELECT 'Test 41 [TRIGGER] A cashier registered as a pharmacist  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO pharmacists (employee_id, license_no) VALUES (6, 'PC-TEST-0001');
ROLLBACK;

-- ---- Test 42: [TRIGGER] A pharmacist registered as a cashier
-- Rule: trg_cashiers_bi: only employees whose role is Cashier
SELECT 'Test 42 [TRIGGER] A pharmacist registered as a cashier  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO cashiers (employee_id, shift, counter_no) VALUES (2, 'Morning', 1);
ROLLBACK;

-- ---- Test 43: [TRIGGER] Re-opening a Received purchase order
-- Rule: trg_po_bu: a Received/Cancelled order cannot change status
SELECT 'Test 43 [TRIGGER] Re-opening a Received purchase order  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
UPDATE purchase_orders SET status = 'Pending' WHERE po_id = 1;
ROLLBACK;

-- ---- Test 44: [TRIGGER] Adding stock to a Cancelled purchase order
-- Rule: trg_batches_bi: no stock on cancelled orders
SELECT 'Test 44 [TRIGGER] Adding stock to a Cancelled purchase order  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO purchase_orders (supplier_id, status) VALUES (1, 'Cancelled');
INSERT INTO stock_batches (product_id, po_id, batch_no, received_qty, expiry_date, cost_price) VALUES (1, LAST_INSERT_ID(), 'CANC-1', 10, '2031-01-01', 5);
ROLLBACK;

-- ---- Test 45: [TRIGGER] Receiving a batch that is already expired
-- Rule: trg_batches_bi: expiry must be after the order date
SELECT 'Test 45 [TRIGGER] Receiving a batch that is already expired  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO stock_batches (product_id, po_id, batch_no, received_qty, expiry_date, cost_price) VALUES (1, 1, 'OLD-1', 10, '2000-01-01', 5);
ROLLBACK;

-- ---- Test 46: [TRIGGER] A Manager making a sale
-- Rule: trg_sales_bi: only active pharmacists or cashiers can sell
SELECT 'Test 46 [TRIGGER] A Manager making a sale  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO sales (customer_id, employee_id) VALUES (3, 1);
ROLLBACK;

-- ---- Test 47: [TRIGGER] An inactive cashier making a sale
-- Rule: trg_sales_bi: the employee must be active
SELECT 'Test 47 [TRIGGER] An inactive cashier making a sale  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO sales (customer_id, employee_id) VALUES (3, 9);
ROLLBACK;

-- ---- Test 48: [TRIGGER] Editing a sale line after the bill was made
-- Rule: trg_sale_items_bu: lines are never edited, only deleted and re-added
SELECT 'Test 48 [TRIGGER] Editing a sale line after the bill was made  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
UPDATE sale_items SET quantity = quantity + 1 WHERE sale_id = 12 LIMIT 1;
ROLLBACK;

-- ---- Test 49: [TRIGGER] Selling 100000 units when only a few are in stock
-- Rule: trg_sale_items_bi: quantity cannot exceed sellable stock
SELECT 'Test 49 [TRIGGER] Selling 100000 units when only a few are in stock  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO sales (customer_id, employee_id) VALUES (3, 6);
INSERT INTO sale_items (sale_id, product_id, quantity, unit_price) VALUES (LAST_INSERT_ID(), 7, 100000, 10);
ROLLBACK;

-- ---- Test 50: [TRIGGER] Selling a medicine whose stock has all expired
-- Rule: fn_stock_on_hand ignores expired batches, so the sale is refused
SELECT 'Test 50 [TRIGGER] Selling a medicine whose stock has all expired  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
INSERT INTO sales (customer_id, employee_id) VALUES (3, 6);
INSERT INTO sale_items (sale_id, product_id, quantity, unit_price) VALUES (LAST_INSERT_ID(), 23, 1, 10);
ROLLBACK;

-- ---- Test 51: [PROCEDURE] Checkout: 100000 units (not enough stock)
-- Rule: sp_checkout rolls the whole bill back
SELECT 'Test 51 [PROCEDURE] Checkout: 100000 units (not enough stock)  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
CALL sp_checkout(3, 6, 'Cash', '[{"product_id":7,"qty":100000}]', @s);
ROLLBACK;

-- ---- Test 52: [PROCEDURE] Checkout: valid line + impossible line (all-or-nothing)
-- Rule: transaction: the valid first line is rolled back too
SELECT 'Test 52 [PROCEDURE] Checkout: valid line + impossible line (all-or-nothing)  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
CALL sp_checkout(3, 6, 'Cash', '[{"product_id":1,"qty":2},{"product_id":7,"qty":100000}]', @s);
ROLLBACK;

-- ---- Test 53: [PROCEDURE] Checkout: an empty bill
-- Rule: sp_checkout: a bill needs at least one item
SELECT 'Test 53 [PROCEDURE] Checkout: an empty bill  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
CALL sp_checkout(3, 6, 'Cash', '[]', @s);
ROLLBACK;

-- ---- Test 54: [PROCEDURE] Checkout: unknown medicine (ID 999)
-- Rule: sp_checkout: unknown product
SELECT 'Test 54 [PROCEDURE] Checkout: unknown medicine (ID 999)  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
CALL sp_checkout(3, 6, 'Cash', '[{"product_id":999,"qty":1}]', @s);
ROLLBACK;

-- ---- Test 55: [PROCEDURE] Checkout: payment method 'Bitcoin'
-- Rule: ENUM check inside the procedure
SELECT 'Test 55 [PROCEDURE] Checkout: payment method Bitcoin  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
CALL sp_checkout(3, 6, 'Bitcoin', '[{"product_id":1,"qty":1}]', @s);
ROLLBACK;

-- ---- Test 56: [PROCEDURE] Checkout: sold by a Manager
-- Rule: trg_sales_bi inside the procedure
SELECT 'Test 56 [PROCEDURE] Checkout: sold by a Manager  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
CALL sp_checkout(3, 1, 'Cash', '[{"product_id":1,"qty":1}]', @s);
ROLLBACK;

-- ---- Test 57: [PROCEDURE] Monthly report for month 13
-- Rule: sp_monthly_report validates its inputs
SELECT 'Test 57 [PROCEDURE] Monthly report for month 13  ->  EXPECTED ERROR' AS test;
START TRANSACTION;
CALL sp_monthly_report(2026, 13);
ROLLBACK;

-- ---- Test 58: [VALID (control)] CONTROL: a correct new category
-- Rule: valid data is accepted - the tester is not just failing everything
SELECT 'Test 58 [VALID (control)] CONTROL: a correct new category  ->  MUST SUCCEED' AS test;
START TRANSACTION;
INSERT INTO categories (category_name, description) VALUES ('Control Category', 'valid');
ROLLBACK;

-- ---- Test 59: [VALID (control)] CONTROL: a correct new medicine
-- Rule: valid data is accepted
SELECT 'Test 59 [VALID (control)] CONTROL: a correct new medicine  ->  MUST SUCCEED' AS test;
START TRANSACTION;
INSERT INTO products (name, category_id, unit_price, reorder_level) VALUES ('Control Medicine 100mg', 1, 99.50, 10);
ROLLBACK;

-- ---- Test 60: [VALID (control)] CONTROL: a correct price change
-- Rule: valid data is accepted (and the trigger would log it)
SELECT 'Test 60 [VALID (control)] CONTROL: a correct price change  ->  MUST SUCCEED' AS test;
START TRANSACTION;
UPDATE products SET unit_price = unit_price + 1 WHERE product_id = 1;
ROLLBACK;

SELECT 'Finished - nothing was changed. Row counts:' AS note;
SELECT (SELECT COUNT(*) FROM products) AS products, (SELECT COUNT(*) FROM sales) AS sales, (SELECT COUNT(*) FROM stock_batches) AS batches;
