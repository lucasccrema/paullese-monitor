# Creato il: 2026-12-01 00:00
import unittest
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from app.schedule import active_routes

R = ZoneInfo("Europe/Rome")


def at(h, m, s=0, day=2):  # 2 dicembre 2026 = mercoledi
    return datetime(2026, 12, day, h, m, s, tzinfo=R)


class ScheduleTests(unittest.TestCase):
    def test_morning_start(self):
        self.assertEqual(active_routes(at(7, 0, 4)), ["morning"])

    def test_morning_before_start(self):
        self.assertEqual(active_routes(at(6, 59, 59)), [])

    def test_morning_end_included_even_with_seconds(self):
        self.assertEqual(active_routes(at(9, 0, 0)), ["morning"])
        self.assertEqual(active_routes(at(9, 0, 3)), ["morning"])

    def test_morning_after_end(self):
        self.assertEqual(active_routes(at(9, 1)), [])

    def test_evening_start(self):
        self.assertEqual(active_routes(at(16, 29, 59)), [])
        self.assertEqual(active_routes(at(16, 30, 2)), ["evening"])

    def test_evening_last_sample_and_end_excluded(self):
        self.assertEqual(active_routes(at(18, 58)), ["evening"])
        self.assertEqual(active_routes(at(19, 0, 3)), [])

    def test_midday_and_weekend(self):
        self.assertEqual(active_routes(at(12, 0)), [])
        self.assertEqual(active_routes(at(7, 30, day=5)), [])  # sabato

    def test_summer_time(self):
        # 05:00 UTC = 07:00 CEST (mercoledi 7 luglio 2027)
        self.assertEqual(active_routes(datetime(2027, 7, 7, 5, 0, tzinfo=timezone.utc)), ["morning"])


if __name__ == "__main__":
    unittest.main()
