"""Platform One: railway management system."""
from datetime import date, datetime, time, timedelta

from flask import Flask, flash, redirect, render_template, request, url_for

from . import db, security
from .config import Config
from .errors import ServiceError


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_pool(app.config)

    # ---- request hooks ----
    @app.before_request
    def _csrf():
        security.check_csrf()

    @app.context_processor
    def _inject():
        return {"csrf_token": security.csrf_token, "me": security.current_user(),
                "admin": security.current_admin(), "today": date.today()}

    @app.after_request
    def _headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Referrer-Policy", "same-origin")
        return resp

    # ---- template filters ----
    @app.template_filter("hhmm")
    def hhmm(value):
        if value is None:
            return "–"
        if isinstance(value, timedelta):
            total = int(value.total_seconds()) % 86400
            return f"{total // 3600:02d}:{(total % 3600) // 60:02d}"
        if isinstance(value, (time, datetime)):
            return value.strftime("%H:%M")
        return str(value)[:5]

    @app.template_filter("money")
    def money(value):
        return f"{float(value or 0):,.2f}"

    @app.template_filter("money0")
    def money0(value):
        return f"{float(value or 0):,.0f}"

    @app.template_filter("dmy")
    def dmy(value):
        return value.strftime("%d %b %Y") if value else "–"

    @app.template_filter("dmyhm")
    def dmyhm(value):
        return value.strftime("%d %b, %H:%M") if value else "–"

    @app.template_filter("ago")
    def ago(value):
        if not value:
            return "–"
        minutes = int((datetime.now() - value).total_seconds() // 60)
        if minutes < 1:
            return "just now"
        if minutes < 60:
            return f"{minutes} min ago"
        if minutes < 1440:
            return f"{minutes // 60} h ago"
        return f"{minutes // 1440} d ago"

    # ---- errors ----
    @app.errorhandler(ServiceError)
    def _service_error(err):
        flash(str(err), "bad")
        return redirect(request.referrer or url_for("auth.login"))

    @app.errorhandler(400)
    def _bad(err):
        return render_template("error.html", code=400, title="Request not accepted",
                               message=getattr(err, "description", "Bad request.")), 400

    @app.errorhandler(403)
    def _forbidden(err):
        return render_template("error.html", code=403, title="Not allowed",
                               message="Your account does not have access to this page."), 403

    @app.errorhandler(404)
    def _missing(err):
        return render_template("error.html", code=404, title="Page not found",
                               message="That page does not exist."), 404

    @app.errorhandler(500)
    def _crash(err):
        return render_template("error.html", code=500, title="Something went wrong",
                               message="The error has been logged. Please try again."), 500

    # ---- blueprints ----
    from .routes import admin, auth, passenger
    for module in (auth, passenger, admin):
        app.register_blueprint(module.bp)

    return app
