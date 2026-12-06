# Put PharmaCare on the internet (free) - easy steps

> **What was actually used:** GitHub + Neon (database) + **Vercel** (website, free, no card). Render and Hugging Face Docker now ask for a card or payment in some regions.
> Vercel steps: New Project -> import the repo -> Root Directory `web_app` -> add `DATABASE_URL`, `SECRET_KEY`, `PHARMACY_SIGNUP_CODE` -> Deploy.
> (Static files are served from `web_app/public/static`, as Vercel requires.)

You will use three free services. No credit card is needed for any of them (check at sign-up):
**GitHub** (keeps the code) -> **Neon** (the PostgreSQL database) -> **Render** (runs the website).
Result: a link like `https://pharmacare-xxxx.onrender.com` that anyone can open.

> Why PostgreSQL and not MySQL? Free hosting for MySQL with triggers no longer exists (Aiven stopped its free MySQL in Nov 2026), but your
> project already has a tested PostgreSQL version (Week 16). The desktop app stays on MySQL; the website runs on the PostgreSQL port.

## Step 1 - Put the project on GitHub (5 min)
1. Install **Git for Windows** (git-scm.com) if you do not have it.
2. On github.com click **New repository**, name it `pharmacy-inventory-system`, **Public**, do NOT tick "Add a README". Create it.
3. In Command Prompt:
```
cd C:\path\to\pharmacy_project
git init
git add .
git commit -m "Pharmacy Inventory and Sales Management System"
git branch -M main
git remote add origin https://github.com/saadain-seecs/pharmacy-inventory-system.git
git push -u origin main
```
(Sign in when the browser window opens.) The file `.gitignore` keeps your private settings out.

## Step 2 - Create the database on Neon (5 min)
1. Go to **neon.com** -> Sign up (you can use your GitHub login).
2. **Create project** -> name `pharmacare` -> region **Singapore** (closest to Pakistan) -> Create.
3. Click **Connect**. Turn **OFF** "Connection pooling". Copy the **connection string**
   (starts with `postgresql://`, ends with `?sslmode=require`). Keep it secret - it contains the password.

## Step 3 - Fill the database with the tables and sample data (2 min)
In Command Prompt (replace the long text with YOUR Neon string, no quotes):
```
cd C:\path\to\pharmacy_project\web_app
pip install psycopg2-binary
set DATABASE_URL=postgresql://USER:PASSWORD@ep-something.neon.tech/neondb?sslmode=require
python setup_db.py
```
You must see: `Done. products=41, sales=56, audit_log=0 ...`

## Step 4 - Start the website on Render (5-10 min)
1. Go to **render.com** -> Sign up with GitHub.
2. **New +** -> **Web Service** -> connect your repository `pharmacy-inventory-system`.
3. Fill in exactly:
   * **Root Directory:** `web_app`
   * **Runtime:** Python 3
   * **Build Command:** `pip install -r requirements.txt`
   * **Start Command:** `gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --timeout 120`
   * **Instance Type:** Free
4. **Environment Variables** (Add each):
   * `DATABASE_URL` = your Neon connection string
   * `SECRET_KEY` = any long random text (e.g. 40 random letters and numbers)
   * `PHARMACY_SIGNUP_CODE` = a secret word you choose (needed to create more admin accounts)
   * `PYTHON_VERSION` = `3.12.7`
5. **Create Web Service**. Wait until the log says "Your service is live". Open the link at the top.

(Shortcut: the file `render.yaml` in the project describes the same settings - New + -> Blueprint.)

## Step 5 - First use
1. Open your link. The very first visit shows **Create admin account** - make yours (no code needed for the first one).
2. Later visitors use **Sign in**, or **Create account** with your registration code.
3. Try: a bill in **Sales & Billing**, then **Audit Log**, then **Constraint Tester -> Run all 60 tests**.

## Things to know (free plans)
* Render's free site **sleeps after 15 minutes without visitors**; the next visit takes about a minute to wake up. Open it a few minutes before your viva.
* Neon's free database also pauses when idle and wakes in a moment. Free plans have monthly limits - plenty for a demo.
* **Never** put the Neon string or passwords in GitHub. Only in Render's Environment settings.
* Reset the demo data any time: run `python setup_db.py` again (this also deletes the admin accounts).
* Anyone with the registration code can become an admin. Share the link freely, share the code only with your teacher/group.
* Add the link to your GitHub repository description and to the report.
