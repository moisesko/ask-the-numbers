"""Creates hotel.db: a made-up hotel with 20 rooms and three months of invented bookings."""
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

DB = Path(__file__).with_name("hotel.db")
ROOMS = 20
LAST_UPDATE = "2026-12-01 06:00"  # written by the script, as a daily import would do

TABLES = """
CREATE TABLE rooms    (number INTEGER PRIMARY KEY, base_rate REAL);
CREATE TABLE bookings (code TEXT PRIMARY KEY, guest TEXT, room INTEGER, check_in TEXT, nights INTEGER, status TEXT);
CREATE TABLE nights   (booking TEXT, night TEXT, rate REAL);   -- one row for each night that was not cancelled
CREATE TABLE updates  (finished_at TEXT);
"""


def build(path=DB, seed=5):
    path.unlink(missing_ok=True)
    rnd = random.Random(seed)  # same seed, same data
    db = sqlite3.connect(path)
    db.executescript(TABLES)
    code = 1000
    for i in range(ROOMS):
        room, base = 101 + i, rnd.choice([90.0, 120.0, 165.0])
        db.execute("INSERT INTO rooms VALUES (?, ?)", (room, base))
        day = date(2026, 9, 1) + timedelta(days=rnd.randint(0, 3))
        while day < date(2026, 12, 1):
            nights = min(rnd.choice([1, 2, 2, 3, 3, 4, 7]), (date(2026, 12, 1) - day).days)
            code += 1
            status = "cancelled" if rnd.random() < 0.12 else "confirmed"
            db.execute("INSERT INTO bookings VALUES (?,?,?,?,?,?)",
                       (f"R{code}", f"Guest {code}", room, day.isoformat(), nights, status))
            if status == "confirmed":
                rate = round(base * rnd.uniform(0.9, 1.2), 2)
                db.executemany("INSERT INTO nights VALUES (?,?,?)",
                               [(f"R{code}", (day + timedelta(days=n)).isoformat(), rate) for n in range(nights)])
            day += timedelta(days=nights + rnd.choice([0, 0, 1, 1, 2, 4]))
    db.execute("INSERT INTO updates VALUES (?)", (LAST_UPDATE,))
    db.commit()
    db.close()


if __name__ == "__main__":
    build()
    print("hotel.db created")
