from db import get_connection

# Add a new coach and automatically create its seats
def add_coach(train_id, coach_name, total_seats):

    if total_seats <= 0:
        print("Number of seats must be greater than zero!")
        return

    conn = get_connection()

    if conn:
        cursor = conn.cursor()

        try:
            # Check whether the train exists
            cursor.execute(
                "SELECT train_id FROM trains WHERE train_id = %s",
                (train_id,)
            )

            train = cursor.fetchone()

            if not train:
                print("Train not found!")
                return

            # Insert coach
            query = """
                INSERT INTO coaches (train_id, coach_name, total_seats)
                VALUES (%s, %s, %s)
            """

            cursor.execute(query, (train_id, coach_name, total_seats))

            coach_id = cursor.lastrowid

            # Automatically create seats for this coach
            seat_query = """
                INSERT INTO seats (coach_id, seat_number)
                VALUES (%s, %s)
            """

            seats = [
                (coach_id, str(seat_number))
                for seat_number in range(1, total_seats + 1)
            ]

            cursor.executemany(seat_query, seats)

            conn.commit()

            print(f"\nCoach '{coach_name}' added successfully!")
            print(f"Coach ID: {coach_id}")
            print(f"Total seats created: {total_seats}")

            return coach_id

        except Exception as e:
            conn.rollback()
            print("Error adding coach:", e)

        finally:
            cursor.close()
            conn.close()


# Display all coaches of a particular train
def list_coaches(train_id):

    conn = get_connection()

    if conn:
        cursor = conn.cursor()

        try:
            # Check whether the train exists
            cursor.execute(
                "SELECT train_name FROM trains WHERE train_id = %s",
                (train_id,)
            )

            train = cursor.fetchone()

            if not train:
                print("Train not found!")
                return

            query = """
                SELECT
                    c.coach_id,
                    c.coach_name,
                    c.total_seats,
                    COUNT(s.seat_id) AS actual_seats
                FROM coaches c
                LEFT JOIN seats s
                    ON c.coach_id = s.coach_id
                WHERE c.train_id = %s
                GROUP BY
                    c.coach_id,
                    c.coach_name,
                    c.total_seats
                ORDER BY c.coach_id
            """

            cursor.execute(query, (train_id,))
            coaches = cursor.fetchall()

            print(f"\nCoaches of {train[0]}")
            print("=" * 45)

            if not coaches:
                print("No coaches available for this train!")
                return

            for coach in coaches:
                print(f"""
Coach ID       : {coach[0]}
Coach Name     : {coach[1]}
Total Seats    : {coach[2]}
Created Seats  : {coach[3]}
---------------------------------------------
""")

        except Exception as e:
            print("Error displaying coaches:", e)

        finally:
            cursor.close()
            conn.close()


# Display seats belonging to a particular coach
def list_coach_seats(coach_id):

    conn = get_connection()

    if conn:
        cursor = conn.cursor()

        try:
            query = """
                SELECT
                    c.coach_name,
                    s.seat_id,
                    s.seat_number
                FROM coaches c
                JOIN seats s
                    ON c.coach_id = s.coach_id
                WHERE c.coach_id = %s
                ORDER BY CAST(s.seat_number AS UNSIGNED)
            """

            cursor.execute(query, (coach_id,))
            seats = cursor.fetchall()

            if not seats:
                print("No seats found for this coach!")
                return

            print(f"\nAvailable seats in Coach {seats[0][0]}")
            print("=" * 40)

            for seat in seats:
                print(f"{seats[0][0]}-{seat[2]}", end="\t")

                if seat[2] and int(seat[2]) % 4 == 0:
                    print()

            print("\n" + "=" * 40)

        except Exception as e:
            print("Error displaying seats:", e)

        finally:
            cursor.close()
            conn.close()


# Display details of a particular coach
def get_coach_details(coach_id):

    conn = get_connection()

    if conn:
        cursor = conn.cursor()

        try:
            query = """
                SELECT
                    c.coach_id,
                    c.coach_name,
                    t.train_name,
                    t.train_number,
                    c.total_seats,
                    COUNT(s.seat_id) AS actual_seats
                FROM coaches c
                JOIN trains t
                    ON c.train_id = t.train_id
                LEFT JOIN seats s
                    ON c.coach_id = s.coach_id
                WHERE c.coach_id = %s
                GROUP BY
                    c.coach_id,
                    c.coach_name,
                    t.train_name,
                    t.train_number,
                    c.total_seats
            """

            cursor.execute(query, (coach_id,))
            coach = cursor.fetchone()

            if not coach:
                print("Coach not found!")
                return None

            print("\n========== COACH DETAILS ==========")
            print(f"Coach ID      : {coach[0]}")
            print(f"Coach Name    : {coach[1]}")
            print(f"Train Name    : {coach[2]}")
            print(f"Train Number  : {coach[3]}")
            print(f"Total Seats   : {coach[4]}")
            print(f"Created Seats : {coach[5]}")
            print("===================================")

            return coach

        except Exception as e:
            print("Error retrieving coach details:", e)
            return None

        finally:
            cursor.close()
            conn.close()