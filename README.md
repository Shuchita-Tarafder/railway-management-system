# Platform One — Railway Management System (final backend edition)

Flask web app on top of the team's final MySQL schema (`database/setup_db.sql`, unmodified).
Two kinds of login: **Passenger** and **Admin**.

## Run it (5 steps)
1. Install Python 3.10+ and MySQL 8 (or MariaDB 10.5+).
2. `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and fill in your MySQL user/password and a SECRET_KEY.
4. `python manage.py init-db`   (creates `railway_db`, loads the schema, then applies the segment fares from `database/seed_fares.sql`. It asks before wiping an existing `railway_db`; add `--yes` to skip.)
5. `python run.py`  → open http://127.0.0.1:5000

Admin logins come from the SQL file (`admin@railway.com` / `system123`, `admin@gmail.com` / `admin123`).
Passwords are re-hashed on first login. Change them with `python manage.py set-password EMAIL`.
Passengers register on the site. `python manage.py create-user` also works.

## Rules implemented (from the final backend)
- Journey date: tomorrow up to 10 days ahead. No seat limit per booking.
- Seats are tracked per segment; a seat can be re-sold after the passenger gets off. Seats are locked with `FOR UPDATE`; the UNIQUE key is the last guard.
- Fare = sum of segment fares × seats. Payment is simulated (bKash or Nagad, exact amount). Cancelling frees the seats; no refund.
- Admin: stations, trains + coaches (seats auto-created), route stops, schedules with timings, segment fares, users list, overview.
- A schedule with unpriced segments cannot be booked.

## Layout
`platform_one/` app (routes → services → db), `templates/` Jinja HTML, `static/css/style.css`.
`legacy_cli/` the original console programme, untouched. `tests/smoke_test.py` end-to-end test (needs an initialised DB).
`demo/` screenshots and a walkthrough video.

## Things found in the teammate's backend
1. In `setup_db.sql` the fare `UPDATE`s run before segments exist, so every fare stays 0. Fixed by `database/seed_fares.sql`, applied by `init-db`.
2. `trains.total_seats` is NOT NULL with CHECK > 0, so a train cannot be inserted empty. The web form creates the first coach together with the train.
3. Station-delete SQL refers to `schedule_stops.station_id`, which does not exist. The web version checks `train_routes`.
4. `legacy_cli/db.py` hard-codes the root password; the CLI stores plaintext passwords. The web app uses `.env` and hashes.
5. `trains.total_seats` goes stale when coaches change; the web app recomputes it.

Tested on MariaDB 10.11, not MySQL 8.
