"""Accounts: passengers (users table) and administrators (admins table).

The backend stores plain-text passwords. This module accepts those old
values once and replaces them with a salted hash the first time the person
logs in, so existing accounts keep working.
"""
import re

from mysql.connector import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from .. import db
from ..errors import ServiceError

EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
_HASH_PREFIXES = ("scrypt:", "pbkdf2:")


def _verify(stored, given):
    """Return (ok, needs_rehash)."""
    given = given or ""
    if stored.startswith(_HASH_PREFIXES):
        return check_password_hash(stored, given), False
    return (stored == given and given != ""), True      # legacy plain text


def _check_password(password):
    if len(password) < 8:
        raise ServiceError("Password must be at least 8 characters.")


def create_user(full_name, phone, email, password):
    full_name = (full_name or "").strip()
    phone = (phone or "").strip()
    email = (email or "").strip().lower()
    if len(full_name) < 2:
        raise ServiceError("Enter your full name.")
    if not re.fullmatch(r"\d{11}", phone):
        raise ServiceError("Phone number must be exactly 11 digits.")
    if not EMAIL_RE.fullmatch(email):
        raise ServiceError("Enter a valid email address.")
    _check_password(password or "")
    try:
        user_id, _ = db.execute(
            "INSERT INTO users (full_name, phone, email, password) VALUES (%s, %s, %s, %s)",
            (full_name, phone, email, generate_password_hash(password)),
        )
    except IntegrityError:
        raise ServiceError("An account with this email or phone number already exists.")
    return user_id


def authenticate(email, password):
    """Passenger login. Returns {user_id, full_name} or None."""
    row = db.query("SELECT user_id, full_name, password FROM users WHERE email = %s",
                   ((email or "").strip().lower(),), one=True)
    if not row:
        return None
    ok, rehash = _verify(row["password"], password)
    if not ok:
        return None
    if rehash:
        db.execute("UPDATE users SET password = %s WHERE user_id = %s",
                   (generate_password_hash(password), row["user_id"]))
    return {"user_id": row["user_id"], "full_name": row["full_name"]}


def authenticate_admin(email, password):
    """Admin login. Returns {admin_id, full_name} or None."""
    row = db.query("SELECT admin_id, full_name, password FROM admins WHERE email = %s",
                   ((email or "").strip().lower(),), one=True)
    if not row:
        return None
    ok, rehash = _verify(row["password"], password)
    if not ok:
        return None
    if rehash:
        db.execute("UPDATE admins SET password = %s WHERE admin_id = %s",
                   (generate_password_hash(password), row["admin_id"]))
    return {"admin_id": row["admin_id"], "full_name": row["full_name"]}


def change_password(user_id, old_password, new_password):
    row = db.query("SELECT password FROM users WHERE user_id = %s", (user_id,), one=True)
    if not row:
        raise ServiceError("Account not found.")
    if not _verify(row["password"], old_password)[0]:
        raise ServiceError("Your current password is incorrect.")
    _check_password(new_password or "")
    if old_password == new_password:
        raise ServiceError("Choose a new password that is different from the current one.")
    db.execute("UPDATE users SET password = %s WHERE user_id = %s",
               (generate_password_hash(new_password), user_id))


def list_users():
    return db.query(
        """SELECT u.user_id, u.full_name, u.phone, u.email, u.created_at,
                  (SELECT COUNT(*) FROM bookings b WHERE b.user_id = u.user_id) AS bookings
           FROM users u ORDER BY u.user_id""")
