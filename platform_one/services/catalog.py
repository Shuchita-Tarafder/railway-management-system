"""Stations, trains, coaches, routes, schedules and fares."""
from decimal import Decimal, InvalidOperation

from mysql.connector import IntegrityError

from .. import db
from ..errors import ServiceError
from . import seats


# ---------- stations ----------
def list_stations():
    return db.query("SELECT station_id, station_name, city FROM stations ORDER BY station_name")


def add_station(station_name, city):
    station_name, city = (station_name or "").strip(), (city or "").strip()
    if not station_name or not city:
        raise ServiceError("Enter both the station name and the city.")
    if db.query("SELECT 1 FROM stations WHERE station_name = %s AND city = %s", (station_name, city), one=True):
        raise ServiceError("That station already exists.")
    db.execute("INSERT INTO stations (station_name, city) VALUES (%s, %s)", (station_name, city))


def delete_station(station_id):
    row = db.query("SELECT station_name FROM stations WHERE station_id = %s", (station_id,), one=True)
    if not row:
        raise ServiceError("Station not found.")
    used = db.query("SELECT COUNT(*) AS n FROM train_routes WHERE station_id = %s", (station_id,), one=True)["n"]
    if used:
        raise ServiceError(f"Cannot delete {row['station_name']}: it is on the route of {used} train stop(s).")
    db.execute("DELETE FROM stations WHERE station_id = %s", (station_id,))
    return row["station_name"]


# ---------- trains and coaches ----------
def list_trains():
    return db.query(
        """SELECT t.train_id, t.train_name,
                  (SELECT GROUP_CONCAT(ts.train_number ORDER BY ts.train_number SEPARATOR ', ')
                     FROM train_schedules ts WHERE ts.train_id = t.train_id) AS numbers,
                  (SELECT COUNT(*) FROM coaches c WHERE c.train_id = t.train_id) AS coach_count,
                  (SELECT COUNT(*) FROM seats s JOIN coaches c ON s.coach_id = c.coach_id
                    WHERE c.train_id = t.train_id) AS total_seats,
                  (SELECT COUNT(*) FROM train_routes r WHERE r.train_id = t.train_id) AS stop_count,
                  (SELECT COUNT(*) FROM train_schedules ts WHERE ts.train_id = t.train_id) AS schedule_count
           FROM trains t ORDER BY t.train_id""")


def get_train(train_id):
    train = db.query("SELECT train_id, train_name FROM trains WHERE train_id = %s", (train_id,), one=True)
    if not train:
        raise ServiceError("Train not found.")
    return train


def _seat_count(value):
    try:
        n = int(value)
    except (TypeError, ValueError):
        raise ServiceError("Number of seats must be a whole number.")
    if not 1 <= n <= 200:
        raise ServiceError("A coach must have between 1 and 200 seats.")
    return n


def add_train(train_name, first_coach, first_coach_seats):
    """The database requires total_seats > 0, so a train is created together with its first coach."""
    train_name = (train_name or "").strip()
    coach_name = (first_coach or "").strip().upper()
    if len(train_name) < 3:
        raise ServiceError("Enter the train name.")
    if not coach_name:
        raise ServiceError("Enter the name of the first coach.")
    seat_total = _seat_count(first_coach_seats)
    with db.transaction() as cur:
        cur.execute("INSERT INTO trains (train_name, total_seats) VALUES (%s, %s)", (train_name, seat_total))
        train_id = cur.lastrowid
        _insert_coach(cur, train_id, coach_name, seat_total)
    return train_id


def _insert_coach(cur, train_id, coach_name, seat_total):
    cur.execute("INSERT INTO coaches (train_id, coach_name, total_seats) VALUES (%s, %s, %s)",
                (train_id, coach_name, seat_total))
    coach_id = cur.lastrowid
    cur.executemany("INSERT INTO seats (coach_id, seat_number) VALUES (%s, %s)",
                    [(coach_id, n) for n in range(1, seat_total + 1)])
    cur.execute("UPDATE trains SET total_seats = (SELECT SUM(total_seats) FROM coaches WHERE train_id = %s) "
                "WHERE train_id = %s", (train_id, train_id))
    return coach_id


def delete_train(train_id):
    train = get_train(train_id)
    schedules = db.query("SELECT COUNT(*) AS n FROM train_schedules WHERE train_id = %s", (train_id,), one=True)["n"]
    coaches = db.query("SELECT COUNT(*) AS n FROM coaches WHERE train_id = %s", (train_id,), one=True)["n"]
    if schedules or coaches:
        raise ServiceError(f"Cannot delete {train['train_name']}: it has {schedules} schedule(s) and "
                           f"{coaches} coach(es). Delete or manage those records first.")
    db.execute("DELETE FROM trains WHERE train_id = %s", (train_id,))
    return train["train_name"]


def list_coaches(train_id):
    return db.query(
        """SELECT c.coach_id, c.coach_name, c.total_seats,
                  (SELECT COUNT(*) FROM seats s WHERE s.coach_id = c.coach_id) AS created_seats
           FROM coaches c WHERE c.train_id = %s ORDER BY c.coach_id""", (train_id,))


def add_coach(train_id, coach_name, total_seats):
    coach_name = (coach_name or "").strip().upper()
    if not coach_name:
        raise ServiceError("Enter the coach name.")
    seat_total = _seat_count(total_seats)
    get_train(train_id)
    try:
        with db.transaction() as cur:
            return _insert_coach(cur, train_id, coach_name, seat_total)
    except IntegrityError:
        raise ServiceError(f"This train already has a coach named {coach_name}.")


# ---------- routes ----------
def get_route(train_id):
    return db.query(
        """SELECT r.route_id, r.stop_order, s.station_id, s.station_name, s.city
           FROM train_routes r JOIN stations s ON r.station_id = s.station_id
           WHERE r.train_id = %s ORDER BY r.stop_order""", (train_id,))


def add_route_stop(train_id, station_id, stop_order):
    try:
        station_id, stop_order = int(station_id), int(stop_order)
    except (TypeError, ValueError):
        raise ServiceError("Choose a station and a stop order.")
    if stop_order <= 0:
        raise ServiceError("Stop order must be greater than zero.")
    get_train(train_id)
    if not db.query("SELECT 1 FROM stations WHERE station_id = %s", (station_id,), one=True):
        raise ServiceError("Station not found.")
    if db.query("SELECT 1 FROM train_routes WHERE train_id = %s AND station_id = %s", (train_id, station_id), one=True):
        raise ServiceError("This station is already on the train's route.")
    if db.query("SELECT 1 FROM train_routes WHERE train_id = %s AND stop_order = %s", (train_id, stop_order), one=True):
        raise ServiceError("That stop order is already used. Pick the next free number.")
    db.execute("INSERT INTO train_routes (train_id, station_id, stop_order) VALUES (%s, %s, %s)",
               (train_id, station_id, stop_order))


# ---------- schedules ----------
_SCHEDULE_LIST = """
    SELECT ts.schedule_id, ts.train_id, t.train_name, ts.train_number, ts.schedule_name,
           ts.direction, ts.is_active,
           (SELECT st.station_name FROM schedule_stops ss JOIN train_routes r ON ss.route_id = r.route_id
              JOIN stations st ON r.station_id = st.station_id
             WHERE ss.schedule_id = ts.schedule_id ORDER BY ss.stop_order ASC LIMIT 1) AS origin,
           (SELECT st.station_name FROM schedule_stops ss JOIN train_routes r ON ss.route_id = r.route_id
              JOIN stations st ON r.station_id = st.station_id
             WHERE ss.schedule_id = ts.schedule_id ORDER BY ss.stop_order DESC LIMIT 1) AS terminus,
           (SELECT ss.departure_time FROM schedule_stops ss
             WHERE ss.schedule_id = ts.schedule_id ORDER BY ss.stop_order ASC LIMIT 1) AS first_departure,
           (SELECT COUNT(*) FROM schedule_segments sg WHERE sg.schedule_id = ts.schedule_id AND sg.fare <= 0) AS unpriced
    FROM train_schedules ts JOIN trains t ON ts.train_id = t.train_id
"""


def list_schedules(active_only=False, train_id=None):
    where, args = [], []
    if active_only:
        where.append("ts.is_active = TRUE")
    if train_id:
        where.append("ts.train_id = %s")
        args.append(train_id)
    clause = ("WHERE " + " AND ".join(where)) if where else ""
    return db.query(f"{_SCHEDULE_LIST} {clause} ORDER BY t.train_name, ts.direction", args)


def get_schedule(schedule_id):
    rows = db.query(f"{_SCHEDULE_LIST} WHERE ts.schedule_id = %s", (schedule_id,))
    if not rows:
        raise ServiceError("Schedule not found.")
    return rows[0]


def get_schedule_stops(schedule_id):
    return db.query(
        """SELECT ss.schedule_stop_id, ss.stop_order, st.station_id, st.station_name, st.city,
                  ss.arrival_time, ss.departure_time
           FROM schedule_stops ss
           JOIN train_routes r ON ss.route_id = r.route_id
           JOIN stations st ON r.station_id = st.station_id
           WHERE ss.schedule_id = %s ORDER BY ss.stop_order""", (schedule_id,))


def set_schedule_active(schedule_id, is_active):
    get_schedule(schedule_id)
    db.execute("UPDATE train_schedules SET is_active = %s WHERE schedule_id = %s", (bool(is_active), schedule_id))


def route_for_new_schedule(train_id, direction):
    if direction not in ("FORWARD", "RETURN"):
        raise ServiceError("Direction must be FORWARD or RETURN.")
    order = "ASC" if direction == "FORWARD" else "DESC"
    stops = db.query(
        f"""SELECT r.route_id, st.station_name, st.city
            FROM train_routes r JOIN stations st ON r.station_id = st.station_id
            WHERE r.train_id = %s ORDER BY r.stop_order {order}""", (train_id,))
    if len(stops) < 2:
        raise ServiceError("This train needs at least two stations on its route first.")
    return stops


def add_schedule(train_id, schedule_name, direction, train_number, stop_times):
    """Create a schedule with its stops and segments. Segment fares start at 0 and are set on the Fares page."""
    schedule_name, train_number = (schedule_name or "").strip(), (train_number or "").strip()
    if not schedule_name or not train_number:
        raise ServiceError("Enter a schedule name and a train number.")
    route_stops = route_for_new_schedule(train_id, direction)
    if len(stop_times) != len(route_stops):
        raise ServiceError(f"Timing is needed for all {len(route_stops)} stations.")
    try:
        with db.transaction() as cur:
            cur.execute("INSERT INTO train_schedules (train_id, schedule_name, direction, train_number, is_active) "
                        "VALUES (%s, %s, %s, %s, TRUE)", (train_id, schedule_name, direction, train_number))
            schedule_id = cur.lastrowid
            stop_ids = []
            for index, stop in enumerate(route_stops):
                arrival, departure = stop_times[index]
                cur.execute("INSERT INTO schedule_stops (schedule_id, route_id, stop_order, arrival_time, departure_time) "
                            "VALUES (%s, %s, %s, %s, %s)", (schedule_id, stop["route_id"], index + 1, arrival, departure))
                stop_ids.append(cur.lastrowid)
            for index in range(len(stop_ids) - 1):
                cur.execute("INSERT INTO schedule_segments (schedule_id, from_stop_id, to_stop_id, segment_order) "
                            "VALUES (%s, %s, %s, %s)", (schedule_id, stop_ids[index], stop_ids[index + 1], index + 1))
    except IntegrityError:
        raise ServiceError("A schedule with this name or train number already exists for this train.")
    return schedule_id


def search_schedules(source_station, destination_station, journey_date):
    """Active schedules that run source -> destination, with live seat counts and the fare per seat."""
    rows = db.query(
        """SELECT ts.schedule_id, t.train_name, ts.train_number, ts.schedule_name,
                  src.departure_time, dst.arrival_time
           FROM train_schedules ts
           JOIN trains t ON t.train_id = ts.train_id
           JOIN schedule_stops src ON src.schedule_id = ts.schedule_id
           JOIN train_routes rs ON rs.route_id = src.route_id AND rs.station_id = %s
           JOIN schedule_stops dst ON dst.schedule_id = ts.schedule_id
           JOIN train_routes rd ON rd.route_id = dst.route_id AND rd.station_id = %s
           WHERE ts.is_active = TRUE AND src.stop_order < dst.stop_order
           ORDER BY src.departure_time, t.train_name""", (source_station, destination_station))
    for row in rows:
        row["free"], row["total"] = seats.free_seat_counts(row["schedule_id"], journey_date, source_station, destination_station)
        row["fare"] = seats.journey_fare(row["schedule_id"], source_station, destination_station)
    return rows


# ---------- fares ----------
def list_fares(schedule_id):
    return db.query(
        """SELECT sg.segment_id, sg.segment_order, sg.fare, a.station_name AS from_station, b.station_name AS to_station
           FROM schedule_segments sg
           JOIN schedule_stops s1 ON sg.from_stop_id = s1.schedule_stop_id
           JOIN schedule_stops s2 ON sg.to_stop_id = s2.schedule_stop_id
           JOIN train_routes r1 ON s1.route_id = r1.route_id
           JOIN train_routes r2 ON s2.route_id = r2.route_id
           JOIN stations a ON r1.station_id = a.station_id
           JOIN stations b ON r2.station_id = b.station_id
           WHERE sg.schedule_id = %s ORDER BY sg.segment_order""", (schedule_id,))


def update_fare(segment_id, new_fare):
    try:
        fare = Decimal(str(new_fare).strip())
    except (InvalidOperation, ValueError):
        raise ServiceError("Enter the fare as a number.")
    if fare <= 0:
        raise ServiceError("Fare must be greater than zero.")
    if fare >= 100000:
        raise ServiceError("Fare is too large.")
    if not db.query("SELECT 1 FROM schedule_segments WHERE segment_id = %s", (segment_id,), one=True):
        raise ServiceError("Segment not found.")
    db.execute("UPDATE schedule_segments SET fare = %s WHERE segment_id = %s", (fare, segment_id))
