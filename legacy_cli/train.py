from db import get_connection


# Add a new train
def add_train(train_name):

    conn = get_connection()

    if conn:
        cursor = conn.cursor()

        try:
            query = """
                INSERT INTO trains (train_name)
                VALUES (%s)
            """

            cursor.execute(query, (train_name,))
            conn.commit()

            print(f"\nTrain '{train_name}' added successfully!")

            return cursor.lastrowid

        except Exception as e:
            conn.rollback()
            print("Error adding train:", e)
            return None

        finally:
            cursor.close()
            conn.close()


# Display all trains
def list_train():

    conn = get_connection()

    if conn:
        cursor = conn.cursor()

        try:
            query = """
                SELECT
                    t.train_id,
                    t.train_name,
                    GROUP_CONCAT(
                        DISTINCT ts.train_number
                        ORDER BY ts.train_number
                        SEPARATOR ', '
                    ) AS train_numbers,
                    COUNT(DISTINCT s.seat_id) AS total_seats
                FROM trains t
                LEFT JOIN train_schedules ts
                    ON t.train_id = ts.train_id
                LEFT JOIN coaches c
                    ON t.train_id = c.train_id
                LEFT JOIN seats s
                    ON c.coach_id = s.coach_id
                GROUP BY
                    t.train_id,
                    t.train_name
                ORDER BY t.train_id
            """

            cursor.execute(query)
            trains = cursor.fetchall()

            if not trains:
                print("\nNo trains available!")

            else:
                print("\n========== AVAILABLE TRAINS ==========")

                for train in trains:

                    train_numbers = (
                        train[2] if train[2] else "Not assigned"
                    )

                    print(f"""
Train ID       : {train[0]}
Train Name     : {train[1]}
Train Numbers  : {train_numbers}
Total Seats    : {train[3]}
---------------------------------------
""")

        except Exception as e:
            print("Error displaying trains:", e)

        finally:
            cursor.close()
            conn.close()


# Display details of a particular train
def get_train_details(train_id):

    conn = get_connection()

    if conn:
        cursor = conn.cursor()

        try:
            query = """
                SELECT
                    t.train_id,
                    t.train_name,
                    GROUP_CONCAT(
                        DISTINCT ts.train_number
                        ORDER BY ts.train_number
                        SEPARATOR ', '
                    ) AS train_numbers,
                    COUNT(DISTINCT s.seat_id) AS total_seats,
                    COUNT(DISTINCT c.coach_id) AS total_coaches
                FROM trains t
                LEFT JOIN train_schedules ts
                    ON t.train_id = ts.train_id
                LEFT JOIN coaches c
                    ON t.train_id = c.train_id
                LEFT JOIN seats s
                    ON c.coach_id = s.coach_id
                WHERE t.train_id = %s
                GROUP BY
                    t.train_id,
                    t.train_name
            """

            cursor.execute(query, (train_id,))
            train = cursor.fetchone()

            if not train:
                print("\nTrain not found!")
                return None

            train_numbers = (
                train[2] if train[2] else "Not assigned"
            )

            print("\n========== TRAIN DETAILS ==========")
            print(f"Train ID      : {train[0]}")
            print(f"Train Name    : {train[1]}")
            print(f"Train Numbers : {train_numbers}")
            print(f"Total Coaches : {train[4]}")
            print(f"Total Seats   : {train[3]}")
            print("===================================")

            return train

        except Exception as e:
            print("Error retrieving train details:", e)
            return None

        finally:
            cursor.close()
            conn.close()