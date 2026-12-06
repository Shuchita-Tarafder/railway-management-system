"""Segment-based seat availability.

A journey is a run of consecutive segments between stops. A seat is free
for a journey only if no confirmed booking holds it on ANY of those
segments for that date, so the same seat can be sold to different
passengers on non-overlapping parts of the route.
"""
from .. import db
from ..errors import ServiceError


def resolve_journey(cur, schedule_id, source_station, destination_station):
    """Validate the journey. Returns (train_id, segment_ids, source_order, destination_order)."""
    cur.execute(
        "SELECT train_id FROM train_schedules WHERE schedule_id = %s AND is_active = TRUE",
        (schedule_id,),
    )
    schedule = cur.fetchone()
    if not schedule:
        raise ServiceError("This schedule was not found or is not running.")

    cur.execute(
        """SELECT tr.station_id, ss.stop_order
           FROM schedule_stops ss JOIN train_routes tr ON ss.route_id = tr.route_id
           WHERE ss.schedule_id = %s""",
        (schedule_id,),
    )
    orders = {row["station_id"]: row["stop_order"] for row in cur.fetchall()}
    src, dst = orders.get(source_station), orders.get(destination_station)
    if src is None or dst is None:
        raise ServiceError("This train does not stop at both stations.")
    if src >= dst:
        raise ServiceError("This train does not run in that direction.")

    cur.execute(
        """SELECT segment_id FROM schedule_segments
           WHERE schedule_id = %s AND segment_order >= %s AND segment_order < %s
           ORDER BY segment_order""",
        (schedule_id, src, dst),
    )
    segment_ids = [row["segment_id"] for row in cur.fetchall()]
    if len(segment_ids) != dst - src:
        raise ServiceError("The timetable for this journey is incomplete.")
    return schedule["train_id"], segment_ids, src, dst


def seat_map(schedule_id, journey_date, source_station, destination_station):
    """Every coach with all of its seats and whether each is taken.

    Returns a list of dicts: {coach_id, coach_name, free, seats:[{seat_id, number, taken}]}
    """
    with db.cursor() as cur:
        train_id, segment_ids, _, _ = resolve_journey(
            cur, schedule_id, source_station, destination_station
        )
        marks = ",".join(["%s"] * len(segment_ids))
        cur.execute(
            f"""SELECT s.seat_id, s.seat_number, c.coach_id, c.coach_name,
                       EXISTS (
                           SELECT 1
                           FROM booking_seat_segments bss
                           JOIN booking_seats bs ON bss.booking_seat_id = bs.booking_seat_id
                           JOIN bookings b ON bs.booking_id = b.booking_id
                           WHERE bss.seat_id = s.seat_id
                             AND bss.segment_id IN ({marks})
                             AND bss.journey_date = %s
                             AND b.booking_status = 'CONFIRMED'
                       ) AS taken
                FROM seats s JOIN coaches c ON s.coach_id = c.coach_id
                WHERE c.train_id = %s
                ORDER BY c.coach_id, s.seat_number""",
            segment_ids + [journey_date, train_id],
        )
        rows = cur.fetchall()

    coaches = {}
    for row in rows:
        coach = coaches.setdefault(row["coach_id"], {
            "coach_id": row["coach_id"], "coach_name": row["coach_name"],
            "free": 0, "seats": [],
        })
        taken = bool(row["taken"])
        coach["seats"].append({"seat_id": row["seat_id"], "number": row["seat_number"], "taken": taken})
        if not taken:
            coach["free"] += 1
    return list(coaches.values())


def free_seat_counts(schedule_id, journey_date, source_station, destination_station):
    """(free, total) seats for a journey."""
    coaches = seat_map(schedule_id, journey_date, source_station, destination_station)
    return (sum(c["free"] for c in coaches), sum(len(c["seats"]) for c in coaches))


def journey_fare(schedule_id, source_station, destination_station):
    """Fare for one seat: the sum of the fares of every segment travelled."""
    from decimal import Decimal
    with db.cursor() as cur:
        _, segment_ids, _, _ = resolve_journey(cur, schedule_id, source_station, destination_station)
        marks = ",".join(["%s"] * len(segment_ids))
        cur.execute(f"SELECT COALESCE(SUM(fare), 0) AS total FROM schedule_segments WHERE segment_id IN ({marks})",
                    segment_ids)
        return Decimal(str(cur.fetchone()["total"]))


def seat_labels(seat_ids):
    """'KA-4, KA-5' style labels for a list of seat ids."""
    if not seat_ids:
        return ""
    marks = ",".join(["%s"] * len(seat_ids))
    rows = db.query(
        f"""SELECT c.coach_name, s.seat_number FROM seats s JOIN coaches c ON s.coach_id = c.coach_id
            WHERE s.seat_id IN ({marks}) ORDER BY c.coach_id, s.seat_number""", list(seat_ids))
    return ", ".join(f"{r['coach_name']}-{r['seat_number']}" for r in rows)
