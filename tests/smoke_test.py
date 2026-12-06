"""End-to-end check of passenger and admin flows against a freshly initialised database.
Run:  python manage.py init-db --yes   then   python tests/smoke_test.py
"""
import re
import sys
import threading
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from platform_one import create_app, db  # noqa: E402
from platform_one.errors import ServiceError  # noqa: E402
from platform_one.services import booking  # noqa: E402

app = create_app()
fails = []


def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  {extra}"))
    if not cond:
        fails.append(name)


def token(c, url):
    m = re.search(r'name="csrf_token" value="([^"]+)"', c.get(url).get_data(as_text=True))
    return m.group(1) if m else ""


def post(c, url, data, page):
    return c.post(url, data=dict(data, csrf_token=token(c, page)), follow_redirects=True)


def login(email, pw, admin=False):
    c = app.test_client()
    url = "/admin/login" if admin else "/login"
    r = c.post(url, data={"csrf_token": token(c, url), "email": email, "password": pw})
    return c, r


# ---------- accounts ----------
c = app.test_client()
check("login page", c.get("/login").status_code == 200 and b"Admin login" in c.get("/login").data)
check("csrf required", c.post("/login", data={"email": "x", "password": "y"}).status_code == 400)
r = post(c, "/register", {"full_name": "Samin Jawad", "phone": "01711223344", "email": "samin@example.com",
                          "password": "short", "confirm": "short"}, "/register")
check("short password rejected", b"at least 8" in r.data)
r = post(c, "/register", {"full_name": "Samin Jawad", "phone": "01711223344", "email": "samin@example.com",
                          "password": "Passw0rd!", "confirm": "Passw0rd!"}, "/register")
check("register ok", b"Account created" in r.data)
r = post(c, "/register", {"full_name": "Samin Jawad", "phone": "01711223344", "email": "samin@example.com",
                          "password": "Passw0rd!", "confirm": "Passw0rd!"}, "/register")
check("duplicate rejected", b"already exists" in r.data)
r = post(app.test_client(), "/register", {"full_name": "Other Person", "phone": "01822334455", "email": "other@example.com",
                                          "password": "Passw0rd!", "confirm": "Passw0rd!"}, "/register")

pc, r = login("samin@example.com", "wrong")
check("wrong password rejected", r.status_code == 401)
pc, r = login("samin@example.com", "Passw0rd!")
check("passenger login", r.status_code == 302 and "/passenger" in r.location)
with app.app_context():
    stored = db.query("SELECT password FROM users WHERE email='samin@example.com'", one=True)["password"]
check("passenger password is hashed", stored.startswith(("scrypt:", "pbkdf2:")))

ac, r = login("admin@railway.com", "bad", admin=True)
check("admin wrong password rejected", r.status_code == 401)
ac, r = login("admin@railway.com", "system123", admin=True)
check("admin login (legacy password)", r.status_code == 302 and "/admin" in r.location)
with app.app_context():
    stored = db.query("SELECT password FROM admins WHERE email='admin@railway.com'", one=True)["password"]
check("admin password re-hashed after first login", stored.startswith(("scrypt:", "pbkdf2:")))
ac, r = login("admin@railway.com", "system123", admin=True)
check("admin can log in again after re-hash", r.status_code == 302)
check("passenger blocked from admin", pc.get("/admin/").status_code == 403)
check("admin blocked from passenger pages", ac.get("/passenger/").status_code == 403)
check("anonymous redirected", app.test_client().get("/passenger/").status_code == 302)

# ---------- passenger journey ----------
with app.app_context():
    sch = db.query("SELECT schedule_id FROM train_schedules WHERE is_active ORDER BY schedule_id LIMIT 1", one=True)["schedule_id"]
    stops = db.query("""SELECT tr.station_id, ss.stop_order FROM schedule_stops ss JOIN train_routes tr ON tr.route_id=ss.route_id
                        WHERE ss.schedule_id=%s ORDER BY ss.stop_order""", (sch,))
    a, b, mid = stops[0]["station_id"], stops[-1]["station_id"], stops[1]["station_id"]
    full_fare = db.query("SELECT SUM(fare) f FROM schedule_segments WHERE schedule_id=%s", (sch,), one=True)["f"]
d1 = (date.today() + timedelta(days=1)).isoformat()
check("home page", pc.get("/passenger/").status_code == 200)
r = pc.get(f"/passenger/search?source={a}&destination={b}&date={d1}")
check("search shows fare and seats", r.status_code == 200 and b"Select seats" in r.data and b"BDT" in r.data)
check("today rejected", b"tomorrow" in pc.get(f"/passenger/search?source={a}&destination={b}&date={date.today().isoformat()}", follow_redirects=True).data.lower())
check("beyond window rejected", b"latest date" in pc.get(f"/passenger/search?source={a}&destination={b}&date={(date.today()+timedelta(days=30)).isoformat()}", follow_redirects=True).data)
r = pc.get(f"/passenger/book/{sch}?source={a}&destination={b}&date={d1}")
check("seat map", r.status_code == 200 and b'name="seat"' in r.data)
seat_ids = re.findall(r'name="seat" value="(\d+)"', r.get_data(as_text=True))
page = f"/passenger/book/{sch}?source={a}&destination={b}&date={d1}"
base = {"source": a, "destination": b, "date": d1}

r = post(pc, f"/passenger/pay/{sch}", dict(base, seat=seat_ids[:2]), page)
total = Decimal(str(full_fare)) * 2
check("payment page shows total", r.status_code == 200 and f"{total:,.2f}".encode() in r.data, r.data[:0])
r = post(pc, f"/passenger/pay/{sch}", dict(base), page)
check("no seats rejected", b"at least one seat" in r.data)

def confirm(cl, ids, method="bKash", amount=None, src=a, dst=b, d=d1):
    return post(cl, f"/passenger/confirm/{sch}", {"source": src, "destination": dst, "date": d, "seat": ids,
                                                   "method": method, "amount": amount}, page)

r = confirm(pc, seat_ids[:2], amount=str(total - 1))
check("wrong amount rejected (stays on payment page)", b"Incorrect payment amount" in r.data and b"Pay for your seats" in r.data)
r = confirm(pc, seat_ids[:2], method="Rocket", amount=str(total))
check("wrong method rejected", b"bKash or Nagad" in r.data)
with app.app_context():
    n = db.query("SELECT COUNT(*) n FROM bookings", one=True)["n"]
check("no booking created by failed payments", n == 0)
r = confirm(pc, seat_ids[:2], amount=f"{total:.2f}")
check("pay and book", b"Payment successful" in r.data and b"Your ticket" in r.data)
with app.app_context():
    bk = db.query("SELECT booking_id, total_fare, payment_method, seat_count, booking_status FROM bookings ORDER BY booking_id DESC LIMIT 1", one=True)
check("total_fare and payment_method stored", bk["total_fare"] == total and bk["payment_method"] == "bKash" and bk["seat_count"] == 2, str(bk))
tid = bk["booking_id"]
check("ticket shows amount", f"{total:,.2f}".encode() in pc.get(f"/passenger/ticket/{tid}").data)
r = confirm(pc, seat_ids[:1], amount=f"{Decimal(str(full_fare)):.2f}")
check("double booking blocked", b"just booked" in r.data)
with app.app_context():
    mid_fare = db.query("SELECT SUM(fare) f FROM schedule_segments WHERE schedule_id=%s AND segment_order>=2 AND segment_order<%s", (sch, len(stops)), one=True)["f"]
r = confirm(pc, seat_ids[:1], src=mid, amount=f"{Decimal(str(mid_fare)):.2f}")
check("overlapping segment blocked", b"just booked" in r.data)
other, _ = login("other@example.com", "Passw0rd!")
check("other user cannot open ticket", other.get(f"/passenger/ticket/{tid}").status_code == 404)
r = post(other, f"/passenger/cancel/{tid}", {}, "/passenger/bookings")
check("other user cannot cancel", b"Booking not found" in r.data or r.status_code == 404)
check("cancel confirmation page", b"refund" in pc.get(f"/passenger/cancel/{tid}").data.lower())
r = post(pc, f"/passenger/cancel/{tid}", {}, f"/passenger/cancel/{tid}")
check("cancel", b"Booking cancelled" in r.data)
r = confirm(pc, seat_ids[:1], method="Nagad", amount=f"{Decimal(str(full_fare)):.2f}")
check("seat reusable after cancel (Nagad)", b"Payment successful" in r.data)
check("pages render", all(pc.get(u).status_code == 200 for u in ("/passenger/bookings", "/passenger/trains", f"/passenger/trains/{sch}", "/passenger/stations", "/account")))

# ---------- admin ----------
for u in ("/admin/", "/admin/stations", "/admin/trains", "/admin/schedules", "/admin/fares", "/admin/users", f"/admin/schedules/{sch}", "/admin/trains/1"):
    check("admin " + u, ac.get(u).status_code == 200)
check("overview shows collected fare", b"Collected" in ac.get("/admin/").data)
check("users page lists passenger", b"samin@example.com" in ac.get("/admin/users").data)
r = post(ac, "/admin/stations", {"station_name": "Test Junction", "city": "Testville"}, "/admin/stations")
check("add station", b"Station added" in r.data and b"Test Junction" in r.data)
with app.app_context():
    sid = db.query("SELECT station_id FROM stations WHERE station_name='Test Junction'", one=True)["station_id"]
    used = a
r = post(ac, f"/admin/stations/{sid}/delete", {}, "/admin/stations")
check("delete unused station", b"deleted" in r.data)
r = post(ac, f"/admin/stations/{used}/delete", {}, "/admin/stations")
check("cannot delete station on a route", b"Cannot delete" in r.data)

r = post(ac, "/admin/trains", {"train_name": "Test Express", "coach_name": "KA", "total_seats": "10"}, "/admin/trains")
check("add train with first coach", b"Test Express" in r.data and b"Train created" in r.data)
with app.app_context():
    tr = db.query("SELECT train_id, total_seats FROM trains WHERE train_name='Test Express'", one=True)
    sts = [s["station_id"] for s in db.query("SELECT station_id FROM stations ORDER BY station_id LIMIT 3")]
check("train total_seats set", tr["total_seats"] == 10)
r = post(ac, f"/admin/trains/{tr['train_id']}/coach", {"coach_name": "KHA", "total_seats": "5"}, f"/admin/trains/{tr['train_id']}")
check("add coach", b"Coach added" in r.data)
with app.app_context():
    check("train total_seats updated", db.query("SELECT total_seats FROM trains WHERE train_id=%s", (tr["train_id"],), one=True)["total_seats"] == 15)
for i, s in enumerate(sts, 1):
    post(ac, f"/admin/trains/{tr['train_id']}/stop", {"station_id": s, "stop_order": i}, f"/admin/trains/{tr['train_id']}")
r = post(ac, f"/admin/trains/{tr['train_id']}/delete", {}, "/admin/trains")
check("cannot delete train with coaches", b"Cannot delete" in r.data)
r = ac.get(f"/admin/schedules/new?train_id={tr['train_id']}&direction=FORWARD")
check("new schedule form", r.status_code == 200 and b'name="dep0"' in r.data)
form = {"train_id": tr["train_id"], "direction": "FORWARD", "schedule_name": "Test Run", "train_number": "999",
        "dep0": "08:00", "arr1": "09:00", "dep1": "09:05", "arr2": "10:00"}
r = post(ac, "/admin/schedules/new", form, f"/admin/schedules/new?train_id={tr['train_id']}&direction=FORWARD")
check("create schedule, lands on fares", b"Set its segment fares" in r.data and b"Not set" in r.data)
with app.app_context():
    new_sch = db.query("SELECT schedule_id FROM train_schedules WHERE train_number='999'", one=True)["schedule_id"]
    segs = db.query("SELECT segment_id FROM schedule_segments WHERE schedule_id=%s ORDER BY segment_order", (new_sch,))
r = pc.get(f"/passenger/search?source={sts[0]}&destination={sts[2]}&date={d1}")
check("unpriced schedule cannot be booked", b"Not priced yet" in r.data)
check("bad fare rejected", b"greater than zero" in post(ac, f"/admin/fares/{segs[0]['segment_id']}", {"fare": "0", "schedule": new_sch}, "/admin/fares").data)
check("text fare rejected", b"as a number" in post(ac, f"/admin/fares/{segs[0]['segment_id']}", {"fare": "abc", "schedule": new_sch}, "/admin/fares").data)
post(ac, f"/admin/fares/{segs[0]['segment_id']}", {"fare": "100", "schedule": new_sch}, "/admin/fares")
post(ac, f"/admin/fares/{segs[1]['segment_id']}", {"fare": "50.50", "schedule": new_sch}, "/admin/fares")
r = pc.get(f"/passenger/search?source={sts[0]}&destination={sts[2]}&date={d1}")
check("priced schedule bookable, fare = sum of segments", b"150.50" in r.data and b"Select seats" in r.data)
r = post(ac, f"/admin/schedules/{new_sch}/toggle", {}, "/admin/schedules")
check("deactivate schedule", b"deactivated" in r.data)
check("inactive schedule hidden from search", b"Test Run" not in pc.get(f"/passenger/search?source={sts[0]}&destination={sts[2]}&date={d1}").data and b"999" not in pc.get(f"/passenger/search?source={sts[0]}&destination={sts[2]}&date={d1}").data)

# ---------- concurrency: 12 people, one seat ----------
with app.app_context():
    ids = []
    for i in range(12):
        row = db.query("SELECT user_id FROM users WHERE email=%s", (f"c{i}@x.com",), one=True)
        if not row:
            from platform_one.services import users as U
            ids.append(U.create_user(f"U{i}", f"019000000{i:02d}", f"c{i}@x.com", "password1"))
        else:
            ids.append(row["user_id"])
    seat = db.query("SELECT s.seat_id FROM seats s JOIN coaches c ON c.coach_id=s.coach_id JOIN train_schedules t ON t.train_id=c.train_id WHERE t.schedule_id=%s LIMIT 1 OFFSET 30", (sch,), one=True)["seat_id"]
res = []
d2 = date.today() + timedelta(days=2)
def go(u):
    with app.app_context():
        try:
            booking.book_ticket(u, sch, a, b, d2, [seat], "bKash", Decimal(str(full_fare))); res.append("ok")
        except ServiceError:
            res.append("blocked")
        except Exception as e:
            res.append(type(e).__name__)
ts = [threading.Thread(target=go, args=(u,)) for u in ids]
[t.start() for t in ts]; [t.join() for t in ts]
check("12 simultaneous bookings, exactly one wins", res.count("ok") == 1 and res.count("blocked") == 11, str(res))

print("\n%d failure(s)" % len(fails))
sys.exit(1 if fails else 0)
