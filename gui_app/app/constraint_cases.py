"""'Wrong input' test cases that prove the database defends itself.

One list drives three things: the GUI page 'Constraint Tester', the SQL demo file mysql/09_wrong_inputs_demo.sql
and the printable cheat sheet docs/WRONG_INPUTS_CHEATSHEET.md (see tools/make_constraint_files.py).
Every case runs inside a transaction that is ROLLED BACK, so no data is ever changed.

Case = (group, wrong_input_description, [sql statements], expectation, rule_explained)
expectation 'reject' -> the database MUST raise an error;  'accept' -> a valid control that MUST work.
"""

PK, FK, UQ, NN, CK, EN, TY, TR, PR, OK = ("PRIMARY KEY", "FOREIGN KEY", "UNIQUE", "NOT NULL", "CHECK",
                                          "ENUM", "DATA TYPE", "TRIGGER", "PROCEDURE", "VALID (control)")

NEW_PRODUCT = "INSERT INTO products (name, category_id, unit_price{x}) VALUES ({v})"

CASES = [
    # ------------------------------------------------------------------ CHECK constraints
    (CK, "Medicine with a NEGATIVE price (-10)", ["INSERT INTO products (name, category_id, unit_price) VALUES ('Wrong Price Medicine', 1, -10)"], "reject", "ck_product_price: unit_price >= 0"),
    (CK, "Medicine with a NEGATIVE reorder level (-5)", ["INSERT INTO products (name, category_id, unit_price, reorder_level) VALUES ('Wrong Reorder Medicine', 1, 10, -5)"], "reject", "ck_product_reorder: reorder_level >= 0"),
    (CK, "Supplier phone in a wrong format ('12345')", ["INSERT INTO suppliers (name, phone, address) VALUES ('Bad Phone Supplier', '12345', 'Street 1')"], "reject", "ck_supplier_phone: phone must look like 0300-1234567 or 051-1234567"),
    (CK, "Customer phone containing letters", ["INSERT INTO customers (name, phone) VALUES ('Bad Phone Customer', 'abcd-efghijk')"], "reject", "ck_customer_phone: digits only, pattern 0300-1234567"),
    (CK, "Employee phone in a wrong format", ["INSERT INTO employees (name, role, phone, hire_date) VALUES ('Bad Phone Employee', 'Manager', '0300 1234567', CURDATE())"], "reject", "ck_employee_phone: pattern 0300-1234567"),
    (CK, "Cashier at counter number 9 (only 1-6 exist)", ["UPDATE cashiers SET counter_no = 9 WHERE employee_id = 6"], "reject", "ck_cashier_counter: counter_no BETWEEN 1 AND 6"),
    (CK, "Stock batch with received quantity 0", ["UPDATE stock_batches SET received_qty = 0, quantity = 0 WHERE batch_id = 1"], "reject", "ck_batch_received: received_qty > 0"),
    (CK, "Stock batch holding MORE units than were received", ["UPDATE stock_batches SET quantity = received_qty + 10 WHERE batch_id = 1"], "reject", "ck_batch_quantity: 0 <= quantity <= received_qty"),
    (CK, "Stock batch with a NEGATIVE quantity", ["UPDATE stock_batches SET quantity = -1 WHERE batch_id = 1"], "reject", "ck_batch_quantity: quantity >= 0"),
    (CK, "Stock batch with a NEGATIVE cost price", ["UPDATE stock_batches SET cost_price = -5 WHERE batch_id = 1"], "reject", "ck_batch_cost: cost_price >= 0"),
    (CK, "Bill with a NEGATIVE total", ["UPDATE sales SET total_amount = -1 WHERE sale_id = 12"], "reject", "ck_sales_total: total_amount >= 0"),
    (CK, "Purchase order with a NEGATIVE total cost", ["UPDATE purchase_orders SET total_cost = -100 WHERE po_id = 1"], "reject", "ck_po_total: total_cost >= 0"),
    (CK, "Sale line with quantity 0", ["INSERT INTO sale_items (sale_id, product_id, quantity, unit_price) VALUES (12, 2, 0, 10)"], "reject", "ck_item_quantity: quantity > 0"),
    # ------------------------------------------------------------------ NOT NULL
    (NN, "Medicine without a name (NULL)", ["INSERT INTO products (name, category_id, unit_price) VALUES (NULL, 1, 10)"], "reject", "products.name is NOT NULL"),
    (NN, "Medicine without a category", ["INSERT INTO products (name, category_id, unit_price) VALUES ('No Category Medicine', NULL, 10)"], "reject", "products.category_id is NOT NULL (every medicine needs a category)"),
    (NN, "Supplier without an address", ["INSERT INTO suppliers (name, phone, address) VALUES ('No Address Supplier', '051-7000001', NULL)"], "reject", "suppliers.address is NOT NULL"),
    (NN, "Employee without a hire date", ["INSERT INTO employees (name, role, phone, hire_date) VALUES ('No Date Employee', 'Manager', '0300-7000002', NULL)"], "reject", "employees.hire_date is NOT NULL"),
    (NN, "Stock batch without an expiry date", ["INSERT INTO stock_batches (product_id, po_id, batch_no, received_qty, expiry_date, cost_price) VALUES (1, 1, 'NOEXP-1', 10, NULL, 5)"], "reject", "stock_batches.expiry_date is NOT NULL"),
    # ------------------------------------------------------------------ UNIQUE / PRIMARY KEY
    (UQ, "Second medicine with an existing name", ["INSERT INTO products (name, category_id, unit_price) SELECT name, 1, 10 FROM products WHERE product_id = 1"], "reject", "uq_product_name: product names are unique"),
    (UQ, "Second category with an existing name", ["INSERT INTO categories (category_name) SELECT category_name FROM categories WHERE category_id = 1"], "reject", "uq_category_name"),
    (UQ, "Second supplier with an existing phone number", ["INSERT INTO suppliers (name, phone, address) SELECT 'Copy Supplier', phone, 'Street 2' FROM suppliers WHERE supplier_id = 1"], "reject", "uq_supplier_phone"),
    (UQ, "Two customers with the same e-mail", ["INSERT INTO customers (name, email) VALUES ('First Customer', 'same@example.com')",
                                                 "INSERT INTO customers (name, email) VALUES ('Second Customer', 'same@example.com')"], "reject", "uq_customer_email"),
    (UQ, "Two pharmacists with the same licence number", ["UPDATE pharmacists SET license_no = (SELECT l FROM (SELECT license_no AS l FROM pharmacists WHERE employee_id = 2) t) WHERE employee_id = 3"], "reject", "uq_pharmacist_lic"),
    (UQ, "Same batch number twice for one medicine", ["INSERT INTO stock_batches (product_id, po_id, batch_no, received_qty, quantity, expiry_date, cost_price) SELECT product_id, po_id, batch_no, 10, 10, '2031-01-01', 5 FROM stock_batches WHERE batch_id = 1"], "reject", "uq_batch_lot: (product_id, batch_no) is unique"),
    (PK, "Category with an ID that already exists", ["INSERT INTO categories (category_id, category_name) VALUES (1, 'Duplicate ID Category')"], "reject", "PRIMARY KEY: category_id cannot repeat"),
    # ------------------------------------------------------------------ FOREIGN KEY
    (FK, "Medicine in a category that does not exist (ID 9999)", ["INSERT INTO products (name, category_id, unit_price) VALUES ('Ghost Category Medicine', 9999, 10)"], "reject", "fk_products_category: category must exist"),
    (FK, "Bill for a customer that does not exist", ["INSERT INTO sales (customer_id, employee_id) VALUES (99999, 6)"], "reject", "fk_sales_customer: customer must exist"),
    (FK, "Stock batch for a purchase order that does not exist", ["INSERT INTO stock_batches (product_id, po_id, batch_no, received_qty, expiry_date, cost_price) VALUES (1, 99999, 'GHOST-PO', 10, '2031-01-01', 5)"], "reject", "fk_batch_po: purchase order must exist"),
    (FK, "Stock alert for a medicine that does not exist", ["INSERT INTO stock_alerts (alert_type, product_id, message) VALUES ('LOW_STOCK', 9999, 'ghost')"], "reject", "fk_alert_product: medicine must exist"),
    (FK, "Delete a category that still has medicines", ["DELETE FROM categories WHERE category_id = 1"], "reject", "fk_products_category is RESTRICT: parent rows in use cannot be deleted"),
    (FK, "Delete a supplier that has purchase orders", ["DELETE FROM suppliers WHERE supplier_id = 1"], "reject", "fk_po_supplier is RESTRICT"),
    (FK, "Delete a medicine that was sold", ["DELETE FROM products WHERE product_id = 17"], "reject", "fk_item_product is RESTRICT: sales history must stay intact"),
    (FK, "Delete a customer who has bills", ["DELETE FROM customers WHERE customer_id = (SELECT customer_id FROM sales LIMIT 1)"], "reject", "fk_sales_customer is RESTRICT"),
    (FK, "Delete an employee who served customers", ["DELETE FROM employees WHERE employee_id = 6"], "reject", "fk_sales_employee is RESTRICT"),
    # ------------------------------------------------------------------ ENUM / data type
    (EN, "Employee with the role 'Janitor' (not in the list)", ["INSERT INTO employees (name, role, phone, hire_date) VALUES ('Wrong Role', 'Janitor', '0300-7000003', CURDATE())"], "reject", "role is an ENUM: Pharmacist, Cashier, Manager, Inventory Clerk"),
    (EN, "Bill paid with 'Bitcoin'", ["INSERT INTO sales (customer_id, employee_id, payment_method) VALUES (3, 6, 'Bitcoin')"], "reject", "payment_method is an ENUM: Cash, Card, Mobile Wallet"),
    (EN, "Purchase order with the status 'Lost'", ["INSERT INTO purchase_orders (supplier_id, status) VALUES (1, 'Lost')"], "reject", "status is an ENUM: Pending, Received, Cancelled"),
    (TY, "Text ('abc') typed into a price column", ["INSERT INTO products (name, category_id, unit_price) VALUES ('Text Price Medicine', 1, 'abc')"], "reject", "unit_price is DECIMAL(10,2)"),
    (TY, "A 300-character category name (limit is 60)", ["INSERT INTO categories (category_name) VALUES (REPEAT('x', 300))"], "reject", "category_name is VARCHAR(60)"),
    (TY, "An impossible date (31 February)", ["INSERT INTO purchase_orders (supplier_id, order_date) VALUES (1, '2026-02-31')"], "reject", "order_date is a DATE"),
    # ------------------------------------------------------------------ TRIGGERS (business rules)
    (TR, "A cashier registered as a pharmacist", ["INSERT INTO pharmacists (employee_id, license_no) VALUES (6, 'PC-TEST-0001')"], "reject", "trg_pharmacists_bi: only employees whose role is Pharmacist"),
    (TR, "A pharmacist registered as a cashier", ["INSERT INTO cashiers (employee_id, shift, counter_no) VALUES (2, 'Morning', 1)"], "reject", "trg_cashiers_bi: only employees whose role is Cashier"),
    (TR, "Re-opening a Received purchase order", ["UPDATE purchase_orders SET status = 'Pending' WHERE po_id = 1"], "reject", "trg_po_bu: a Received/Cancelled order cannot change status"),
    (TR, "Adding stock to a Cancelled purchase order", ["INSERT INTO purchase_orders (supplier_id, status) VALUES (1, 'Cancelled')",
                                                         "INSERT INTO stock_batches (product_id, po_id, batch_no, received_qty, expiry_date, cost_price) VALUES (1, LAST_INSERT_ID(), 'CANC-1', 10, '2031-01-01', 5)"], "reject", "trg_batches_bi: no stock on cancelled orders"),
    (TR, "Receiving a batch that is already expired", ["INSERT INTO stock_batches (product_id, po_id, batch_no, received_qty, expiry_date, cost_price) VALUES (1, 1, 'OLD-1', 10, '2000-01-01', 5)"], "reject", "trg_batches_bi: expiry must be after the order date"),
    (TR, "A Manager making a sale", ["INSERT INTO sales (customer_id, employee_id) VALUES (3, 1)"], "reject", "trg_sales_bi: only active pharmacists or cashiers can sell"),
    (TR, "An inactive cashier making a sale", ["INSERT INTO sales (customer_id, employee_id) VALUES (3, 9)"], "reject", "trg_sales_bi: the employee must be active"),
    (TR, "Editing a sale line after the bill was made", ["UPDATE sale_items SET quantity = quantity + 1 WHERE sale_id = 12 LIMIT 1"], "reject", "trg_sale_items_bu: lines are never edited, only deleted and re-added"),
    (TR, "Selling 100000 units when only a few are in stock", ["INSERT INTO sales (customer_id, employee_id) VALUES (3, 6)",
                                                             "INSERT INTO sale_items (sale_id, product_id, quantity, unit_price) VALUES (LAST_INSERT_ID(), 7, 100000, 10)"], "reject", "trg_sale_items_bi: quantity cannot exceed sellable stock"),
    (TR, "Selling a medicine whose stock has all expired", ["INSERT INTO sales (customer_id, employee_id) VALUES (3, 6)",
                                                            "INSERT INTO sale_items (sale_id, product_id, quantity, unit_price) VALUES (LAST_INSERT_ID(), 23, 1, 10)"], "reject", "fn_stock_on_hand ignores expired batches, so the sale is refused"),
    # ------------------------------------------------------------------ stored procedures (whole bill is atomic)
    (PR, "Checkout: 100000 units (not enough stock)", ["CALL sp_checkout(3, 6, 'Cash', '[{\"product_id\":7,\"qty\":100000}]', @s)"], "reject", "sp_checkout rolls the whole bill back"),
    (PR, "Checkout: valid line + impossible line (all-or-nothing)", ["CALL sp_checkout(3, 6, 'Cash', '[{\"product_id\":1,\"qty\":2},{\"product_id\":7,\"qty\":100000}]', @s)"], "reject", "transaction: the valid first line is rolled back too"),
    (PR, "Checkout: an empty bill", ["CALL sp_checkout(3, 6, 'Cash', '[]', @s)"], "reject", "sp_checkout: a bill needs at least one item"),
    (PR, "Checkout: unknown medicine (ID 999)", ["CALL sp_checkout(3, 6, 'Cash', '[{\"product_id\":999,\"qty\":1}]', @s)"], "reject", "sp_checkout: unknown product"),
    (PR, "Checkout: payment method 'Bitcoin'", ["CALL sp_checkout(3, 6, 'Bitcoin', '[{\"product_id\":1,\"qty\":1}]', @s)"], "reject", "ENUM check inside the procedure"),
    (PR, "Checkout: sold by a Manager", ["CALL sp_checkout(3, 1, 'Cash', '[{\"product_id\":1,\"qty\":1}]', @s)"], "reject", "trg_sales_bi inside the procedure"),
    (PR, "Monthly report for month 13", ["CALL sp_monthly_report(2026, 13)"], "reject", "sp_monthly_report validates its inputs"),
    # ------------------------------------------------------------------ valid controls (must succeed)
    (OK, "CONTROL: a correct new category", ["INSERT INTO categories (category_name, description) VALUES ('Control Category', 'valid')"], "accept", "valid data is accepted - the tester is not just failing everything"),
    (OK, "CONTROL: a correct new medicine", ["INSERT INTO products (name, category_id, unit_price, reorder_level) VALUES ('Control Medicine 100mg', 1, 99.50, 10)"], "accept", "valid data is accepted"),
    (OK, "CONTROL: a correct price change", ["UPDATE products SET unit_price = unit_price + 1 WHERE product_id = 1"], "accept", "valid data is accepted (and the trigger would log it)"),
]
