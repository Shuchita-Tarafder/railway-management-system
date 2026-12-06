from db import get_connection

from train import add_train, list_train
from stations import add_station, list_stations
from schedule import add_schedule, list_schedules, get_schedule_stops, update_schedule_status


def admin_auth():

    email = input("Enter admin email: ").strip()
    password = input("Enter admin password: ")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT admin_id, full_name FROM admins WHERE email = %s AND password = %s",
        (email, password)
    )

    admin = cursor.fetchone()

    cursor.close()
    conn.close()

    if admin:
        print("Admin login successful!\n")
        admin_dashboard()
        return admin

    else:
        print("Invalid email or password.")
        return None


def manage_trains():

    while True:

        print("\n========== MANAGE TRAINS ==========")
        print("1. Add Train")
        print("2. View Trains")
        print("3. Delete Train")
        print("4. Back")

        choice = input("Choose an option: ")

        # Add Train
        if choice == "1":

            train_name = input("Enter train name: ").strip()

            if train_name:

                add_train(train_name)

            else:

                print("Train name cannot be empty!")

        # View Trains
        elif choice == "2":

            list_train()

        # Delete Train
        elif choice == "3":
            list_train()
            train_id = input("\nEnter Train ID to delete: ").strip()
            if not train_id.isdigit():
                print("Invalid Train ID!")
                continue
            train_id = int(train_id)
            conn = get_connection()
            if conn:
                cursor = conn.cursor()
                try:
                    cursor.execute(
                    "SELECT train_name FROM trains WHERE train_id = %s",
                    (train_id,)
                    )

                    train = cursor.fetchone()

                    if not train:
                        print("Train not found!")
                        continue

                    train_name = train[0]

                    # Check for associated schedules
                    cursor.execute(
                        "SELECT COUNT(*) FROM train_schedules WHERE train_id = %s",
                        (train_id,)
                        )
                    schedule_count = cursor.fetchone()[0]

                    # Check for associated coaches
                    cursor.execute(
                        "SELECT COUNT(*) FROM coaches WHERE train_id = %s",
                        (train_id,)
                        )
                    coach_count = cursor.fetchone()[0]

                    if schedule_count > 0 or coach_count > 0:
                        print("\nCannot delete this train!")

                        if schedule_count > 0:
                            print(f"Associated schedules: {schedule_count}")

                        if coach_count > 0:
                            print(f"Associated coaches: {coach_count}")

                        print("Delete or manage the associated records first.")

                    else:
                        confirm = input(
                        f"\nDelete train '{train_name}'? (y/n): "
                        ).lower()

                        if confirm == "y":
                            cursor.execute(
                                "DELETE FROM trains WHERE train_id = %s",
                                (train_id,)
                                )
                            conn.commit()
                            print(f"Train '{train_name}' deleted successfully!")

                        else:
                            print("Deletion cancelled.")

                except Exception as e:
                    conn.rollback()
                    print("Error deleting train:", e)

                finally:
                    cursor.close()
                    conn.close()

        # Back
        elif choice == "4":
            return

        else:
            print("Invalid choice!")

def manage_stations():
    while True:
        print("\n========== MANAGE TRAINS ==========")
        print("1. Add Station")
        print("2. View Stations")
        print("3. Delete Station")
        print("4. Back")
        
        choice = input("Choose an option: ")

        if choice=="1":
            station_name=input("Enter Station Name: ").strip()
            city_name=input("Enter City Name: ").strip()
            if station_name and city_name:
                add_station(station_name, city_name)
            else:
                print("Invalid Input!!!")

        elif choice=="2":
            list_stations()

        elif choice == "3":
            list_stations()
            station_id = input("\nEnter Station ID to delete: ").strip()
            if not station_id.isdigit():
                print("Invalid Station ID!")
                continue
            station_id = int(station_id)
            conn = get_connection()
            if conn:
                cursor = conn.cursor()
            try:
            # Check whether station exists
                cursor.execute(
                    "SELECT station_name FROM stations WHERE station_id = %s",
                    (station_id,)
                )

                station = cursor.fetchone()

                if not station:
                    print("Station not found!")
                    continue
                station_name = station[0]
                # Check associated train routes
                cursor.execute(
                    "SELECT COUNT(*) FROM train_routes WHERE station_id = %s",
                    (station_id,)
                )
                route_count = cursor.fetchone()[0]
                # Check associated schedule stops
                cursor.execute(
                    """
                    SELECT COUNT(*)
                    FROM schedule_stops
                    WHERE station_id = %s
                    """,
                    (station_id,)
                )

                schedule_stop_count = cursor.fetchone()[0]

                if route_count > 0 or schedule_stop_count > 0:
                    print("\nCannot delete this station!")

                    if route_count > 0:
                        print(f"Associated train routes: {route_count}")

                    if schedule_stop_count > 0:
                        print(f"Associated schedule stops: {schedule_stop_count}")

                    print("This station is being used by other railway records.")

                else:
                    confirm = input(
                        f"\nAre you sure you want to delete '{station_name}'? (y/n): "
                    ).lower()
                    if confirm == "y":
                        cursor.execute(
                            "DELETE FROM stations WHERE station_id = %s",
                            (station_id,)
                        )
                        conn.commit()
                        print(f"\nStation '{station_name}' deleted successfully!")
                    else:
                        print("Station deletion cancelled.")

            except Exception as e:
                conn.rollback()
                print("\nError deleting station:", e)

            finally:
                cursor.close()
                conn.close()

        elif choice=="4":
            return
        else:
            print("Invalid Choice!!")


def manage_schedules():

    while True:

        print("\n========== MANAGE SCHEDULES ==========")
        print("1. Add Schedule")
        print("2. View Schedules")
        print("3. View Schedule Details")
        print("4. Activate/Deactivate Schedule")
        print("5. Back")

        choice = input("Choose an option: ").strip()

        # Add Schedule
        if choice == "1":
            list_train()

            train_id = input("\nEnter Train ID: ").strip()

            if not train_id.isdigit():
                print("Invalid Train ID!")
                continue

            train_id = int(train_id)

            schedule_name = input("Enter Schedule Name: ").strip()

            direction = input(
                "Enter Direction (FORWARD/RETURN): "
            ).strip().upper()

            train_number = input("Enter Train Number: ").strip()

            if not schedule_name or not train_number:
                print("Schedule name and train number cannot be empty!")
                continue

            if direction not in ("FORWARD", "RETURN"):
                print("Invalid direction!")
                continue

            # Retrieve train route in the selected direction
            conn = get_connection()

            if conn:
                cursor = conn.cursor()

                try:

                    order = "ASC" if direction == "FORWARD" else "DESC"

                    query = f"""
                        SELECT
                            s.station_name,
                            tr.route_id
                        FROM train_routes tr
                        JOIN stations s
                            ON tr.station_id = s.station_id
                        WHERE tr.train_id = %s
                        ORDER BY tr.stop_order {order}
                    """

                    cursor.execute(query, (train_id,))
                    route_stops = cursor.fetchall()

                    if len(route_stops) < 2:
                        print("This train does not have a valid route!")
                        continue

                    print("\n========== ROUTE STOPS ==========")

                    for index, stop in enumerate(route_stops, start=1):
                        print(f"{index}. {stop[0]}")

                    print("\nEnter arrival and departure times for each station.")
                    print("Use HH:MM:SS format.")
                    print("For the first station, arrival can be NULL.")
                    print("For the last station, departure can be NULL.")

                    stop_times = []

                    for stop in route_stops:

                        station_name = stop[0]

                        print(f"\nStation: {station_name}")

                        arrival_time = input(
                            "Arrival Time (HH:MM:SS or blank): "
                        ).strip()

                        departure_time = input(
                            "Departure Time (HH:MM:SS or blank): "
                        ).strip()

                        arrival_time = arrival_time if arrival_time else None
                        departure_time = departure_time if departure_time else None

                        stop_times.append(
                            (arrival_time, departure_time)
                        )

                    # Call existing schedule creation function
                    add_schedule(
                        train_id,
                        schedule_name,
                        direction,
                        train_number,
                        stop_times
                    )

                except Exception as e:
                    print("Error adding schedule:", e)

                finally:
                    cursor.close()
                    conn.close()

        # View Schedules
        elif choice == "2":
            list_schedules()

        # View Schedule Details
        elif choice == "3":
            list_schedules()

            schedule_id = input(
                "\nEnter Schedule ID to view details: "
            ).strip()

            if not schedule_id.isdigit():
                print("Invalid Schedule ID!")
                continue

            get_schedule_stops(int(schedule_id))

        # Activate / Deactivate Schedule
        elif choice == "4":
            list_schedules()
            schedule_id = input(
                "\nEnter Schedule ID: "
            ).strip()

            if not schedule_id.isdigit():
                print("Invalid Schedule ID!")
                continue

            schedule_id = int(schedule_id)

            conn = get_connection()

            if conn:
                cursor = conn.cursor()

                try:
                    cursor.execute("""
                        SELECT schedule_name, is_active
                        FROM train_schedules
                        WHERE schedule_id = %s
                    """, (schedule_id,))

                    schedule = cursor.fetchone()

                    if not schedule:
                        print("Schedule not found!")
                        continue

                    schedule_name = schedule[0]
                    current_status = schedule[1]

                    print(f"\nSchedule: {schedule_name}")
                    print(
                        f"Current Status: "
                        f"{'Active' if current_status else 'Inactive'}"
                    )
                    if current_status:
                        confirm = input(
                            "Deactivate this schedule? (y/n): "
                        ).strip().lower()
                        if confirm == "y":
                            update_schedule_status(schedule_id, False)
                        else:
                            print("Operation cancelled.")
                    else:
                        confirm = input(
                            "Activate this schedule? (y/n): "
                        ).strip().lower()
                        if confirm == "y":
                            update_schedule_status(schedule_id, True)
                        else:
                            print("Operation cancelled.")

                except Exception as e:
                    print("Error managing schedule:", e)

                finally:
                    cursor.close()
                    conn.close()

        # Back
        elif choice == "5":
            return
        
        else:
            print("Invalid choice!")


from db import get_connection


def manage_fares():

    while True:

        print("\n========== MANAGE FARES ==========")
        print("1. View Fares")
        print("2. Update Fare")
        print("3. Back")

        choice = input("Choose an option: ").strip()

        # View fares
        if choice == "1":

            conn = get_connection()

            if conn:
                cursor = conn.cursor()

                try:
                    query = """
                        SELECT
                            ss.schedule_id,
                            t.train_name,
                            ts.train_number,
                            s1.station_name AS source_station,
                            s2.station_name AS destination_station,
                            sg.segment_id,
                            sg.fare
                        FROM schedule_segments sg
                        JOIN train_schedules ss
                            ON sg.schedule_id = ss.schedule_id
                        JOIN trains t
                            ON ss.train_id = t.train_id
                        JOIN schedule_stops st1
                            ON sg.from_stop_id = st1.schedule_stop_id
                        JOIN schedule_stops st2
                            ON sg.to_stop_id = st2.schedule_stop_id
                        JOIN train_routes tr1
                            ON st1.route_id = tr1.route_id
                        JOIN train_routes tr2
                            ON st2.route_id = tr2.route_id
                        JOIN stations s1
                            ON tr1.station_id = s1.station_id
                        JOIN stations s2
                            ON tr2.station_id = s2.station_id
                        ORDER BY ss.schedule_id, sg.segment_order
                    """

                    cursor.execute(query)
                    fares = cursor.fetchall()

                    if not fares:
                        print("\nNo fare records found!")

                    else:
                        print("\n========== SEGMENT FARES ==========")

                        for fare in fares:

                            print(f"""
Schedule ID       : {fare[0]}
Train Name       : {fare[1]}
Train Number     : {fare[2]}
From             : {fare[3]}
To                : {fare[4]}
Segment ID       : {fare[5]}
Fare             : {fare[6]} BDT
-----------------------------------
""")

                except Exception as e:
                    print("Error displaying fares:", e)

                finally:
                    cursor.close()
                    conn.close()

        # Update fare
        elif choice == "2":

            segment_id = input("Enter Segment ID: ").strip()

            if not segment_id.isdigit():
                print("Invalid Segment ID!")
                continue

            new_fare = input("Enter new fare (BDT): ").strip()

            try:
                new_fare = float(new_fare)

                if new_fare <= 0:
                    print("Fare must be greater than zero!")
                    continue

            except ValueError:
                print("Invalid fare amount!")
                continue

            conn = get_connection()

            if conn:
                cursor = conn.cursor()

                try:
                    # Check whether segment exists
                    cursor.execute(
                        """
                        SELECT segment_id, fare
                        FROM schedule_segments
                        WHERE segment_id = %s
                        """,
                        (segment_id,)
                    )

                    segment = cursor.fetchone()

                    if not segment:
                        print("\nSegment not found!")

                    else:
                        old_fare = segment[1]

                        cursor.execute(
                            """
                            UPDATE schedule_segments
                            SET fare = %s
                            WHERE segment_id = %s
                            """,
                            (new_fare, segment_id)
                        )

                        conn.commit()

                        print("\nFare updated successfully!")
                        print(f"Previous Fare : {old_fare} BDT")
                        print(f"New Fare      : {new_fare} BDT")

                except Exception as e:
                    conn.rollback()
                    print("Error updating fare:", e)

                finally:
                    cursor.close()
                    conn.close()

        # Back
        elif choice == "3":
            break

        else:
            print("Invalid choice! Please try again.")


def view_users():
    conn = get_connection()
    if conn:
        cursor = conn.cursor()

        try:
            query = """
                SELECT user_id, full_name, phone, email, created_at
                FROM users
                ORDER BY user_id
            """
            cursor.execute(query)
            users = cursor.fetchall()

            if not users:
                print("\nNo registered users found!")

            else:
                print("\n========== REGISTERED USERS ==========")

                for user in users:
                    print(f"""
User ID     : {user[0]}
Full Name   : {user[1]}
Phone       : {user[2]}
Email       : {user[3]}
Registered  : {user[4]}
-------------------------------------
""")

        except Exception as e:
            print("Error displaying users:", e)

        finally:
            cursor.close()
            conn.close()



def admin_dashboard():

    while True:

        print("\n========== ADMIN DASHBOARD ==========")
        print("1. Manage Trains")
        print("2. Manage Stations")
        print("3. Manage Schedules")
        print("4. Manage Fares")
        print("5. View Users")
        print("6. Logout")

        choice = input("Choose an option: ")

        if choice == "1":
            manage_trains()

        elif choice == "2":
            manage_stations()

        elif choice == "3":
            manage_schedules()

        elif choice == "4":
            manage_fares()

        elif choice == "5":
            view_users()

        elif choice == "6":
            print("Logging out...")
            break

        else:
            print("Invalid choice.")


