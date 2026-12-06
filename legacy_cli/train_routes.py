from db import get_connection


# Add a station to a train's physical route
def add_route(train_id, station_id, stop_order):

    if stop_order <= 0:
        print("Stop order must be greater than zero!")
        return

    conn = get_connection()

    if conn:
        cursor = conn.cursor()

        try:
            # Check whether the train exists
            cursor.execute("""
                SELECT train_id
                FROM trains
                WHERE train_id = %s
            """, (train_id,))

            if not cursor.fetchone():
                print("Train not found!")
                return

            # Check whether the station exists
            cursor.execute("""
                SELECT station_id
                FROM stations
                WHERE station_id = %s
            """, (station_id,))

            if not cursor.fetchone():
                print("Station not found!")
                return

            # Check whether the station is already in this train's route
            cursor.execute("""
                SELECT route_id
                FROM train_routes
                WHERE train_id = %s
                AND station_id = %s
            """, (train_id, station_id))

            if cursor.fetchone():
                print("This station is already in the train route!")
                return

            # Check whether the stop order is already used
            cursor.execute("""
                SELECT route_id
                FROM train_routes
                WHERE train_id = %s
                AND stop_order = %s
            """, (train_id, stop_order))

            if cursor.fetchone():
                print("This stop order is already assigned!")
                return

            # Insert the station into the physical route
            cursor.execute("""
                INSERT INTO train_routes
                (train_id, station_id, stop_order)
                VALUES (%s, %s, %s)
            """, (train_id, station_id, stop_order))

            conn.commit()

            print("\nStation added to train route successfully!")
            print(f"Train ID: {train_id}")
            print(f"Station ID: {station_id}")
            print(f"Stop Order: {stop_order}")

            return cursor.lastrowid

        except Exception as e:
            conn.rollback()
            print("Error adding station to route:", e)

        finally:
            cursor.close()
            conn.close()


# Display the physical route of a particular train
def get_train_route(train_id):

    conn = get_connection()

    if conn:
        cursor = conn.cursor()

        try:
            # Check whether the train exists
            cursor.execute("""
                SELECT train_name
                FROM trains
                WHERE train_id = %s
            """, (train_id,))

            train = cursor.fetchone()

            if not train:
                print("Train not found!")
                return []

            # Retrieve the physical route
            query = """
                SELECT
                    tr.route_id,
                    tr.stop_order,
                    s.station_id,
                    s.station_name,
                    s.city
                FROM train_routes tr
                JOIN stations s
                    ON tr.station_id = s.station_id
                WHERE tr.train_id = %s
                ORDER BY tr.stop_order
            """

            cursor.execute(query, (train_id,))
            routes = cursor.fetchall()

            if not routes:
                print("No route found for this train!")
                return []

            print("\n========== TRAIN ROUTE ==========")
            print(f"Train Name   : {train[0]}")
            print("---------------------------------")

            for route in routes:
                print(
                    f"{route[1]}. {route[3]} "
                    f"({route[4]})"
                )

            print("=================================")

            return routes

        except Exception as e:
            print("Error retrieving train route:", e)
            return []

        finally:
            cursor.close()
            conn.close()


# Display all physical train routes
def list_all_routes():

    conn = get_connection()

    if conn:
        cursor = conn.cursor()

        try:
            query = """
                SELECT
                    t.train_id,
                    t.train_name,
                    tr.stop_order,
                    s.station_name,
                    s.city
                FROM train_routes tr
                JOIN trains t
                    ON tr.train_id = t.train_id
                JOIN stations s
                    ON tr.station_id = s.station_id
                ORDER BY t.train_id, tr.stop_order
            """

            cursor.execute(query)
            routes = cursor.fetchall()

            if not routes:
                print("No train routes available!")
                return

            print("\n========== ALL TRAIN ROUTES ==========")

            current_train = None

            for route in routes:

                if current_train != route[0]:
                    current_train = route[0]

                    print(f"\nTrain: {route[1]}")
                    print("-------------------------------------")

                print(
                    f"{route[2]}. {route[3]} "
                    f"({route[4]})"
                )

            print("\n======================================")

        except Exception as e:
            print("Error displaying train routes:", e)

        finally:
            cursor.close()
            conn.close()


# Validate source and destination using the physical route
# This checks forward physical direction only.
def is_valid_route(train_id, source_station, destination_station):

    if source_station == destination_station:
        return False

    conn = get_connection()

    if conn:
        cursor = conn.cursor()

        try:
            query = """
                SELECT station_id, stop_order
                FROM train_routes
                WHERE train_id = %s
            """

            cursor.execute(query, (train_id,))
            routes = cursor.fetchall()

            source_order = None
            destination_order = None

            for station_id, stop_order in routes:

                if station_id == source_station:
                    source_order = stop_order

                if station_id == destination_station:
                    destination_order = stop_order

            if source_order is None or destination_order is None:
                return False

            return source_order < destination_order

        except Exception as e:
            print("Error validating physical route:", e)
            return False

        finally:
            cursor.close()
            conn.close()

    return False


# Check whether a station belongs to a particular train's route
def is_station_in_route(train_id, station_id):

    conn = get_connection()

    if conn:
        cursor = conn.cursor()

        try:
            cursor.execute("""
                SELECT route_id
                FROM train_routes
                WHERE train_id = %s
                AND station_id = %s
            """, (train_id, station_id))

            return cursor.fetchone() is not None

        except Exception as e:
            print("Error checking station:", e)
            return False

        finally:
            cursor.close()
            conn.close()

    return False