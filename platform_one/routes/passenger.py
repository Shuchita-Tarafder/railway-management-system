"""Passenger pages: search, seats, payment, tickets, trains and stations."""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from .. import security
from ..errors import PaymentError, ServiceError
from ..services import booking, catalog, seats

bp = Blueprint("passenger", __name__, url_prefix="/passenger")
passenger_only = security.passenger_required


def _uid():
    return security.current_user()["user_id"]


@bp.route("/")
@passenger_only
def home():
    first, last = booking.booking_window()
    upcoming = [b for b in booking.list_bookings(_uid()) if b["can_cancel"]][:3]
    return render_template("passenger/home.html", stations=catalog.list_stations(), first=first, last=last,
                           upcoming=upcoming, form=request.args)


@bp.route("/search")
@passenger_only
def search():
    src, dst = request.args.get("source", type=int), request.args.get("destination", type=int)
    try:
        if not src or not dst:
            raise ServiceError("Choose where you are travelling from and to.")
        if src == dst:
            raise ServiceError("The departure and arrival stations must be different.")
        journey = booking.parse_journey_date(request.args.get("date"))
    except ServiceError as err:
        flash(str(err), "bad")
        return redirect(url_for("passenger.home", **request.args))
    stations = {s["station_id"]: s for s in catalog.list_stations()}
    if src not in stations or dst not in stations:
        abort(404)
    return render_template("passenger/search.html", results=catalog.search_schedules(src, dst, journey),
                           source=stations[src], destination=stations[dst], journey=journey)


def _journey_context(schedule_id, src, dst, day):
    journey = booking.parse_journey_date(day)
    schedule = catalog.get_schedule(schedule_id)
    stops = {s["station_id"]: s for s in catalog.get_schedule_stops(schedule_id)}
    if src not in stops or dst not in stops:
        raise ServiceError("This train does not stop at both stations.")
    return journey, schedule, stops[src], stops[dst]


@bp.route("/book/<int:schedule_id>")
@passenger_only
def book(schedule_id):
    src, dst = request.args.get("source", type=int), request.args.get("destination", type=int)
    try:
        journey, schedule, source, destination = _journey_context(schedule_id, src, dst, request.args.get("date", ""))
        coaches = seats.seat_map(schedule_id, journey, src, dst)
        per_seat = seats.journey_fare(schedule_id, src, dst)
    except ServiceError as err:
        flash(str(err), "bad")
        return redirect(url_for("passenger.home"))
    return render_template("passenger/book.html", schedule=schedule, coaches=coaches, journey=journey,
                           source=source, destination=destination, src_id=src, dst_id=dst, per_seat=per_seat)


def _payment_page(schedule_id, src, dst, day, seat_ids, status=200, amount=""):
    journey, schedule, source, destination = _journey_context(schedule_id, src, dst, day)
    q = booking.quote(schedule_id, src, dst, day, seat_ids)
    labels = seats.seat_labels(q["seat_ids"])
    return render_template("passenger/payment.html", schedule=schedule, journey=journey, source=source,
                           destination=destination, src_id=src, dst_id=dst, q=q, labels=labels,
                           methods=booking.PAYMENT_METHODS, amount=amount), status


@bp.route("/pay/<int:schedule_id>", methods=["POST"])
@passenger_only
def pay(schedule_id):
    f = request.form
    src, dst, day = f.get("source", type=int), f.get("destination", type=int), f.get("date", "")
    try:
        return _payment_page(schedule_id, src, dst, day, f.getlist("seat"))
    except ServiceError as err:
        flash(str(err), "bad")
        return redirect(url_for("passenger.book", schedule_id=schedule_id, source=src, destination=dst, date=day))


@bp.route("/confirm/<int:schedule_id>", methods=["POST"])
@passenger_only
def confirm(schedule_id):
    f = request.form
    src, dst, day = f.get("source", type=int), f.get("destination", type=int), f.get("date", "")
    seat_ids = f.getlist("seat")
    try:
        booking_id = booking.book_ticket(_uid(), schedule_id, src, dst, day, seat_ids,
                                         f.get("method"), f.get("amount"))
    except PaymentError as err:
        flash(str(err), "bad")
        try:
            return _payment_page(schedule_id, src, dst, day, seat_ids, status=400, amount=f.get("amount", ""))
        except ServiceError:
            return redirect(url_for("passenger.home"))
    except ServiceError as err:
        flash(str(err), "bad")
        return redirect(url_for("passenger.book", schedule_id=schedule_id, source=src, destination=dst, date=day))
    flash("Payment successful. Your ticket is confirmed.", "good")
    return redirect(url_for("passenger.ticket", booking_id=booking_id))


@bp.route("/bookings")
@passenger_only
def bookings():
    items = booking.list_bookings(_uid())
    return render_template("passenger/bookings.html", upcoming=[b for b in items if b["can_cancel"]],
                           past=[b for b in items if not b["can_cancel"]])


@bp.route("/ticket/<int:booking_id>")
@passenger_only
def ticket(booking_id):
    try:
        t = booking.get_ticket(booking_id, _uid())
    except ServiceError:
        abort(404)
    return render_template("passenger/ticket.html", t=t)


@bp.route("/cancel/<int:booking_id>", methods=["GET", "POST"])
@passenger_only
def cancel(booking_id):
    try:
        t = booking.get_ticket(booking_id, _uid())
    except ServiceError:
        abort(404)
    if request.method == "POST":
        booking.cancel_booking(booking_id, _uid())
        flash("Booking cancelled. The seats are free for other passengers.", "good")
        return redirect(url_for("passenger.bookings"))
    return render_template("passenger/cancel.html", t=t)


@bp.route("/trains")
@passenger_only
def trains():
    return render_template("passenger/trains.html", schedules=catalog.list_schedules(active_only=True),
                           trains=catalog.list_trains())


@bp.route("/trains/<int:schedule_id>")
@passenger_only
def train(schedule_id):
    try:
        schedule = catalog.get_schedule(schedule_id)
    except ServiceError:
        abort(404)
    return render_template("passenger/train.html", schedule=schedule, stops=catalog.get_schedule_stops(schedule_id))


@bp.route("/stations")
@passenger_only
def stations():
    return render_template("passenger/stations.html", stations=catalog.list_stations())
