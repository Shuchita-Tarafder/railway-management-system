"""Admin commands.

  python manage.py init-db            create the database from database/setup_db.sql (ERASES railway_db)
  python manage.py create-user        add a passenger account interactively
  python manage.py set-password EMAIL change a passenger's or admin's password
"""
import getpass
import sys
from pathlib import Path

import mysql.connector

from platform_one.config import Config

SQL_FILE = Path(__file__).parent / "database" / "setup_db.sql"


def _connect(database=None):
    return mysql.connector.connect(host=Config.DB_HOST, port=Config.DB_PORT, user=Config.DB_USER,
                                   password=Config.DB_PASSWORD, database=database, autocommit=True)


def split_sql(text):
    """Split a script into statements (no stored procedures, so ';' at a line end is enough)."""
    lines = [ln for ln in text.splitlines() if not ln.strip().startswith("--")]
    for chunk in "\n".join(lines).split(";\n"):
        chunk = chunk.strip().rstrip(";").strip()
        if chunk:
            yield chunk


def init_db():
    print(f"This DROPS and recreates the database '{Config.DB_NAME}' on {Config.DB_HOST}.")
    if "--yes" not in sys.argv and input("Type 'yes' to continue: ").strip().lower() != "yes":
        print("Cancelled.")
        return
    conn = _connect()
    cur = conn.cursor()
    for statement in split_sql(SQL_FILE.read_text(encoding="utf-8")):
        cur.execute(statement)
        if cur.with_rows:
            cur.fetchall()
    # setup_db.sql sets the fares before the segments exist, so they would all stay 0: apply them again now
    cur.execute("USE " + Config.DB_NAME)
    for statement in split_sql((SQL_FILE.parent / "seed_fares.sql").read_text(encoding="utf-8")):
        cur.execute(statement)
    conn.close()
    print("Database created from setup_db.sql (stations, trains, schedules, seats, fares, two admin accounts).")
    print("Admin logins from the SQL file: admin@railway.com / system123 and admin@gmail.com / admin123.")
    print("Change them with:  python manage.py set-password EMAIL   (they are re-hashed on first login anyway).")


def create_user():
    from platform_one import create_app
    from platform_one.services import users
    app = create_app()
    name, phone, email = input("Full name: "), input("Phone (11 digits): "), input("Email: ")
    password = getpass.getpass("Password: ")
    with app.app_context():
        users.create_user(name, phone, email, password)
    print("Created.")


def set_password():
    from werkzeug.security import generate_password_hash
    email = (sys.argv[2] if len(sys.argv) > 2 else input("Email: ")).lower()
    password = getpass.getpass("New password (min 8 chars): ")
    if len(password) < 8:
        sys.exit("Password too short.")
    conn = _connect(Config.DB_NAME)
    cur = conn.cursor()
    done = 0
    for table in ("users", "admins"):
        cur.execute(f"UPDATE {table} SET password=%s WHERE email=%s", (generate_password_hash(password), email))
        done += cur.rowcount
    print("Updated." if done else "No such account.")
    conn.close()


if __name__ == "__main__":
    commands = {"init-db": init_db, "create-user": create_user, "set-password": set_password}
    if len(sys.argv) < 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    commands[sys.argv[1]]()
