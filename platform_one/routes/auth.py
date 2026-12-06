"""Login, registration, administrator login, logout and password change."""
from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from .. import security
from ..errors import ServiceError
from ..services import users

bp = Blueprint("auth", __name__)


def _safe_next(target):
    return target if target and target.startswith("/") and not target.startswith("//") else None


@bp.route("/")
def index():
    return redirect(security.home_url())


@bp.route("/login", methods=["GET", "POST"])
def login():
    if security.current_user() or security.current_admin():
        return redirect(security.home_url())
    if request.method == "POST":
        user = users.authenticate(request.form.get("email"), request.form.get("password"))
        if user is None:
            flash("Wrong email or password.", "bad")
            return render_template("auth/login.html", email=request.form.get("email", "")), 401
        security.login_user_session("user", user["user_id"])
        return redirect(_safe_next(request.args.get("next")) or url_for("passenger.home"))
    return render_template("auth/login.html", email="")


@bp.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if security.current_admin():
        return redirect(url_for("admin.overview"))
    if request.method == "POST":
        admin = users.authenticate_admin(request.form.get("email"), request.form.get("password"))
        if admin is None:
            flash("Wrong email or password.", "bad")
            return render_template("auth/admin_login.html", email=request.form.get("email", "")), 401
        security.login_user_session("admin", admin["admin_id"])
        return redirect(url_for("admin.overview"))
    return render_template("auth/admin_login.html", email="")


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        form = request.form
        if form.get("password") != form.get("confirm"):
            flash("The two passwords do not match.", "bad")
            return render_template("auth/register.html", form=form), 400
        try:
            users.create_user(form.get("full_name"), form.get("phone"), form.get("email"), form.get("password"))
        except ServiceError as err:
            flash(str(err), "bad")
            return render_template("auth/register.html", form=form), 400
        flash("Account created. You can log in now.", "good")
        return redirect(url_for("auth.login"))
    return render_template("auth/register.html", form={})


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


@bp.route("/account", methods=["GET", "POST"])
@security.passenger_required
def account():
    if request.method == "POST":
        form = request.form
        if form.get("new_password") != form.get("confirm"):
            flash("The new passwords do not match.", "bad")
        else:
            users.change_password(security.current_user()["user_id"], form.get("old_password"), form.get("new_password"))
            flash("Password updated.", "good")
        return redirect(url_for("auth.account"))
    return render_template("auth/account.html")
