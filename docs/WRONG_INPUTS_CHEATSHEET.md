# Wrong-input cheat sheet (for the viva)

60 tests, **60 behaved correctly** - run on the real database, every change rolled back.

Show it live: open **Constraint Tester** in the app and press *Run all tests*, or run `mysql/09_wrong_inputs_demo.sql` in Workbench.


## CHECK

| # | Wrong input | SQL | What the database answers |
|---|---|---|---|
| 1 | Medicine with a NEGATIVE price (-10) | `INSERT INTO products (name, category_id, unit_price) VALUES ('Wrong Price Medicine', 1, -10)` | Error 4025: CONSTRAINT `ck_product_price` failed for `pharmacy_db`.`products` |
| 2 | Medicine with a NEGATIVE reorder level (-5) | `INSERT INTO products (name, category_id, unit_price, reorder_level) VALUES ('Wrong Reorder Medicine', 1, 10, -5)` | Error 4025: CONSTRAINT `ck_product_reorder` failed for `pharmacy_db`.`products` |
| 3 | Supplier phone in a wrong format ('12345') | `INSERT INTO suppliers (name, phone, address) VALUES ('Bad Phone Supplier', '12345', 'Street 1')` | Error 4025: CONSTRAINT `ck_supplier_phone` failed for `pharmacy_db`.`suppliers` |
| 4 | Customer phone containing letters | `INSERT INTO customers (name, phone) VALUES ('Bad Phone Customer', 'abcd-efghijk')` | Error 4025: CONSTRAINT `ck_customer_phone` failed for `pharmacy_db`.`customers` |
| 5 | Employee phone in a wrong format | `INSERT INTO employees (name, role, phone, hire_date) VALUES ('Bad Phone Employee', 'Manager', '0300 1234567', CURDATE())` | Error 4025: CONSTRAINT `ck_employee_phone` failed for `pharmacy_db`.`employees` |
| 6 | Cashier at counter number 9 (only 1-6 exist) | `UPDATE cashiers SET counter_no = 9 WHERE employee_id = 6` | Error 4025: CONSTRAINT `ck_cashier_counter` failed for `pharmacy_db`.`cashiers` |
| 7 | Stock batch with received quantity 0 | `UPDATE stock_batches SET received_qty = 0, quantity = 0 WHERE batch_id = 1` | Error 4025: CONSTRAINT `ck_batch_received` failed for `pharmacy_db`.`stock_batches` |
| 8 | Stock batch holding MORE units than were received | `UPDATE stock_batches SET quantity = received_qty + 10 WHERE batch_id = 1` | Error 4025: CONSTRAINT `ck_batch_quantity` failed for `pharmacy_db`.`stock_batches` |
| 9 | Stock batch with a NEGATIVE quantity | `UPDATE stock_batches SET quantity = -1 WHERE batch_id = 1` | Error 4025: CONSTRAINT `ck_batch_quantity` failed for `pharmacy_db`.`stock_batches` |
| 10 | Stock batch with a NEGATIVE cost price | `UPDATE stock_batches SET cost_price = -5 WHERE batch_id = 1` | Error 4025: CONSTRAINT `ck_batch_cost` failed for `pharmacy_db`.`stock_batches` |
| 11 | Bill with a NEGATIVE total | `UPDATE sales SET total_amount = -1 WHERE sale_id = 12` | Error 4025: CONSTRAINT `ck_sales_total` failed for `pharmacy_db`.`sales` |
| 12 | Purchase order with a NEGATIVE total cost | `UPDATE purchase_orders SET total_cost = -100 WHERE po_id = 1` | Error 4025: CONSTRAINT `ck_po_total` failed for `pharmacy_db`.`purchase_orders` |
| 13 | Sale line with quantity 0 | `INSERT INTO sale_items (sale_id, product_id, quantity, unit_price) VALUES (12, 2, 0, 10)` | Error 4025: CONSTRAINT `ck_item_quantity` failed for `pharmacy_db`.`sale_items` |

## NOT NULL

| # | Wrong input | SQL | What the database answers |
|---|---|---|---|
| 14 | Medicine without a name (NULL) | `INSERT INTO products (name, category_id, unit_price) VALUES (NULL, 1, 10)` | Error 1048: Column 'name' cannot be null |
| 15 | Medicine without a category | `INSERT INTO products (name, category_id, unit_price) VALUES ('No Category Medicine', NULL, 10)` | Error 1048: Column 'category_id' cannot be null |
| 16 | Supplier without an address | `INSERT INTO suppliers (name, phone, address) VALUES ('No Address Supplier', '051-7000001', NULL)` | Error 1048: Column 'address' cannot be null |
| 17 | Employee without a hire date | `INSERT INTO employees (name, role, phone, hire_date) VALUES ('No Date Employee', 'Manager', '0300-7000002', NULL)` | Error 1048: Column 'hire_date' cannot be null |
| 18 | Stock batch without an expiry date | `INSERT INTO stock_batches (product_id, po_id, batch_no, received_qty, expiry_date, cost_price) VALUES (1, 1, 'NOEXP-1', 10, NULL, 5)` | Error 1048: Column 'expiry_date' cannot be null |

## UNIQUE

| # | Wrong input | SQL | What the database answers |
|---|---|---|---|
| 19 | Second medicine with an existing name | `INSERT INTO products (name, category_id, unit_price) SELECT name, 1, 10 FROM products WHERE product_id = 1` | Error 1062: Duplicate entry 'Panadol 500mg Tablets' for key 'uq_product_name' |
| 20 | Second category with an existing name | `INSERT INTO categories (category_name) SELECT category_name FROM categories WHERE category_id = 1` | Error 1062: Duplicate entry 'Analgesics & Antipyretics' for key 'uq_category_name' |
| 21 | Second supplier with an existing phone number | `INSERT INTO suppliers (name, phone, address) SELECT 'Copy Supplier', phone, 'Street 2' FROM suppliers WHERE supplier_id = 1` | Error 1062: Duplicate entry '051-2271101' for key 'uq_supplier_phone' |
| 22 | Two customers with the same e-mail | `INSERT INTO customers (name, email) VALUES ('First Customer', 'same@example.com')`<br>`INSERT INTO customers (name, email) VALUES ('Second Customer', 'same@example.com')` | Error 1062: Duplicate entry 'same@example.com' for key 'uq_customer_email' |
| 23 | Two pharmacists with the same licence number | `UPDATE pharmacists SET license_no = (SELECT l FROM (SELECT license_no AS l FROM pharmacists WHERE employee_id = 2) t) WHERE employee_id = 3` | Error 1062: Duplicate entry 'PC-ISB-0412' for key 'uq_pharmacist_lic' |
| 24 | Same batch number twice for one medicine | `INSERT INTO stock_batches (product_id, po_id, batch_no, received_qty, quantity, expiry_date, cost_price) SELECT product_id, po_id, batch_no, 10, 10, '2031-01-01', 5 FROM stock_batches WHERE batch_id = 1` | Error 1062: Duplicate entry '36-LIP-2608-01' for key 'uq_batch_lot' |

## PRIMARY KEY

| # | Wrong input | SQL | What the database answers |
|---|---|---|---|
| 25 | Category with an ID that already exists | `INSERT INTO categories (category_id, category_name) VALUES (1, 'Duplicate ID Category')` | Error 1062: Duplicate entry '1' for key 'PRIMARY' |

## FOREIGN KEY

| # | Wrong input | SQL | What the database answers |
|---|---|---|---|
| 26 | Medicine in a category that does not exist (ID 9999) | `INSERT INTO products (name, category_id, unit_price) VALUES ('Ghost Category Medicine', 9999, 10)` | Error 1452: Cannot add or update a child row: a foreign key constraint fails (`pharmacy_db`.`products`, CONSTRAINT `fk_products_category` FOREIGN KEY (`category_id`) REFERENCES `categories` (`category_id`) ON UPDATE CASCADE) |
| 27 | Bill for a customer that does not exist | `INSERT INTO sales (customer_id, employee_id) VALUES (99999, 6)` | Error 1452: Cannot add or update a child row: a foreign key constraint fails (`pharmacy_db`.`sales`, CONSTRAINT `fk_sales_customer` FOREIGN KEY (`customer_id`) REFERENCES `customers` (`customer_id`) ON UPDATE CASCADE) |
| 28 | Stock batch for a purchase order that does not exist | `INSERT INTO stock_batches (product_id, po_id, batch_no, received_qty, expiry_date, cost_price) VALUES (1, 99999, 'GHOST-PO', 10, '2031-01-01', 5)` | Error 1452: Cannot add or update a child row: a foreign key constraint fails (`pharmacy_db`.`stock_batches`, CONSTRAINT `fk_batch_po` FOREIGN KEY (`po_id`) REFERENCES `purchase_orders` (`po_id`) ON UPDATE CASCADE) |
| 29 | Stock alert for a medicine that does not exist | `INSERT INTO stock_alerts (alert_type, product_id, message) VALUES ('LOW_STOCK', 9999, 'ghost')` | Error 1452: Cannot add or update a child row: a foreign key constraint fails (`pharmacy_db`.`stock_alerts`, CONSTRAINT `fk_alert_product` FOREIGN KEY (`product_id`) REFERENCES `products` (`product_id`) ON DELETE CASCADE) |
| 30 | Delete a category that still has medicines | `DELETE FROM categories WHERE category_id = 1` | Error 1451: Cannot delete or update a parent row: a foreign key constraint fails (`pharmacy_db`.`products`, CONSTRAINT `fk_products_category` FOREIGN KEY (`category_id`) REFERENCES `categories` (`category_id`) ON UPDATE CASCADE) |
| 31 | Delete a supplier that has purchase orders | `DELETE FROM suppliers WHERE supplier_id = 1` | Error 1451: Cannot delete or update a parent row: a foreign key constraint fails (`pharmacy_db`.`purchase_orders`, CONSTRAINT `fk_po_supplier` FOREIGN KEY (`supplier_id`) REFERENCES `suppliers` (`supplier_id`) ON UPDATE CASCADE) |
| 32 | Delete a medicine that was sold | `DELETE FROM products WHERE product_id = 17` | Error 1451: Cannot delete or update a parent row: a foreign key constraint fails (`pharmacy_db`.`stock_batches`, CONSTRAINT `fk_batch_product` FOREIGN KEY (`product_id`) REFERENCES `products` (`product_id`) ON UPDATE CASCADE) |
| 33 | Delete a customer who has bills | `DELETE FROM customers WHERE customer_id = (SELECT customer_id FROM sales LIMIT 1)` | Error 1451: Cannot delete or update a parent row: a foreign key constraint fails (`pharmacy_db`.`sales`, CONSTRAINT `fk_sales_customer` FOREIGN KEY (`customer_id`) REFERENCES `customers` (`customer_id`) ON UPDATE CASCADE) |
| 34 | Delete an employee who served customers | `DELETE FROM employees WHERE employee_id = 6` | Error 1451: Cannot delete or update a parent row: a foreign key constraint fails (`pharmacy_db`.`sales`, CONSTRAINT `fk_sales_employee` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`employee_id`) ON UPDATE CASCADE) |

## ENUM

| # | Wrong input | SQL | What the database answers |
|---|---|---|---|
| 35 | Employee with the role 'Janitor' (not in the list) | `INSERT INTO employees (name, role, phone, hire_date) VALUES ('Wrong Role', 'Janitor', '0300-7000003', CURDATE())` | Error 1265: Data truncated for column 'role' at row 1 |
| 36 | Bill paid with 'Bitcoin' | `INSERT INTO sales (customer_id, employee_id, payment_method) VALUES (3, 6, 'Bitcoin')` | Error 1265: Data truncated for column 'payment_method' at row 1 |
| 37 | Purchase order with the status 'Lost' | `INSERT INTO purchase_orders (supplier_id, status) VALUES (1, 'Lost')` | Error 1265: Data truncated for column 'status' at row 1 |

## DATA TYPE

| # | Wrong input | SQL | What the database answers |
|---|---|---|---|
| 38 | Text ('abc') typed into a price column | `INSERT INTO products (name, category_id, unit_price) VALUES ('Text Price Medicine', 1, 'abc')` | Error 1366: Incorrect decimal value: 'abc' for column `pharmacy_db`.`products`.`unit_price` at row 1 |
| 39 | A 300-character category name (limit is 60) | `INSERT INTO categories (category_name) VALUES (REPEAT('x', 300))` | Error 1406: Data too long for column 'category_name' at row 1 |
| 40 | An impossible date (31 February) | `INSERT INTO purchase_orders (supplier_id, order_date) VALUES (1, '2026-02-31')` | Error 1292: Incorrect date value: '2026-02-31' for column `pharmacy_db`.`purchase_orders`.`order_date` at row 1 |

## TRIGGER

| # | Wrong input | SQL | What the database answers |
|---|---|---|---|
| 41 | A cashier registered as a pharmacist | `INSERT INTO pharmacists (employee_id, license_no) VALUES (6, 'PC-TEST-0001')` | Error 1644: Only employees with role Pharmacist can be stored in pharmacists |
| 42 | A pharmacist registered as a cashier | `INSERT INTO cashiers (employee_id, shift, counter_no) VALUES (2, 'Morning', 1)` | Error 1644: Only employees with role Cashier can be stored in cashiers |
| 43 | Re-opening a Received purchase order | `UPDATE purchase_orders SET status = 'Pending' WHERE po_id = 1` | Error 1644: A Received or Cancelled purchase order cannot change status |
| 44 | Adding stock to a Cancelled purchase order | `INSERT INTO purchase_orders (supplier_id, status) VALUES (1, 'Cancelled')`<br>`INSERT INTO stock_batches (product_id, po_id, batch_no, received_qty, expiry_date, cost_price) VALUES (1, LAST_INSERT_ID(), 'CANC-1', 10, '2031-01-01', 5)` | Error 1644: Cannot add stock to a cancelled purchase order |
| 45 | Receiving a batch that is already expired | `INSERT INTO stock_batches (product_id, po_id, batch_no, received_qty, expiry_date, cost_price) VALUES (1, 1, 'OLD-1', 10, '2000-01-01', 5)` | Error 1644: Batch is already expired on the purchase-order date |
| 46 | A Manager making a sale | `INSERT INTO sales (customer_id, employee_id) VALUES (3, 1)` | Error 1644: Only active pharmacists or cashiers can make a sale |
| 47 | An inactive cashier making a sale | `INSERT INTO sales (customer_id, employee_id) VALUES (3, 9)` | Error 1644: Only active pharmacists or cashiers can make a sale |
| 48 | Editing a sale line after the bill was made | `UPDATE sale_items SET quantity = quantity + 1 WHERE sale_id = 12 LIMIT 1` | Error 1644: Sale items cannot be updated; delete the line and add it again |
| 49 | Selling 100000 units when only a few are in stock | `INSERT INTO sales (customer_id, employee_id) VALUES (3, 6)`<br>`INSERT INTO sale_items (sale_id, product_id, quantity, unit_price) VALUES (LAST_INSERT_ID(), 7, 100000, 10)` | Error 1644: Insufficient stock: requested quantity exceeds sellable (unexpired) stock |
| 50 | Selling a medicine whose stock has all expired | `INSERT INTO sales (customer_id, employee_id) VALUES (3, 6)`<br>`INSERT INTO sale_items (sale_id, product_id, quantity, unit_price) VALUES (LAST_INSERT_ID(), 23, 1, 10)` | Error 1644: Insufficient stock: requested quantity exceeds sellable (unexpired) stock |

## PROCEDURE

| # | Wrong input | SQL | What the database answers |
|---|---|---|---|
| 51 | Checkout: 100000 units (not enough stock) | `CALL sp_checkout(3, 6, 'Cash', '[{"product_id":7,"qty":100000}]', @s)` | Error 1644: Insufficient stock: requested quantity exceeds sellable (unexpired) stock |
| 52 | Checkout: valid line + impossible line (all-or-nothing) | `CALL sp_checkout(3, 6, 'Cash', '[{"product_id":1,"qty":2},{"product_id":7,"qty":100000}]', @s)` | Error 1644: Insufficient stock: requested quantity exceeds sellable (unexpired) stock |
| 53 | Checkout: an empty bill | `CALL sp_checkout(3, 6, 'Cash', '[]', @s)` | Error 1644: A bill must contain at least one item |
| 54 | Checkout: unknown medicine (ID 999) | `CALL sp_checkout(3, 6, 'Cash', '[{"product_id":999,"qty":1}]', @s)` | Error 1644: Unknown product in bill |
| 55 | Checkout: payment method 'Bitcoin' | `CALL sp_checkout(3, 6, 'Bitcoin', '[{"product_id":1,"qty":1}]', @s)` | Error 1265: Data truncated for column 'payment_method' at row 1 |
| 56 | Checkout: sold by a Manager | `CALL sp_checkout(3, 1, 'Cash', '[{"product_id":1,"qty":1}]', @s)` | Error 1644: Only active pharmacists or cashiers can make a sale |
| 57 | Monthly report for month 13 | `CALL sp_monthly_report(2026, 13)` | Error 1644: Month must be 1-12 and year 2000-2100 |

## VALID (control)

| # | Wrong input | SQL | What the database answers |
|---|---|---|---|
| 58 | CONTROL: a correct new category | `INSERT INTO categories (category_name, description) VALUES ('Control Category', 'valid')` | Accepted (then rolled back) |
| 59 | CONTROL: a correct new medicine | `INSERT INTO products (name, category_id, unit_price, reorder_level) VALUES ('Control Medicine 100mg', 1, 99.50, 10)` | Accepted (then rolled back) |
| 60 | CONTROL: a correct price change | `UPDATE products SET unit_price = unit_price + 1 WHERE product_id = 1` | Accepted (then rolled back) |

## How to explain it in two sentences

The rules live **inside the database** (CHECK, NOT NULL, UNIQUE, PRIMARY/FOREIGN KEY, ENUM, triggers, transactions), so no program - the GUI, the Python menu, or a hand-typed SQL statement - can store bad data.
The application only translates the database's error into a friendly message.
