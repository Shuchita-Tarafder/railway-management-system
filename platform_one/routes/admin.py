"""Administrator: trains, stations, schedules, fares and users."""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from .. import db, security
from ..errors import ServiceError
from ..services import catalog, users

bp = Blueprint("admin", __name__, url_prefix="/admin")
admin_only = security.admin_required


@bp.route("/")
@admin_only
def overview():
    totals = db.query(
        """SELECT (SELECT COUNT(*) FROM users) AS passengers,
                  (SELECT COUNT(*) FROM trains) AS trains,
                  (SELECT COUNT(*) FROM stations) AS stations,
                  (SELECT COUNT(*) FROM train_schedules WHERE is_active = TRUE) AS active_schedules,
                  (SELECT COUNT(*) FROM train_schedules) AS schedules,
                  (SELECT COUNT(*) FROM bookings WHERE booking_status = 'CONFIRMED') AS confirmed,
                  (SELECT COUNT(*) FROM bookings WHERE booking_status = 'CANCELLED') AS cancelled,
                  (SELECT COALESCE(SUM(total_fare), 0) FROM bookings WHERE booking_status = 'CONFIRMED') AS collected,
                  (SELECT COUNT(DISTINCT schedule_id) FROM schedule_segments WHERE fare <= 0) AS unpriced""", one=True)
    by_train = db.query(
        """SELECT t.train_name, COUNT(b.booking_id) AS bookings, COALESCE(SUM(b.seat_count), 0) AS seats,
                  COALESCE(SUM(b.total_fare), 0) AS collected
           FROM trains t LEFT JOIN train_schedules ts ON ts.train_id = t.train_id
           LEFT JOIN bookings b ON b.schedule_id = ts.schedule_id AND b.booking_status = 'CONFIRMED'
           GROUP BY t.train_id, t.train_name ORDER BY seats DESC, t.train_name""")
    return render_template("admin/overview.html", t=totals, by_train=by_train,
                           unpriced=[s for s in catalog.list_schedules() if s["unpriced"]][:6])


# ---- stations ----
@bp.route("/stations", methods=["GET", "POST"])
@admin_only
def stations():
    if request.method == "POST":
        catalog.add_station(request.form.get("station_name"), request.form.get("city"))
        flash("Station added.", "good")
        return redirect(url_for("admin.stations"))
    return render_template("admin/stations.html", stations=catalog.list_stations())


@bp.route("/stations/<int:station_id>/delete", methods=["POST"])
@admin_only
def delete_station(station_id):
    name = catalog.delete_station(station_id)
    flash(f"Station {name} deleted.", "good")
    return redirect(url_for("admin.stations"))


# ---- trains ----
@bp.route("/trains", methods=["GET", "POST"])
@admin_only
def trains():
    if request.method == "POST":
        f = request.form
        train_id = catalog.add_train(f.get("train_name"), f.get("coach_name"), f.get("total_seats"))
        flash("Train created. Add the rest of its coaches and its route next.", "good")
        return redirect(url_for("admin.train", train_id=train_id))
    return render_template("admin/trains.html", trains=catalog.list_trains())


@bp.route("/trains/<int:train_id>")
@admin_only
def train(train_id):
    try:
        t = catalog.get_train(train_id)
    except ServiceError:
        abort(404)
    return render_template("admin/train.html", train=t, coaches=catalog.list_coaches(train_id),
                           route=catalog.get_route(train_id), stations=catalog.list_stations(),
                           schedules=catalog.list_schedules(train_id=train_id))


@bp.route("/trains/<int:train_id>/delete", methods=["POST"])
@admin_only
def delete_train(train_id):
    name = catalog.delete_train(train_id)
    flash(f"Train {name} deleted.", "good")
    return redirect(url_for("admin.trains"))


@bp.route("/trains/<int:train_id>/coach", methods=["POST"])
@admin_only
def add_coach(train_id):
    catalog.add_coach(train_id, request.form.get("coach_name"), request.form.get("total_seats"))
    flash("Coach added with its seats.", "good")
    return redirect(url_for("admin.train", train_id=train_id))


@bp.route("/trains/<int:train_id>/stop", methods=["POST"])
@admin_only
def add_stop(train_id):
    catalog.add_route_stop(train_id, request.form.get("station_id"), request.form.get("stop_order"))
    flash("Station added to the route.", "good")
    return redirect(url_for("admin.train", train_id=train_id))


# ---- schedules ----
@bp.route("/schedules")
@admin_only
def schedules():
    return render_template("admin/schedules.html", schedules=catalog.list_schedules(), trains=catalog.list_trains())


@bp.route("/schedules/<int:schedule_id>")
@admin_only
def schedule(schedule_id):
    try:
        s = catalog.get_schedule(schedule_id)
    except ServiceError:
        abort(404)
    return render_template("admin/schedule.html", s=s, stops=catalog.get_schedule_stops(schedule_id))


@bp.route("/schedules/<int:schedule_id>/toggle", methods=["POST"])
@admin_only
def toggle_schedule(schedule_id):
    s = catalog.get_schedule(schedule_id)
    catalog.set_schedule_active(schedule_id, not s["is_active"])
    flash("Schedule " + ("deactivated." if s["is_active"] else "activated."), "good")
    return redirect(request.referrer or url_for("admin.schedules"))


@bp.route("/schedules/new", methods=["GET", "POST"])
@admin_only
def new_schedule():
    train_id = request.values.get("train_id", type=int)
    direction = request.values.get("direction", "FORWARD")
    if not train_id:
        flash("Choose a train first.", "bad")
        return redirect(url_for("admin.schedules"))
    train = catalog.get_train(train_id)
    stops = catalog.route_for_new_schedule(train_id, direction)
    if request.method == "POST":
        times = []
        for i in range(len(stops)):
            arr, dep = request.form.get(f"arr{i}") or None, request.form.get(f"dep{i}") or None
            if i == 0:
                arr = None
            if i == len(stops) - 1:
                dep = None
            if (i > 0 and not arr) or (i < len(stops) - 1 and not dep):
                raise ServiceError("Enter the arrival and departure times for every station.")
            times.append((arr, dep))
        schedule_id = catalog.add_schedule(train_id, request.form.get("schedule_name"), direction,
                                           request.form.get("train_number"), times)
        flash("Schedule created. Set its segment fares so passengers can book it.", "good")
        return redirect(url_for("admin.fares", schedule=schedule_id))
    return render_template("admin/new_schedule.html", train=train, stops=stops, direction=direction)


# ---- fares ----
@bp.route("/fares")
@admin_only
def fares():
    all_schedules = catalog.list_schedules()
    selected = request.args.get("schedule", type=int) or (all_schedules[0]["schedule_id"] if all_schedules else None)
    segments, current = [], None
    if selected:
        try:
            current = catalog.get_schedule(selected)
        except ServiceError:
            abort(404)
        segments = catalog.list_fares(selected)
    return render_template("admin/fares.html", schedules=all_schedules, current=current, segments=segments,
                           total=sum(s["fare"] for s in segments))


@bp.route("/fares/<int:segment_id>", methods=["POST"])
@admin_only
def update_fare(segment_id):
    catalog.update_fare(segment_id, request.form.get("fare"))
    flash("Fare updated.", "good")
    return redirect(url_for("admin.fares", schedule=request.form.get("schedule", type=int)))


# ---- users ----
@bp.route("/users")
@admin_only
def user_list():
    return render_template("admin/users.html", people=users.list_users())
