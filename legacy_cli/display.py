from db import get_connection


def display_ticket(booking_id):

    conn = get_connection()

    if conn is None:
        print("Database connection failed.")
        return

    cursor = conn.cursor()

    try:
        # Get main ticket information
        query = """
            SELECT
                b.booking_id,
                u.full_name,
                t.train_name,
                ts.train_number,
                ts.schedule_name,
                ts.direction,
                source_station.station_name,
                destination_station.station_name,
                b.booking_date,
                b.journey_date,
                b.seat_count,
                b.booking_status
            FROM bookings b

            JOIN users u
                ON b.user_id = u.user_id

            JOIN train_schedules ts
                ON b.schedule_id = ts.schedule_id

            JOIN trains t
                ON ts.train_id = t.train_id

            JOIN schedule_stops source_stop
                ON b.schedule_id = source_stop.schedule_id
                AND b.source_stop_id = source_stop.schedule_stop_id

            JOIN train_routes source_route
                ON source_stop.route_id = source_route.route_id

            JOIN stations source_station
                ON source_route.station_id = source_station.station_id

            JOIN schedule_stops destination_stop
                ON b.schedule_id = destination_stop.schedule_id
                AND b.destination_stop_id = destination_stop.schedule_stop_id

            JOIN train_routes destination_route
                ON destination_stop.route_id = destination_route.route_id

            JOIN stations destination_station
                ON destination_route.station_id = destination_station.station_id

            WHERE b.booking_id = %s
        """

        cursor.execute(query, (booking_id,))
        ticket = cursor.fetchone()

        if ticket is None:
            print("Ticket not found.")
            return

        (
            booking_id,
            passenger_name,
            train_name,
            train_number,
            schedule_name,
            direction,
            source,
            destination,
            booking_date,
            journey_date,
            seat_count,
            booking_status
        ) = ticket

        # Get booked seats
        seat_query = """
            SELECT
                c.coach_name,
                s.seat_number
            FROM booking_seats bs

            JOIN seats s
                ON bs.seat_id = s.seat_id

            JOIN coaches c
                ON s.coach_id = c.coach_id

            WHERE bs.booking_id = %s

            ORDER BY c.coach_name, s.seat_number
        """

        cursor.execute(seat_query, (booking_id,))
        seats = cursor.fetchall()

        # Display ticket
        print("\n")
        print("=" * 55)
        print("                 RAILWAY E-TICKET")
        print("=" * 55)

        print(f"Booking ID       : {booking_id}")
        print(f"Passenger Name   : {passenger_name}")
        print(f"Train Name       : {train_name}")
        print(f"Train Number     : {train_number}")
        print(f"Schedule         : {schedule_name}")
        print(f"Direction        : {direction}")

        print("-" * 55)

        print(f"Source           : {source}")
        print(f"Destination      : {destination}")
        print(f"Journey Date     : {journey_date}")
        print(f"Booking Date     : {booking_date}")

        print("-" * 55)

        print(f"Number of Seats  : {seat_count}")

        print("Selected Seats   :")

        if seats:
            for coach_name, seat_number in seats:
                print(f"                   {coach_name}-{seat_number}")
        else:
            print("                   No seat information available.")

        print("-" * 55)

        print(f"Booking Status   : {booking_status}")

        print("=" * 55)

        if booking_status == "CANCELLED":
            print("This ticket has been cancelled.")

        print("=" * 55)

    except Exception as err:
        print("Error displaying ticket:", err)

    finally:
        cursor.close()
        conn.close()