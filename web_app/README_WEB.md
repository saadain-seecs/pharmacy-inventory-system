# PharmaCare WEB - the same pharmacy system as a website

Flask + PostgreSQL. It uses the **PostgreSQL version of the database** (`postgres/pg_01 ... pg_03`) plus `pg_06_web_extras.sql`
(admin accounts + audit triggers). Every business rule stays in the database - constraints, triggers, `sp_checkout`, `sp_receive_stock` -
the pages only show the database's answers. (The desktop app in `gui_app/` keeps using MySQL.)

Pages: Dashboard, Sales & Billing, Medicines, Categories, Suppliers, Purchases, Stock, Expiry, Customers, Staff, Reports,
**Audit Log**, **Constraint Tester** (60 wrong inputs + your own SQL box, always rolled back), Sign in / **Create account**, Change password.

## Run it on your own computer (needs PostgreSQL 14+)
```
cd web_app
pip install -r requirements.txt
set DATABASE_URL=postgresql://postgres:YOURPASSWORD@localhost/pharmacy_db        (Linux/Mac: export ...)
python setup_db.py          # creates all tables, triggers, procedures, sample data, audit triggers
python app.py               # open http://127.0.0.1:5000
```
`setup_db.py` drops and re-creates the pharmacy tables of the database in `DATABASE_URL` - use an empty database.
Put it on the internet: see `../DEPLOY_WEB.md`.

## Settings (environment variables)
| Name | Meaning |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string (required) |
| `SECRET_KEY` | long random text that signs the login cookie (set it in production) |
| `PHARMACY_SIGNUP_CODE` | if set, "Create account" also asks for this code (the very first account never needs it) |

## Security notes (honest list)
* Passwords: salted PBKDF2-SHA256 hashes; 5 wrong tries lock a username for 30 s (counted per server process).
* Forms carry a CSRF token; SQL is always parameterised (table/column names come from the database catalog, never from the user).
* Anyone who can create an account is an administrator who can delete data. On a public site set `PHARMACY_SIGNUP_CODE`, and re-run `setup_db.py` to reset the demo data.
* The Constraint Tester accepts one INSERT/UPDATE/DELETE and always rolls it back; an 8-second statement timeout protects the server.

## Tests
```
set DATABASE_URL=...           # a database loaded by setup_db.py (the test cleans up after itself)
python tests/test_web.py       # 96 checks: login/sign-up, CSRF, every page, CRUD, rules, sales, purchases, reports, audit, tester
```
Tested on PostgreSQL 16 with Flask's test client and gunicorn + a real browser (Playwright). Not tested on Render/Neon themselves.
