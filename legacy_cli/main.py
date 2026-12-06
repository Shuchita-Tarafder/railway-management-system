from auth import register_user, login_user, change_password

from admin import admin_auth
from stations import list_stations
from train import list_train

from schedule import (
    list_schedules,
    get_schedule_stops,
    search_schedules
)

from seat import get_available_seats, list_available_seats

from booking import (
    book_ticket,
    view_bookings,
    cancel_booking
)

from display import display_ticket

from db import get_connection
from datetime import date, timedelta
import calendar
import re


def select_station(message, excluded_station=None):

    conn = get_connection()

    if conn:

        cursor = conn.cursor()

        try:
            if excluded_station is None:

                cursor.execute("""
                    SELECT station_id, station_name
                    FROM stations
                    ORDER BY station_name
                """)

            else:

                cursor.execute("""
                    SELECT station_id, station_name
                    FROM stations
                    WHERE station_id != %s
                    ORDER BY station_name
                """, (excluded_station,))

            stations = cursor.fetchall()

            if not stations:
                print("No stations found!")
                return None

            print(f"\n========== SELECT {message} ==========\n")

            for index, station in enumerate(stations, start=1):

                print(f"{index}. {station[1]}")

            try:

                choice = int(input("\nEnter your choice: "))

                if choice < 1 or choice > len(stations):

                    print("Invalid station selection!")
                    return None

                return stations[choice - 1][0]

            except ValueError:

                print("Please enter a valid number.")
                return None

        finally:

            cursor.close()
            conn.close()

    return None


# -----------------------------------------
# Helper function: Select/validate journey date
# -----------------------------------------

def print_month_calendar(year, month, first_date, last_date):
    """Print a month matrix and mark selectable dates with brackets."""
    cal = calendar.Calendar(firstweekday=calendar.MONDAY)
    month_name = calendar.month_name[month]
    print(f"\n          {month_name.upper()} {year}")
    print(" Mon  Tue  Wed  Thu  Fri  Sat  Sun")

    for week in cal.monthdayscalendar(year, month):
        cells = []
        for day in week:
            if day == 0:
                cells.append("    ")
            else:
                current = date(year, month, day)
                if first_date <= current <= last_date:
                    cells.append(f"[{day:2d}] ")
                else:
                    cells.append(f" {day:2d}  ")
        print("".join(cells))


def select_journey_date():
    """Allow journey dates from tomorrow through 10 days ahead, inclusive."""
    today = date.today()
    first_date = today + timedelta(days=1)
    last_date = today + timedelta(days=10)

    print("\n========== JOURNEY DATE BOOKING WINDOW ==========")
    print(f"Selectable dates: {first_date.strftime('%d %B %Y')} - "
          f"{last_date.strftime('%d %B %Y')}")
    print("Dates in brackets [ ] are available for booking.")

    # Print every month intersecting the booking window.
    month_cursor = first_date.replace(day=1)
    final_month = last_date.replace(day=1)
    months = []
    while month_cursor <= final_month:
        months.append((month_cursor.year, month_cursor.month))
        if month_cursor.month == 12:
            month_cursor = date(month_cursor.year + 1, 1, 1)
        else:
            month_cursor = date(month_cursor.year, month_cursor.month + 1, 1)

    # Display two month calendars side-by-side if the range crosses months.
    if len(months) == 2:
        cal_texts = []
        for year, month in months:
            lines = []
            cal = calendar.Calendar(firstweekday=calendar.MONDAY)
            lines.append(f"       {calendar.month_name[month].upper()} {year}")
            lines.append(" Mon Tue Wed Thu Fri Sat Sun")
            for week in cal.monthdayscalendar(year, month):
                cells = []
                for day in week:
                    if day == 0:
                        cells.append("   ")
                    else:
                        current = date(year, month, day)
                        if first_date <= current <= last_date:
                            cells.append(f"[{day:2d}]")
                        else:
                            cells.append(f" {day:2d} ")
                lines.append(" ".join(cells))
            cal_texts.append(lines)
        width = max(len(line) for line in cal_texts[0])
        print()
        for row in range(max(len(cal_texts[0]), len(cal_texts[1]))):
            left = cal_texts[0][row] if row < len(cal_texts[0]) else ""
            right = cal_texts[1][row] if row < len(cal_texts[1]) else ""
            print(left.ljust(width + 4) + right)
    else:
        print_month_calendar(first_date.year, first_date.month, first_date, last_date)

    while True:
        user_input = input("\nEnter Journey Date (YYYY-MM-DD): ").strip()
        try:
            selected_date = date.fromisoformat(user_input)
        except ValueError:
            print("Invalid date. Use YYYY-MM-DD.")
            continue

        if selected_date < first_date:
            print("Past dates and today are not bookable. Select tomorrow or later.")
            continue
        if selected_date > last_date:
            print(f"Date is outside the booking window. Latest allowed date: {last_date.isoformat()}")
            continue
        return selected_date


def validate_phone_number():
    """Require an 11-digit phone number (digits only)."""
    while True:
        phone = input("Enter phone (11 digits): ").strip()
        if re.fullmatch(r"\d{11}", phone):
            return phone
        print("Invalid phone number. It must contain exactly 11 digits.")


# -----------------------------------------
# Helper function: Display available seats
# -----------------------------------------

def show_available_seats(schedule_id, journey_date,
                         source_station, destination_station):

    available_seats = get_available_seats(
        schedule_id,
        journey_date,
        source_station,
        destination_station
    )

    if not available_seats:
        print("\nNo seats are available for this journey.")
        return []

    print("\n========== AVAILABLE SEATS ==========")

    current_coach = None

    for seat in available_seats:

        seat_id, coach_id, coach_name, seat_number = seat

        if current_coach != coach_name:
            current_coach = coach_name
            print(f"\nCoach {coach_name}:")

        print(
            f"  {coach_name}-{seat_number} "
            f"(Seat ID: {seat_id})"
        )

    print("=====================================")

    return available_seats


# -----------------------------------------
# Helper function: Select seats
# -----------------------------------------

def select_seats(available_seats):

    seat_ids = []

    seat_map = {}

    for seat in available_seats:

        seat_id, coach_id, coach_name, seat_number = seat

        seat_label = f"{coach_name}-{seat_number}"

        seat_map[seat_label] = seat_id

    print("\nExample seat selection: KA-37, GHA-23")

    user_input = input(
        "Enter your selected seats separated by commas: "
    )

    selected_labels = [
        label.strip()
        for label in user_input.split(",")
    ]

    for label in selected_labels:

        if label not in seat_map:
            print(f"Invalid or unavailable seat: {label}")
            return None

        seat_ids.append(seat_map[label])

    if not seat_ids:
        print("You must select at least one seat.")
        return None

    if len(seat_ids) != len(set(seat_ids)):
        print("You cannot select the same seat more than once.")
        return None

    return seat_ids


# -----------------------------------------
# Main user menu
# -----------------------------------------

def user_menu(current_user):

    while True:

        print("\n")
        print("=" * 45)
        print("          RAILWAY TICKET BOOKING")
        print("=" * 45)

        print("1. View Stations")
        print("2. View Trains")
        print("3. View Train Schedules")
        print("4. Book Ticket")
        print("5. View My Bookings")
        print("6. Display Ticket")
        print("7. Cancel Booking")
        print("8. Change Password")
        print("9. Logout")

        print("=" * 45)

        choice = input("Enter your choice: ")

        # ---------------------------------
        # 1. View stations
        # ---------------------------------

        if choice == "1":

            list_stations()

        # ---------------------------------
        # 2. View trains
        # ---------------------------------

        elif choice == "2":

            list_train()

        # ---------------------------------
        # 3. View schedules
        # ---------------------------------

        elif choice == "3":

            list_schedules()

        # ---------------------------------
        # 4. Book ticket
        # ---------------------------------

        elif choice == "4":

            print("\n========== BOOK TICKET ==========")

            try:
                # Step 1: Select source station
                source_station = select_station("SOURCE STATION")

                if source_station is None:
                    continue

                # Step 2: Select destination station
                destination_station = select_station(
                    "DESTINATION STATION",
                    source_station
                )

                if destination_station is None:
                    continue

                # Step 3: Search matching train schedules
                matching_schedules = search_schedules(
                    source_station,
                    destination_station
                )

                if not matching_schedules:
                    print("\nNo trains are available for this route.")
                    continue

                # Step 4: Display matching trains
                print("\n========== AVAILABLE TRAINS ==========\n")

                for index, schedule in enumerate(
                    matching_schedules, start=1
                ):

                    schedule_id, train_name, train_number = schedule

                    print(f"{index}. {train_name}")
                    print(f"   Train Number: {train_number}")
                    print()

                # Step 5: Select a train
                selected_train = int(
                    input("Select your train: ")
                )

                if selected_train < 1 or selected_train > len(matching_schedules):
                    print("Invalid train selection!")
                    continue

                schedule_id = matching_schedules[selected_train - 1][0]

                # Step 6: Enter journey date
                journey_date = select_journey_date()

                # Step 7: Display available seats
                available_seats = list_available_seats(
                    schedule_id,
                    journey_date,
                    source_station,
                    destination_station
                )

                if not available_seats:
                    continue

                # Step 8: Select seats
                seat_ids = select_seats(available_seats)

                if seat_ids is None:
                    continue

                # Step 9: Confirm booking
                print("\nSelected number of seats:", len(seat_ids))

                confirmation = input(
                    "Confirm booking? (yes/no): "
                ).strip().lower()

                if confirmation == "yes":

                    booking_id = book_ticket(
                        current_user,
                        schedule_id,
                        source_station,
                        destination_station,
                        journey_date,
                        seat_ids
                    )

                    if booking_id:
                        print("\nBooking successful!")
                        #display_ticket(booking_id)

                else:
                    print("\nBooking cancelled by user.")

            except ValueError:
                print("Please enter a valid number.")

        # ---------------------------------
        # 5. View bookings
        # ---------------------------------

        elif choice == "5":

            view_bookings(current_user)

        # ---------------------------------
        # 6. Display ticket
        # ---------------------------------

        elif choice == "6":

            try:
                booking_id = int(
                    input("Enter Booking ID: ")
                )

                display_ticket(booking_id)

            except ValueError:
                print("Please enter a valid Booking ID.")

        # ---------------------------------
        # 7. Cancel booking
        # ---------------------------------

        elif choice == "7":

            try:
                booking_id = int(
                    input("Enter Booking ID to cancel: ")
                )

                confirmation = input(
                    "Are you sure you want to cancel? (yes/no): "
                ).lower()

                if confirmation == "yes":

                    cancel_booking(
                        booking_id,
                        current_user
                    )

                else:
                    print("Cancellation stopped.")

            except ValueError:
                print("Please enter a valid Booking ID.")

        # ---------------------------------
        # 8. Change password
        # ---------------------------------

        elif choice == "8":

            old_password = input("Enter your old password: ")
            new_password = input("Enter your new password: ")

            change_password(
                current_user,
                old_password,
                new_password
            )

        # ---------------------------------
        # 9. Logout
        # ---------------------------------

        elif choice == "9":

            print("\nYou have successfully logged out.")
            break

        else:

            print("Invalid choice. Please try again.")


# -----------------------------------------
# Main application
# -----------------------------------------

def main():

    while True:

        print("\n")
        print("=" * 45)
        print("       WELCOME TO RAILWAY BOOKING SYSTEM")
        print("=" * 45)

        print("1. Register")
        print("2. Login")
        print("3. Admin Login")
        print("4. Exit")

        print("=" * 45)

        choice = input("Enter your choice: ")

        # ---------------------------------
        # Register
        # ---------------------------------

        if choice == "1":

            print("\n========== USER REGISTRATION ==========\n")
            full_name = input("Enter full name: ")
            phone = validate_phone_number()
            email = input("Enter email: ")
            password = input("Enter password: ")
            register_user(full_name,phone,email,password)

        # ---------------------------------
        # Login
        # ---------------------------------

        elif choice == "2":

            print("\n========== USER LOGIN ==========\n")
            email = input("Enter Email: ")
            password = input("Enter Password: ")

            current_user = login_user(email, password)

            if current_user:

                user_menu(current_user)

            else:

                print("\nLogin failed. Please try again.")

        elif choice=="3":
            print("\n========== ADMIN LOGIN ==========\n")
            admin_auth()

        # ---------------------------------
        # Exit
        # ---------------------------------

        elif choice == "4":

            print("\nThank you for using our Railway Booking System.")
            break

        else:

            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    main()