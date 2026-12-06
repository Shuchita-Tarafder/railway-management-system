from db import get_connection


# Get the schedule segments between source and destination
def get_journey_segment_ids(
    schedule_id,
    source_station,
    destination_station
):

    conn = get_connection()

    if conn:
        cursor = conn.cursor()

        try:
            # Find source and destination stop orders
            cursor.execute("""
                SELECT
                    tr.station_id,
                    ss.stop_order
                FROM schedule_stops ss
                JOIN train_routes tr
                    ON ss.route_id = tr.route_id
                WHERE ss.schedule_id = %s
            """, (schedule_id,))

            stops = cursor.fetchall()

            source_order = None
            destination_order = None

            for station_id, stop_order in stops:

                if station_id == source_station:
                    source_order = stop_order

                if station_id == destination_station:
                    destination_order = stop_order

            if source_order is None or destination_order is None:
                print("Source or destination station not found!")
                return []

            if source_order >= destination_order:
                print("Invalid journey direction!")
                return []

            # Get all segments between the selected stations
            cursor.execute("""
                SELECT segment_id
                FROM schedule_segments
                WHERE schedule_id = %s
                AND segment_order >= %s
                AND segment_order < %s
                ORDER BY segment_order
            """, (
                schedule_id,
                source_order,
                destination_order
            ))

            segments = cursor.fetchall()

            return [segment[0] for segment in segments]

        except Exception as e:
            print("Error retrieving journey segments:", e)
            return []

        finally:
            cursor.close()
            conn.close()

    return []


# Get all available seats for a particular journey
def get_available_seats(
    schedule_id,
    journey_date,
    source_station,
    destination_station
):

    conn = get_connection()

    if conn:
        cursor = conn.cursor()

        try:
            # Check whether the schedule exists and is active
            cursor.execute("""
                SELECT train_id
                FROM train_schedules
                WHERE schedule_id = %s
                AND is_active = TRUE
            """, (schedule_id,))

            schedule = cursor.fetchone()

            if not schedule:
                print("Schedule not found or inactive!")
                return []

            train_id = schedule[0]

            # Find the journey segments
            cursor.execute("""
                SELECT
                    ss.stop_order,
                    tr.station_id
                FROM schedule_stops ss
                JOIN train_routes tr
                    ON ss.route_id = tr.route_id
                WHERE ss.schedule_id = %s
            """, (schedule_id,))

            stops = cursor.fetchall()

            source_order = None
            destination_order = None

            for stop_order, station_id in stops:

                if station_id == source_station:
                    source_order = stop_order

                if station_id == destination_station:
                    destination_order = stop_order

            if source_order is None or destination_order is None:
                print("Invalid source or destination station!")
                return []

            if source_order >= destination_order:
                print("Invalid journey direction!")
                return []

            # Get the segment IDs for this journey
            cursor.execute("""
                SELECT segment_id
                FROM schedule_segments
                WHERE schedule_id = %s
                AND segment_order >= %s
                AND segment_order < %s
            """, (
                schedule_id,
                source_order,
                destination_order
            ))

            segments = cursor.fetchall()

            segment_ids = [row[0] for row in segments]

            if not segment_ids:
                print("No journey segments found!")
                return []

            # Find seats that are not occupied on ANY selected segment
            placeholders = ",".join(["%s"] * len(segment_ids))

            query = f"""
                SELECT
                    s.seat_id,
                    c.coach_id,
                    c.coach_name,
                    s.seat_number
                FROM seats s
                JOIN coaches c
                    ON s.coach_id = c.coach_id
                WHERE c.train_id = %s

                AND NOT EXISTS (
                    SELECT 1
                    FROM booking_seat_segments bss
                    JOIN booking_seats bs
                        ON bss.booking_seat_id = bs.booking_seat_id
                    JOIN bookings b
                        ON bs.booking_id = b.booking_id
                    WHERE bss.seat_id = s.seat_id
                    AND bss.segment_id IN ({placeholders})
                    AND bss.journey_date = %s
                    AND b.booking_status = 'CONFIRMED'
                )

                ORDER BY
                    c.coach_id,
                    CAST(s.seat_number AS UNSIGNED)
            """

            parameters = (
                [train_id]
                + segment_ids
                + [journey_date]
            )

            cursor.execute(query, parameters)

            available_seats = cursor.fetchall()

            return available_seats

        except Exception as e:
            print("Error checking available seats:", e)
            return []

        finally:
            cursor.close()
            conn.close()

    return []


# Display available seats coach-wise
# Display available seats in a side-by-side coach layout
def list_available_seats(schedule_id,journey_date,source_station,destination_station):

    available_seats = get_available_seats(
        schedule_id,
        journey_date,
        source_station,
        destination_station
    )

    if not available_seats:
        print("\nNo available seats for this journey!")
        return []

    # Fixed coach arrangement
    coaches = ["KA", "KHA", "GA", "GHA", "UMO", "CHA"]

    # Store available seats
    available_seat_map = {}

    for seat in available_seats:

        seat_id, coach_id, coach_name, seat_number = seat

        available_seat_map[(coach_name, seat_number)] = seat_id

    print("\n")
    print("=" * 78)
    print("                         AVAILABLE SEATS")
    print("=" * 78)

    # Display coach headings
    print(
        f"{'KA':<13}{'KHA':<13}{'GA':<13}"
        f"{'GHA':<13}{'UMO':<13}{'CHA':<13}"
    )

    print("-" * 78)

    # Display 40 rows of seats
    for seat_number in range(1, 41):

        row = ""

        for coach in coaches:

            if (coach, seat_number) in available_seat_map:

                seat_label = f"{coach}-{seat_number}"

            else:

                seat_label = ""

            row += f"{seat_label:<13}"

        print(row)

    print("=" * 78)

    print(f"Total available seats: {len(available_seats)}")

    return available_seats


# Check whether a particular seat is available
def is_seat_available(
    seat_id,
    schedule_id,
    journey_date,
    source_station,
    destination_station
):

    available_seats = get_available_seats(
        schedule_id,
        journey_date,
        source_station,
        destination_station
    )

    for seat in available_seats:

        if seat[0] == seat_id:
            return True

    return False


# Get details of a particular seat
def get_seat_details(seat_id):

    conn = get_connection()

    if conn:
        cursor = conn.cursor()

        try:
            query = """
                SELECT
                    s.seat_id,
                    s.seat_number,
                    c.coach_id,
                    c.coach_name,
                    t.train_id,
                    t.train_name,
                    t.train_number
                FROM seats s
                JOIN coaches c
                    ON s.coach_id = c.coach_id
                JOIN trains t
                    ON c.train_id = t.train_id
                WHERE s.seat_id = %s
            """

            cursor.execute(query, (seat_id,))
            seat = cursor.fetchone()

            if not seat:
                print("Seat not found!")
                return None

            print("\n========== SEAT DETAILS ==========")
            print(f"Seat ID      : {seat[0]}")
            print(f"Seat Number  : {seat[1]}")
            print(f"Coach        : {seat[3]}")
            print(f"Train ID     : {seat[4]}")
            print(f"Train Name   : {seat[5]}")
            print(f"Train Number : {seat[6]}")
            print("==================================")

            return seat

        except Exception as e:
            print("Error retrieving seat details:", e)
            return None

        finally:
            cursor.close()
            conn.close()

    return None


# Count available seats for a particular journey
def get_available_seat_count(
    schedule_id,
    journey_date,
    source_station,
    destination_station
):

    available_seats = get_available_seats(
        schedule_id,
        journey_date,
        source_station,
        destination_station
    )

    return len(available_seats)