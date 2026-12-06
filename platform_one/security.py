"""Login sessions, access checks and CSRF protection.

Two kinds of account exist, as in the backend: passengers (users table) and
administrators (admins table). A session holds one or the other.
"""
import hmac
import secrets
from functools import wraps

from flask import abort, flash, g, redirect, request, session, url_for

from . import db


def current_user():
    """The logged-in passenger, or None."""
    if "user" in g.__dict__:
        return g.user
    user = None
    if session.get("kind") == "user" and session.get("id"):
        user = db.query("SELECT user_id, full_name, email, phone FROM users WHERE user_id = %s",
                        (session["id"],), one=True)
    g.user = user
    return user


def current_admin():
    """The logged-in administrator, or None."""
    if "admin" in g.__dict__:
        return g.admin
    admin = None
    if session.get("kind") == "admin" and session.get("id"):
        admin = db.query("SELECT admin_id, full_name, email FROM admins WHERE admin_id = %s",
                         (session["id"],), one=True)
    g.admin = admin
    return admin


def login_user_session(kind, ident):
    session.clear()
    session["kind"] = kind
    session["id"] = ident


def passenger_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_user() is None:
            if current_admin() is not None:
                abort(403)
            flash("Please log in to continue.", "info")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_admin() is None:
            if current_user() is not None:
                abort(403)
            flash("Please log in as an administrator.", "info")
            return redirect(url_for("auth.admin_login"))
        return view(*args, **kwargs)
    return wrapped


def home_url():
    if current_admin():
        return url_for("admin.overview")
    if current_user():
        return url_for("passenger.home")
    return url_for("auth.login")


# ---------- CSRF ----------
def csrf_token():
    token = session.get("_csrf")
    if not token:
        token = secrets.token_hex(16)
        session["_csrf"] = token
    return token


def check_csrf():
    if request.method in ("POST", "PUT", "DELETE", "PATCH"):
        sent = request.form.get("csrf_token", "")
        if not hmac.compare_digest(sent, session.get("_csrf", "")):
            abort(400, "Your session expired. Go back, refresh the page and try again.")
