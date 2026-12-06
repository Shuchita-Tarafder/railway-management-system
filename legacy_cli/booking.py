from db import get_connection
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation


# ==================================================
# PAYMENT FUNCTION
# ==================================================

def process_payment(total_amount):

    print("\n========== PAYMENT ==========")
    print(f"Amount to Pay: ৳ {total_amount:.2f}")

    print("\n1. bKash")
    print("2. Nagad")
    print("3. Cancel Booking")

    while True:

        choice = input("\nChoose payment method(1/2/3): ").strip()

        if choice == "1":
            payment_method = "bKash"
            break

        elif choice == "2":
            payment_method = "Nagad"
            break

        elif choice == "3":
            print("\nPayment cancelled.")
            print("No booking has been created.")
            return None

        else:
            print("Invalid option! Please choose again.")

    print(f"\nYou selected {payment_method}.")
    print(f"Required payment amount: ৳ {total_amount:.2f}")

    # Validate payment amount
    while True:

        amount_input = input("\nEnter payment amount: ৳ ").strip()

        try:
            entered_amount = Decimal(amount_input)

        except InvalidOperation:
            print("Invalid amount! Please enter a numeric value.")
            continue

        if entered_amount != total_amount:

            print("\nIncorrect payment amount!")
            print(f"Required Amount: ৳{total_amount:.2f}")
            print(f"Entered Amount: ৳{entered_amount:.2f}")

            print("Please enter the correct amount again.")

        else:

            print("\n========== PAYMENT SUCCESSFUL ==========")
            print(f"Payment Method: {payment_method}")
            print(f"Amount Paid: ৳ {total_amount:.2f}")

            return payment_method


# ==================================================
# BOOK TICKET
# ==================================================

def book_ticket(
    user_id,
    schedule_id,
    source_station,
    destination_station,
    journey_date,
    seat_ids
):

    # Check whether seat selection is empty
    if not seat_ids:

        print("Please select at least one seat!")
        return None


    # ==================================================
    # JOURNEY DATE VALIDATION
    # ==================================================

    today = date.today()

    earliest_date = today + timedelta(days=1)
    latest_date = today + timedelta(days=10)

    try:

        if isinstance(journey_date, str):

            journey_date = date.fromisoformat(
                journey_date.strip()
            )

        elif not isinstance(journey_date, date):

            print("Invalid journey date!")
            return None

    except ValueError:

        print("Invalid journey date format! Use YYYY-MM-DD.")
        return None


    if journey_date < earliest_date:

        print("Journey date must be tomorrow or a future date.")
        return None


    if journey_date > latest_date:

        print(
            f"Journey date is outside the booking window. "
            f"The latest allowed date is {latest_date.isoformat()}."
        )

        return None


    # Remove duplicate seat IDs
    seat_ids = list(dict.fromkeys(seat_ids))


    conn = get_connection()

    if not conn:
        return None


    cursor = conn.cursor()


    try:

        # Start transaction
        conn.start_transaction()

        # ==================================================
        # CHECK USER
        # ==================================================

        cursor.execute("""
            SELECT user_id
            FROM users
            WHERE user_id = %s
        """, (user_id,))


        if not cursor.fetchone():

            print("User not found!")

            conn.rollback()
            return None

        # ==================================================
        # CHECK SCHEDULE
        # ==================================================

        cursor.execute("""
            SELECT train_id
            FROM train_schedules
            WHERE schedule_id = %s
            AND is_active = TRUE
            FOR UPDATE
        """, (schedule_id,))

        schedule = cursor.fetchone()

        if not schedule:

            print("Schedule not found or inactive!")

            conn.rollback()
            return None

        train_id = schedule[0]

        # ==================================================
        # FIND SOURCE AND DESTINATION STOP ORDERS
        # ==================================================

        cursor.execute("""
            SELECT
                tr.station_id,
                ss.stop_order

            FROM schedule_stops ss

            JOIN train_routes tr
                ON ss.route_id = tr.route_id

            WHERE ss.schedule_id = %s

            ORDER BY ss.stop_order
        """, (schedule_id,))


        stops = cursor.fetchall()


        source_order = None
        destination_order = None


        for station_id, stop_order in stops:

            if station_id == source_station:

                source_order = stop_order


            if station_id == destination_station:

                destination_order = stop_order


        # Validate source and destination
        if source_order is None or destination_order is None:

            print("Source or destination station not found!")

            conn.rollback()
            return None


        # Validate journey direction
        if source_order >= destination_order:

            print("Invalid journey direction!")

            conn.rollback()
            return None


        # ==================================================
        # RETRIEVE JOURNEY SEGMENTS AND FARES
        # ==================================================

        cursor.execute("""
            SELECT
                segment_id,
                fare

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


        segment_ids = [
            row[0]
            for row in segments
        ]


        expected_segments = (
            destination_order - source_order
        )


        # Check whether all journey segments exist
        if len(segment_ids) != expected_segments:

            print("Journey segments are incomplete!")

            conn.rollback()
            return None


        # ==================================================
        # CALCULATE FARE
        # ==================================================

        per_seat_fare = sum(
            (
                Decimal(str(row[1]))
                for row in segments
            ),
            Decimal("0.00")
        )


        total_fare = (
            per_seat_fare * len(seat_ids)
        )


        if per_seat_fare <= 0:

            print("Fare has not been configured for this journey!")

            conn.rollback()
            return None


        # ==================================================
        # CHECK SELECTED SEATS
        # ==================================================

        placeholders = ",".join(
            ["%s"] * len(seat_ids)
        )


        cursor.execute(f"""
            SELECT
                s.seat_id,
                c.coach_name,
                s.seat_number

            FROM seats s

            JOIN coaches c
                ON s.coach_id = c.coach_id

            WHERE c.train_id = %s

            AND s.seat_id IN ({placeholders})

            ORDER BY s.seat_id

            FOR UPDATE
        """, [train_id] + seat_ids)


        selected_seats = cursor.fetchall()


        # Ensure selected seats belong to this train
        if len(selected_seats) != len(seat_ids):

            print(
                "One or more selected seats "
                "do not belong to this train!"
            )

            conn.rollback()
            return None


        # ==================================================
        # CHECK SEAT AVAILABILITY ON JOURNEY SEGMENTS
        # ==================================================

        segment_placeholders = ",".join(
            ["%s"] * len(segment_ids)
        )


        cursor.execute(f"""
            SELECT
                bss.seat_id,
                bss.segment_id

            FROM booking_seat_segments bss

            JOIN booking_seats bs
                ON bss.booking_seat_id = bs.booking_seat_id

            JOIN bookings b
                ON bs.booking_id = b.booking_id

            WHERE bss.seat_id IN ({placeholders})

            AND bss.segment_id IN ({segment_placeholders})

            AND bss.journey_date = %s

            AND b.booking_status = 'CONFIRMED'
        """, seat_ids + segment_ids + [journey_date])


        occupied_seats = cursor.fetchall()


        if occupied_seats:

            occupied_ids = set(
                row[0]
                for row in occupied_seats
            )


            print("\nSome selected seats are already booked!")


            for seat in selected_seats:

                if seat[0] in occupied_ids:

                    print(
                        f"{seat[1]}-{seat[2]} "
                        f"is not available."
                    )


            conn.rollback()
            return None


        # ==================================================
        # DISPLAY BOOKING SUMMARY
        # ==================================================

        print("\n========================================")
        print("           BOOKING SUMMARY")
        print("========================================")

        print(f"Journey Date: {journey_date}")

        print(f"Total Seats: {len(seat_ids)}")


        print("\nSelected Seats:")


        for seat in selected_seats:

            print(f"{seat[1]}-{seat[2]}")


        print("\nFare per Seat:")
        print(f"৳ {per_seat_fare:.2f}")


        print("\nTotal Fare:")
        print(f"৳ {total_fare:.2f}")


        print("========================================")


        # ==================================================
        # PAYMENT
        # ==================================================

        payment_method = process_payment(
            total_fare
        )


        # If payment cancelled
        if payment_method is None:

            conn.rollback()
            return None


        # ==================================================
        # CREATE BOOKING AFTER SUCCESSFUL PAYMENT
        # ==================================================

        cursor.execute("""
            INSERT INTO bookings (

                user_id,
                schedule_id,
                source_stop_id,
                destination_stop_id,
                journey_date,
                seat_count,
                total_fare,
                payment_method,
                booking_status

            )

            SELECT

                %s,%s,source.schedule_stop_id,destination.schedule_stop_id,%s,%s,%s,%s,

                'CONFIRMED'

            FROM schedule_stops source

            JOIN schedule_stops destination

                ON destination.schedule_id =
                   source.schedule_id

            WHERE source.schedule_id = %s

            AND source.stop_order = %s

            AND destination.stop_order = %s

        """, (

            user_id,
            schedule_id,

            journey_date,
            len(seat_ids),

            total_fare,
            payment_method,

            schedule_id,
            source_order,
            destination_order

        ))


        if cursor.rowcount != 1:

            print("Unable to create booking!")

            conn.rollback()
            return None


        booking_id = cursor.lastrowid


        # ==================================================
        # STORE BOOKED SEATS
        # ==================================================

        for seat in selected_seats:

            seat_id = seat[0]


            # Insert selected seat
            cursor.execute("""
                INSERT INTO booking_seats (

                    booking_id,
                    seat_id

                )

                VALUES (%s, %s)

            """, (
                booking_id,
                seat_id
            ))

            booking_seat_id = cursor.lastrowid

            # Occupy all segments of the journey
            for segment_id in segment_ids:

                cursor.execute("""
                    INSERT INTO booking_seat_segments (
                        booking_seat_id,
                        seat_id,
                        segment_id,
                        journey_date
                    )

                    VALUES (%s, %s, %s, %s)

                """, (

                    booking_seat_id,
                    seat_id,
                    segment_id,
                    journey_date

                ))


        # ==================================================
        # COMMIT BOOKING
        # ==================================================

        conn.commit()

        # ==================================================
        # DISPLAY CONFIRMED TICKET AND BILL
        # ==================================================
        try:
            query="""
                SELECT u.full_name 
                FROM bookings b
                JOIN users u
                ON b.user_id=u.user_id
                WHERE b.booking_id = %s
                """
            cursor.execute(query, (booking_id,))
            result = cursor.fetchone()

            if result:
                passenger_name = result[0]
            else:
                passenger_name = "Unknown"
            
        except Exception as err:
            print("Error displaying passenger name:", err)


        print("\n========================================")
        print("         BOOKING CONFIRMED")
        print("========================================")
    
        print("Ticket booking successful!")

        print(f"Passenger Name: {passenger_name}")

        print(f"Booking ID: {booking_id}")

        print(f"Journey Date: {journey_date}")

        print(f"Total Seats Booked: {len(seat_ids)}")


        print("\nSelected Seats:")


        for seat in selected_seats:

            print(f"{seat[1]}-{seat[2]}")


        print("\n------------ PAYMENT BILL ------------")

        print(f"Payment Method: {payment_method}")

        print(f"Fare per Seat: ৳ {per_seat_fare:.2f}")

        print(f"Total Seats: {len(seat_ids)}")

        print(f"Total Amount Paid: ৳ {total_fare:.2f}")

        print("-------------------------------------")

        return booking_id

    except Exception as e:

        conn.rollback()

        print("\nBooking failed:", e)

        print("No seats have been reserved.")

    finally:

        cursor.close()
        conn.close()


    return None

# ==================================================
# VIEW ALL BOOKINGS OF A USER
# ==================================================

def view_bookings(user_id):

    conn = get_connection()

    if conn:
        cursor = conn.cursor()
        try:
            query = """

                SELECT

                    b.booking_id,

                    t.train_name,

                    ts.schedule_name,

                    s1.station_name AS source_station,

                    s2.station_name AS destination_station,

                    b.journey_date,

                    b.seat_count,

                    b.booking_status,

                    GROUP_CONCAT(

                        CONCAT(c.coach_name, '-', s.seat_number)

                        ORDER BY c.coach_name, s.seat_number

                        SEPARATOR ', '

                    ) AS booked_seats,

                    b.total_fare,

                    b.payment_method

                FROM bookings b

                JOIN train_schedules ts

                    ON b.schedule_id = ts.schedule_id

                JOIN trains t

                    ON ts.train_id = t.train_id

                JOIN schedule_stops source

                    ON b.source_stop_id = source.schedule_stop_id

                JOIN train_routes tr1

                    ON source.route_id = tr1.route_id

                JOIN stations s1

                    ON tr1.station_id = s1.station_id

                JOIN schedule_stops destination

                    ON b.destination_stop_id =
                       destination.schedule_stop_id

                JOIN train_routes tr2

                    ON destination.route_id = tr2.route_id

                JOIN stations s2

                    ON tr2.station_id = s2.station_id

                LEFT JOIN booking_seats bs

                    ON b.booking_id = bs.booking_id

                LEFT JOIN seats s

                    ON bs.seat_id = s.seat_id

                LEFT JOIN coaches c

                    ON s.coach_id = c.coach_id

                WHERE b.user_id = %s

                GROUP BY

                    b.booking_id,

                    t.train_name,

                    ts.schedule_name,

                    s1.station_name,

                    s2.station_name,

                    b.journey_date,

                    b.seat_count,

                    b.booking_status,

                    b.total_fare,

                    b.payment_method

                ORDER BY b.booking_id DESC

            """

            cursor.execute(query, (user_id,))

            bookings = cursor.fetchall()

            if not bookings:

                print("\nNo bookings found!")

                return

            print("\n========== YOUR BOOKINGS ==========")

            for booking in bookings:

                print(f"""

Booking ID       : {booking[0]}
Train Name       : {booking[1]}
Schedule         : {booking[2]}
From             : {booking[3]}
To               : {booking[4]}
Journey Date     : {booking[5]}
Seats Booked     : {booking[6]}
Seat Numbers     : {booking[8] or 'N/A'}
Booking Status   : {booking[7]}
Payment Method   : {booking[10] or 'N/A'}
Total Bill       : ৳ {booking[9] or 0:.2f}

------------------------------------
""")


        except Exception as e:

            print("Error displaying bookings:", e)


        finally:

            cursor.close()
            conn.close()


# ==================================================
# CANCEL A PARTICULAR BOOKING
# ==================================================

def cancel_booking(booking_id, user_id):

    conn = get_connection()

    if conn:

        cursor = conn.cursor()


        try:

            conn.start_transaction()


            # Check whether booking belongs to this user
            cursor.execute("""

                SELECT booking_status

                FROM bookings

                WHERE booking_id = %s

                AND user_id = %s

                FOR UPDATE

            """, (
                booking_id,
                user_id
            ))


            booking = cursor.fetchone()


            if not booking:

                print("Booking not found!")

                conn.rollback()
                return


            if booking[0] == "CANCELLED":

                print("This booking has already been cancelled!")

                conn.rollback()
                return


            # Release occupied journey segments
            cursor.execute("""

                DELETE bss

                FROM booking_seat_segments bss

                JOIN booking_seats bs

                    ON bss.booking_seat_id =
                       bs.booking_seat_id

                WHERE bs.booking_id = %s

            """, (booking_id,))


            # Update booking status
            cursor.execute("""

                UPDATE bookings

                SET booking_status = 'CANCELLED'

                WHERE booking_id = %s

                AND user_id = %s

            """, (
                booking_id,
                user_id
            ))


            conn.commit()


            print("\nBooking cancelled successfully!")

            print(
                "The selected seats are now available "
                "for other passengers."
            )

            print(
                "Note: Payment is simulated, so automatic "
                "refund processing is not implemented."
            )


        except Exception as e:

            conn.rollback()

            print("Error cancelling booking:", e)


        finally:

            cursor.close()
            conn.close()