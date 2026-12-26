"""Tests for the rules in the code. They use a scripted model and a database with known numbers."""
import contextlib
import io
import sqlite3
import tempfile
import unittest
from pathlib import Path

import evaluate
from ask import METRICS, PERIODS, answer, calculate, read_choice
from make_data import TABLES, build


def known_database():
    """Two rooms. In October: one stay of 2 nights at 100 euros, one of 1 night at 130, one cancelled."""
    db = sqlite3.connect(":memory:")
    db.executescript(TABLES)
    db.executemany("INSERT INTO rooms VALUES (?, ?)", [(101, 100), (102, 130)])
    db.executemany("INSERT INTO bookings VALUES (?,?,?,?,?,?)", [
        ("R1", "Guest 1001", 101, "2026-10-01", 2, "confirmed"), ("R2", "Guest 1002", 102, "2026-10-05", 1, "confirmed"),
        ("R3", "Guest 1003", 102, "2026-10-09", 3, "cancelled")])
    db.executemany("INSERT INTO nights VALUES (?,?,?)",
                   [("R1", "2026-10-01", 100), ("R1", "2026-10-02", 100), ("R2", "2026-10-05", 130)])
    db.execute("INSERT INTO updates VALUES ('2026-11-01 06:00')")
    return db


def says(metric, period):
    return lambda question: f'{{"metric": "{metric}", "period": "{period}"}}'


class Rules(unittest.TestCase):
    def test_every_metric_gives_the_expected_number(self):
        expected = {"occupancy": 100 * 3 / 62, "average_rate": 110, "room_revenue": 330,
                    "revenue_per_available_room": 330 / 62, "cancellation_rate": 100 / 3, "average_stay": 1.5}
        for metric in METRICS:
            self.assertAlmostEqual(calculate(known_database(), metric, "october_2026"), expected[metric], msg=metric)

    def test_reply_shows_definition_source_and_update_time(self):
        text = answer(known_database(), "Revenue?", says("room_revenue", "october_2026"))
        for part in ("330.0 euros", "Definition:", "Source: table nights", "Last update: 2026-11-01 06:00"):
            self.assertIn(part, text)

    def test_only_approved_choices_are_accepted(self):
        for raw in ("SELECT * FROM bookings", '{"metric": "profit", "period": "october_2026"}',
                    '{"metric": "occupancy", "period": "2027"}', '{"metric": "none", "period": "none"}', "[1]"):
            self.assertIsNone(read_choice(raw), raw)

    def test_refusal_lists_what_can_be_asked(self):
        text = answer(known_database(), "Breakfast?", says("breakfast", "october_2026"))
        self.assertIn("occupancy", text)
        self.assertNotIn("Source", text)

    def test_text_from_the_model_never_reaches_the_database(self):
        db = known_database()
        answer(db, "x", says("occupancy'; DELETE FROM bookings; --", "october_2026"))
        self.assertEqual(db.execute("SELECT COUNT(*) FROM bookings").fetchone()[0], 3)

    def test_empty_period_says_no_data(self):
        self.assertIn("no data", answer(known_database(), "x", says("average_rate", "september_2026")))

    def test_generated_data_gives_plausible_numbers(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "hotel.db"
            build(path)
            db = sqlite3.connect(path)
            for period in PERIODS:
                self.assertTrue(30 < calculate(db, "occupancy", period) < 100)
                self.assertTrue(80 <= calculate(db, "average_rate", period) <= 220)
            db.close()

    def test_evaluate_runs_from_start_to_end(self):
        with contextlib.redirect_stdout(io.StringIO()):
            result = evaluate.main(says("none", "none"))
        self.assertEqual((result["right"], result["refused but could answer"]), (4, 8))


if __name__ == "__main__":
    unittest.main()
