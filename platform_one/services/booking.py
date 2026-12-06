"""Booking, cancelling and viewing tickets."""
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

from flask import current_app
from mysql.connector import IntegrityError

from .. import db
from ..errors import PaymentError, ServiceError
from .seats import resolve_journey

PAYMENT_METHODS = ("bKash", "Nagad")


def booking_window():
    """(first, last) bookable journey dates: tomorrow through N days ahead."""
    days = current_app.config["BOOKING_WINDOW_DAYS"]
    today = date.today()
    return today + timedelta(days=1), today + timedelta(days=days)


def parse_journey_date(value):
    try:
        journey = date.fromisoformat((value or "").strip())
    except ValueError:
        raise ServiceError("Enter the journey date as YYYY-MM-DD.")
    first, last = booking_window()
    if journey < first:
        raise ServiceError("Past dates and today cannot be booked. Choose tomorrow or later.")
    if journey > last:
        raise ServiceError(f"Booking opens {current_app.config['BOOKING_WINDOW_DAYS']} days ahead. "
                           f"The latest date you can choose is {last.strftime('%d %b %Y')}.")
    return journey


def _clean_seats(seat_ids):
    try:
        seat_ids = list(dict.fromkeys(int(x) for x in seat_ids))
    except (TypeError, ValueError):
        raise ServiceError("Invalid seat selection.")
    if not seat_ids:
        raise ServiceError("Select at least one seat.")
    return seat_ids


def quote(schedule_id, source_station, destination_station, journey_date, seat_ids):
    """Fare for a selection (no locks, no booking). Returns dict with per-seat and total fare."""
    from .seats import journey_fare
    journey = parse_journey_date(journey_date) if isinstance(journey_date, str) else journey_date
    seat_ids = _clean_seats(seat_ids)
    per_seat = journey_fare(schedule_id, source_station, destination_station)
    if per_seat <= 0:
        raise ServiceError("Fare has not been configured for this journey yet.")
    return {"journey": journey, "seat_ids": seat_ids, "per_seat": per_seat, "total": per_seat * len(seat_ids)}


def book_ticket(user_id, schedule_id, source_station, destination_station, journey_date, seat_ids,
                payment_method, paid_amount):
    """Pay and book in one transaction. Returns the new booking_id.

    Seats are locked, checked against every segment of the journey, the
    payment is validated (method and exact amount), and only then is the
    booking written, so two people can never hold the same seat.
    """
    journey_date = parse_journey_date(journey_date) if isinstance(journey_date, str) else journey_date
    seat_ids = _clean_seats(seat_ids)
    if payment_method not in PAYMENT_METHODS:
        raise PaymentError("Choose bKash or Nagad.")
    try:
        paid = Decimal(str(paid_amount).strip())
    except (InvalidOperation, ValueError):
        raise PaymentError("Enter the payment amount as a number.")

    try:
        with db.transaction() as cur:
            cur.execute("SELECT user_id FROM users WHERE user_id = %s", (user_id,))
            if not cur.fetchone():
                raise ServiceError("Account not found.")

            # lock the schedule row, then resolve the journey segments
            cur.execute("SELECT train_id FROM train_schedules "
                        "WHERE schedule_id = %s AND is_active = TRUE FOR UPDATE", (schedule_id,))
            if not cur.fetchone():
                raise ServiceError("This schedule was not found or is not running.")
            train_id, segment_ids, src_order, dst_order = resolve_journey(
                cur, schedule_id, source_station, destination_station)

            # fare = sum of the fares of every segment travelled, per seat
            seg_marks0 = ",".join(["%s"] * len(segment_ids))
            cur.execute(f"SELECT COALESCE(SUM(fare), 0) AS f FROM schedule_segments WHERE segment_id IN ({seg_marks0})",
                        segment_ids)
            per_seat = Decimal(str(cur.fetchone()["f"]))
            if per_seat <= 0:
                raise ServiceError("Fare has not been configured for this journey yet.")
            total_fare = per_seat * len(seat_ids)

            # lock the chosen seats and make sure they belong to this train
            marks = ",".join(["%s"] * len(seat_ids))
            cur.execute(
                f"""SELECT s.seat_id, c.coach_name, s.seat_number
                    FROM seats s JOIN coaches c ON s.coach_id = c.coach_id
                    WHERE c.train_id = %s AND s.seat_id IN ({marks})
                    ORDER BY s.seat_id FOR UPDATE""",
                [train_id] + seat_ids,
            )
            chosen = cur.fetchall()
            if len(chosen) != len(seat_ids):
                raise ServiceError("One or more selected seats do not belong to this train.")

            # is any chosen seat already held on any segment of this journey?
            seg_marks = ",".join(["%s"] * len(segment_ids))
            cur.execute(
                f"""SELECT DISTINCT bss.seat_id
                    FROM booking_seat_segments bss
                    JOIN booking_seats bs ON bss.booking_seat_id = bs.booking_seat_id
                    JOIN bookings b ON bs.booking_id = b.booking_id
                    WHERE bss.seat_id IN ({marks}) AND bss.segment_id IN ({seg_marks})
                      AND bss.journey_date = %s AND b.booking_status = 'CONFIRMED'""",
                seat_ids + segment_ids + [journey_date],
            )
            taken = {row["seat_id"] for row in cur.fetchall()}
            if taken:
                labels = ", ".join(f"{s['coach_name']}-{s['seat_number']}" for s in chosen if s["seat_id"] in taken)
                raise ServiceError(f"Sorry, {labels} was just booked by someone else. Please choose again.")

            # payment: the amount must match the bill exactly
            if paid != total_fare:
                raise PaymentError(f"Incorrect payment amount. The required amount is \u09f3 {total_fare:.2f}.")

            cur.execute(
                """INSERT INTO bookings (user_id, schedule_id, source_stop_id, destination_stop_id,
                                         journey_date, seat_count, total_fare, payment_method, booking_status)
                   SELECT %s, %s, a.schedule_stop_id, b.schedule_stop_id, %s, %s, %s, %s, 'CONFIRMED'
                   FROM schedule_stops a JOIN schedule_stops b ON b.schedule_id = a.schedule_id
                   WHERE a.schedule_id = %s AND a.stop_order = %s AND b.stop_order = %s""",
                (user_id, schedule_id, journey_date, len(seat_ids), total_fare, payment_method,
                 schedule_id, src_order, dst_order),
            )
            if cur.rowcount != 1:
                raise ServiceError("Could not create the booking. Please try again.")
            booking_id = cur.lastrowid

            for seat in chosen:
                cur.execute("INSERT INTO booking_seats (booking_id, seat_id) VALUES (%s, %s)",
                            (booking_id, seat["seat_id"]))
                booking_seat_id = cur.lastrowid
                for segment_id in segment_ids:
                    cur.execute(
                        "INSERT INTO booking_seat_segments (booking_seat_id, seat_id, segment_id, journey_date) "
                        "VALUES (%s, %s, %s, %s)",
                        (booking_seat_id, seat["seat_id"], segment_id, journey_date),
                    )
        return booking_id
    except IntegrityError:
        # the database's unique key is the last line of defence against a double booking
        raise ServiceError("One of those seats was just booked by someone else. Please choose again.")


def cancel_booking(booking_id, user_id):
    with db.transaction() as cur:
        cur.execute(
            "SELECT booking_status, journey_date FROM bookings "
            "WHERE booking_id = %s AND user_id = %s FOR UPDATE", (booking_id, user_id))
        booking = cur.fetchone()
        if not booking:
            raise ServiceError("Booking not found.")
        if booking["booking_status"] == "CANCELLED":
            raise ServiceError("This booking has already been cancelled.")
        if booking["journey_date"] < date.today():
            raise ServiceError("A journey that has already happened cannot be cancelled.")
        # free the seats for other passengers, then mark the booking
        cur.execute(
            """DELETE bss FROM booking_seat_segments bss
               JOIN booking_seats bs ON bss.booking_seat_id = bs.booking_seat_id
               WHERE bs.booking_id = %s""", (booking_id,))
        cur.execute("UPDATE bookings SET booking_status = 'CANCELLED' WHERE booking_id = %s", (booking_id,))


_TICKET_SQL = """
    SELECT b.booking_id, b.user_id, u.full_name AS passenger_name, b.schedule_id,
           t.train_name, ts.train_number, ts.schedule_name, ts.direction,
           sa.station_id AS source_id, sa.station_name AS source, ssa.departure_time,
           sb.station_id AS destination_id, sb.station_name AS destination, ssb.arrival_time,
           b.booking_date, b.journey_date, b.seat_count, b.booking_status, b.total_fare, b.payment_method,
           (SELECT GROUP_CONCAT(CONCAT(c.coach_name, '-', s.seat_number)
                                ORDER BY c.coach_id, s.seat_number SEPARATOR ', ')
              FROM booking_seats bs JOIN seats s ON bs.seat_id = s.seat_id
              JOIN coaches c ON s.coach_id = c.coach_id
             WHERE bs.booking_id = b.booking_id) AS seats
    FROM bookings b
    JOIN users u ON b.user_id = u.user_id
    JOIN train_schedules ts ON b.schedule_id = ts.schedule_id
    JOIN trains t ON ts.train_id = t.train_id
    JOIN schedule_stops ssa ON ssa.schedule_stop_id = b.source_stop_id
    JOIN train_routes ra ON ra.route_id = ssa.route_id
    JOIN stations sa ON sa.station_id = ra.station_id
    JOIN schedule_stops ssb ON ssb.schedule_stop_id = b.destination_stop_id
    JOIN train_routes rb ON rb.route_id = ssb.route_id
    JOIN stations sb ON sb.station_id = rb.station_id
"""


def get_ticket(booking_id, user_id):
    """One ticket, only if it belongs to this user."""
    row = db.query(_TICKET_SQL + " WHERE b.booking_id = %s AND b.user_id = %s", (booking_id, user_id), one=True)
    if not row:
        raise ServiceError("Ticket not found.")
    row["can_cancel"] = row["booking_status"] == "CONFIRMED" and row["journey_date"] >= date.today()
    row["per_seat"] = (row["total_fare"] / row["seat_count"]) if row["seat_count"] else row["total_fare"]
    return row


def list_bookings(user_id):
    rows = db.query(_TICKET_SQL + " WHERE b.user_id = %s ORDER BY b.journey_date DESC, b.booking_id DESC", (user_id,))
    today = date.today()
    for row in rows:
        row["can_cancel"] = row["booking_status"] == "CONFIRMED" and row["journey_date"] >= today
    return rows
