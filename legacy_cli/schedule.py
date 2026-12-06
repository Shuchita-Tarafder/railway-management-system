from db import get_connection

# Create a new train schedule
# stop_times must contain (arrival_time, departure_time)
# for each station in the schedule's direction.

def add_schedule(train_id, schedule_name, direction, train_number, stop_times):

    direction = direction.upper()

    if direction not in ("FORWARD", "RETURN"):
        print("Invalid direction! Use FORWARD or RETURN.")
        return None

    conn = get_connection()

    if conn:
        cursor = conn.cursor()

        try:
            # Check whether the train exists
            cursor.execute(
                "SELECT train_id FROM trains WHERE train_id = %s",
                (train_id,)
            )

            if not cursor.fetchone():
                print("Train not found!")
                return None

            # Retrieve the physical train route
            # Forward: ascending stop_order
            # Return: descending stop_order

            order = "ASC" if direction == "FORWARD" else "DESC"

            query = f"""
                SELECT route_id, station_id
                FROM train_routes
                WHERE train_id = %s
                ORDER BY stop_order {order}
            """

            cursor.execute(query, (train_id,))
            route_stops = cursor.fetchall()

            if len(route_stops) < 2:
                print("Train route must contain at least two stations!")
                return None

            # Check whether timing information matches the route
            if len(stop_times) != len(route_stops):
                print(
                    f"Expected timing information for "
                    f"{len(route_stops)} stations!"
                )
                return None

            # Create the schedule
            cursor.execute("""
                INSERT INTO train_schedules
                (train_id, schedule_name, direction, train_number, is_active)
                VALUES (%s, %s, %s, %s, TRUE)
            """, (
                train_id,
                schedule_name,
                direction,
                train_number
            ))

            schedule_id = cursor.lastrowid

            # Insert schedule stops
            schedule_stop_ids = []

            for index, route_stop in enumerate(route_stops):

                route_id = route_stop[0]

                arrival_time, departure_time = stop_times[index]

                cursor.execute("""
                    INSERT INTO schedule_stops
                    (schedule_id, route_id, stop_order,
                     arrival_time, departure_time)
                    VALUES (%s, %s, %s, %s, %s)
                """, (
                    schedule_id,
                    route_id,
                    index + 1,
                    arrival_time,
                    departure_time
                ))

                schedule_stop_ids.append(cursor.lastrowid)

            # Generate segments between consecutive stations
            for index in range(len(schedule_stop_ids) - 1):

                from_stop_id = schedule_stop_ids[index]
                to_stop_id = schedule_stop_ids[index + 1]

                cursor.execute("""
                    INSERT INTO schedule_segments
                    (schedule_id, from_stop_id, to_stop_id, segment_order)
                    VALUES (%s, %s, %s, %s)
                """, (
                    schedule_id,
                    from_stop_id,
                    to_stop_id,
                    index + 1
                ))

            conn.commit()

            print("\nSchedule created successfully!")
            print(f"Schedule ID: {schedule_id}")
            print(f"Schedule Name: {schedule_name}")
            print(f"Train Number: {train_number}")
            print(f"Direction: {direction}")
            print(f"Total Stations: {len(route_stops)}")
            print(f"Total Segments: {len(schedule_stop_ids) - 1}")

            return schedule_id

        except Exception as e:
            conn.rollback()
            print("Error creating schedule:", e)
            return None

        finally:
            cursor.close()
            conn.close()

# Display all schedules
def list_schedules(train_id=None):

    conn = get_connection()

    if conn:
        cursor = conn.cursor()

        try:
            if train_id is None:
                query = """
                    SELECT
                        ts.schedule_id,
                        t.train_name,
                        ts.train_number,
                        ts.schedule_name,
                        ts.direction,
                        ts.is_active
                    FROM train_schedules ts
                    JOIN trains t
                        ON ts.train_id = t.train_id
                    ORDER BY ts.schedule_id
                """

                cursor.execute(query)

            else:
                query = """
                    SELECT
                        ts.schedule_id,
                        t.train_name,
                        ts.train_number,
                        ts.schedule_name,
                        ts.direction,
                        ts.is_active
                    FROM train_schedules ts
                    JOIN trains t
                        ON ts.train_id = t.train_id
                    WHERE ts.train_id = %s
                    ORDER BY ts.schedule_id
                """

                cursor.execute(query, (train_id,))

            schedules = cursor.fetchall()

            if not schedules:
                print("\nNo schedules available!")
                return

            print("\n========== TRAIN SCHEDULES ==========")

            for schedule in schedules:
                print(f"""
Schedule ID   : {schedule[0]}
Train Name    : {schedule[1]}
Train Number  : {schedule[2]}
Schedule Name : {schedule[3]}
Direction     : {schedule[4]}
Active        : {"Yes" if schedule[5] else "No"}
--------------------------------------
""")

        except Exception as e:
            print("Error displaying schedules:", e)

        finally:
            cursor.close()
            conn.close()


# Display stations and timings of a particular schedule
def get_schedule_stops(schedule_id):

    conn = get_connection()

    if conn:
        cursor = conn.cursor()

        try:
            query = """
                SELECT
                    ss.schedule_stop_id,
                    ss.stop_order,
                    s.station_id,
                    s.station_name,
                    s.city,
                    ss.arrival_time,
                    ss.departure_time
                FROM schedule_stops ss
                JOIN train_routes tr
                    ON ss.route_id = tr.route_id
                JOIN stations s
                    ON tr.station_id = s.station_id
                WHERE ss.schedule_id = %s
                ORDER BY ss.stop_order
            """

            cursor.execute(query, (schedule_id,))
            stops = cursor.fetchall()

            if not stops:
                print("No stops found for this schedule!")
                return []

            print("\n========== SCHEDULE DETAILS ==========")

            for stop in stops:

                arrival = (
                    str(stop[5]) if stop[5] is not None else "N/A"
                )

                departure = (
                    str(stop[6]) if stop[6] is not None else "N/A"
                )

                print(f"""
Stop Order  : {stop[1]}
Station     : {stop[3]} ({stop[4]})
Arrival     : {arrival}
Departure   : {departure}
--------------------------------------
""")

            return stops

        except Exception as e:
            print("Error retrieving schedule stops:", e)
            return []

        finally:
            cursor.close()
            conn.close()


# Validate source and destination for a schedule
def is_valid_schedule_route(
    schedule_id,
    source_station,
    destination_station
):

    conn = get_connection()

    if conn:
        cursor = conn.cursor()

        try:
            query = """
                SELECT
                    ss.stop_order,
                    tr.station_id
                FROM schedule_stops ss
                JOIN train_routes tr
                    ON ss.route_id = tr.route_id
                WHERE ss.schedule_id = %s
            """

            cursor.execute(query, (schedule_id,))
            stops = cursor.fetchall()

            source_order = None
            destination_order = None

            for stop_order, station_id in stops:

                if station_id == source_station:
                    source_order = stop_order

                if station_id == destination_station:
                    destination_order = stop_order

            if source_order is None or destination_order is None:
                return False

            return source_order < destination_order

        except Exception as e:
            print("Error validating schedule route:", e)
            return False

        finally:
            cursor.close()
            conn.close()

    return False


# Retrieve all segments between source and destination
def get_journey_segments(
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
                print("Source or destination station not found!")
                return []

            if source_order >= destination_order:
                print("Invalid journey direction!")
                return []

            # Retrieve segments between the selected stations
            query = """
                SELECT
                    segment_id,
                    segment_order,
                    from_stop_id,
                    to_stop_id
                FROM schedule_segments
                WHERE schedule_id = %s
                AND segment_order >= %s
                AND segment_order < %s
                ORDER BY segment_order
            """

            cursor.execute(
                query,
                (schedule_id, source_order, destination_order)
            )

            segments = cursor.fetchall()

            return segments

        except Exception as e:
            print("Error retrieving journey segments:", e)
            return []

        finally:
            cursor.close()
            conn.close()

    return []

# -----------------------------------------
# Search schedules between two stations
# -----------------------------------------

def search_schedules(source_station, destination_station):

    conn = get_connection()

    if conn:
        cursor = conn.cursor()

        try:
            query = """
                SELECT
                    ts.schedule_id,
                    t.train_name,
                    ts.train_number

                FROM train_schedules ts

                JOIN trains t
                    ON ts.train_id = t.train_id

                JOIN schedule_stops source_stop
                    ON ts.schedule_id = source_stop.schedule_id

                JOIN train_routes source_route
                    ON source_stop.route_id = source_route.route_id

                JOIN schedule_stops destination_stop
                    ON ts.schedule_id = destination_stop.schedule_id

                JOIN train_routes destination_route
                    ON destination_stop.route_id = destination_route.route_id

                WHERE ts.is_active = TRUE

                AND source_route.station_id = %s

                AND destination_route.station_id = %s

                AND source_stop.stop_order < destination_stop.stop_order

                ORDER BY t.train_name
            """

            cursor.execute(
                query,
                (source_station, destination_station)
            )

            matching_schedules = cursor.fetchall()

            if not matching_schedules:
                print("\nNo trains found for this route!")
                return []

            return matching_schedules

        except Exception as e:
            print("Error searching schedules:", e)
            return []

        finally:
            cursor.close()
            conn.close()

    return []

# Activate or deactivate a schedule
def update_schedule_status(schedule_id, is_active):

    conn = get_connection()

    if conn:
        cursor = conn.cursor()

        try:
            cursor.execute("""
                UPDATE train_schedules
                SET is_active = %s
                WHERE schedule_id = %s
            """, (is_active, schedule_id))

            if cursor.rowcount == 0:
                print("Schedule not found!")
            else:
                conn.commit()

                if is_active:
                    print("Schedule activated successfully!")
                else:
                    print("Schedule deactivated successfully!")

        except Exception as e:
            conn.rollback()
            print("Error updating schedule:", e)

        finally:
            cursor.close()
            conn.close()