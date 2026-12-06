"""Administrator accounts: salted PBKDF2-SHA256 hashes in the table app_users (same scheme as the desktop app)."""
import hashlib
import hmac
import os
import re
import time

import db

ITERATIONS = 200_000
MAX_ATTEMPTS, LOCK_SECONDS = 5, 30
_failures = {}                     # username -> (count, locked_until)   (per worker process)


class AuthError(Exception):
    """Message is safe to show on the login page."""


def hash_password(password, iterations=ITERATIONS):
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"


def verify_password(password, stored):
    try:
        algo, iters, salt, digest = stored.split("$")
        if algo != "pbkdf2_sha256":
            return False
        test = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), int(iters))
        return hmac.compare_digest(test.hex(), digest)
    except (ValueError, AttributeError):
        return False


def validate_username(name):
    if not re.fullmatch(r"[A-Za-z0-9_.]{3,30}", name or ""):
        return "Username: 3-30 characters, letters, numbers, dot or underscore."


def validate_password(password, username=""):
    if len(password or "") < 8:
        return "Password must be at least 8 characters."
    if not (re.search(r"[A-Za-z]", password) and re.search(r"\d", password)):
        return "Password must contain letters and numbers."
    if username and password.lower() == username.lower():
        return "Password must not be the same as the username."


def signup_code():
    return os.environ.get("PHARMACY_SIGNUP_CODE") or None


def has_users():
    return bool(db.scalar("SELECT COUNT(*) FROM app_users"))


def create_account(username, password, full_name, code=None):
    err = validate_username(username) or validate_password(password, username)
    if err:
        raise AuthError(err)
    if signup_code() and has_users() and not hmac.compare_digest(str(code or ""), signup_code()):
        raise AuthError("Wrong registration code.")
    try:
        with db.tx(user="") as cur:               # the SIGNUP audit row is then logged under the new user name
            cur.execute("INSERT INTO app_users (username, password_hash, full_name) VALUES (%s, %s, %s)",
                        (username, hash_password(password), full_name or None))
    except Exception as e:
        if getattr(e, "pgcode", None) == "23505":
            raise AuthError("That username is already taken.")
        raise


def login(username, password):
    key = (username or "").lower()
    count, until = _failures.get(key, (0, 0))
    if until > time.time():
        raise AuthError(f"Too many wrong attempts. Try again in {int(until - time.time()) + 1} seconds.")
    row = db.one("SELECT user_id, username, password_hash, full_name, is_active FROM app_users WHERE lower(username) = lower(%s)", (username,))
    if not row or not row["is_active"] or not verify_password(password or "", row["password_hash"]):
        count += 1
        _failures[key] = (count, time.time() + LOCK_SECONDS if count >= MAX_ATTEMPTS else 0)
        raise AuthError("Wrong username or password.")
    _failures.pop(key, None)
    with db.tx(user=row["username"]) as cur:
        cur.execute("UPDATE app_users SET last_login = now() WHERE user_id = %s", (row["user_id"],))
    return row


def change_password(username, current, new):
    row = db.one("SELECT user_id, password_hash FROM app_users WHERE username = %s", (username,))
    if not row or not verify_password(current or "", row["password_hash"]):
        raise AuthError("Current password is wrong.")
    err = validate_password(new, username)
    if err:
        raise AuthError(err)
    with db.tx(user=username) as cur:
        cur.execute("UPDATE app_users SET password_hash = %s WHERE user_id = %s", (hash_password(new), row["user_id"]))
