"""Calendar-day regression tests, no Home Assistant dependencies."""
from datetime import datetime
import sys
import unittest
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components" / "balance_neto_mejorado"))
from daily import DailyEngine

ZONE = "Europe/Madrid"

def stamp(value):
    return datetime.fromisoformat(value).replace(tzinfo=ZoneInfo(ZONE)).timestamp()

class DailyTests(unittest.TestCase):
    def test_partial_first_day_and_first_complete_day(self):
        e = DailyEngine(ZONE)
        start = stamp("2026-12-27T23:00:00")
        e.observe(start, 100, 200)
        e.observe(start+3590, 101, 200)
        self.assertAlmostEqual(e.balance, -1)
        self.assertFalse(e.complete)
        e.observe(start+3600, 101, 200)
        self.assertTrue(e.complete)
        self.assertIsNone(e.yesterday_balance)
        e.observe(start+3600+86400-10, 103.8, 206)
        e.observe(start+3600+86400, 103.8, 206)
        self.assertAlmostEqual(e.yesterday_balance, 3.2)
        self.assertEqual(e.balance, 0)
        self.assertTrue(e.complete)

    def test_midnight_conserves_physical_energy(self):
        e = DailyEngine(ZONE)
        a = stamp("2026-12-27T00:00:00")
        e.observe(a, 100, 200)
        e.observe(a+86390, 102, 205)
        e.observe(a+86410, 102.2, 205.6)
        self.assertAlmostEqual(e.yesterday_balance, 3.2)
        self.assertAlmostEqual(e.imported, .1)
        self.assertAlmostEqual(e.exported, .3)
        self.assertAlmostEqual(e.balance+e.yesterday_balance, 3.4)

    def test_missing_midnight_discards_previous_result(self):
        e = DailyEngine(ZONE)
        a = stamp("2026-12-27T00:00:00")
        e.observe(a, 100, 200)
        e.observe(a+86390, 101, 203)
        self.assertFalse(e.observe(a+86400, None, 203))
        e.observe(a+86500, 102, 203)
        self.assertFalse(e.complete)
        self.assertIsNone(e.yesterday_balance)
        self.assertEqual(e.balance, 0)

    def test_multiple_skipped_days_do_not_repeat_yesterdays_balance(self):
        e = DailyEngine(ZONE)
        a = stamp("2026-12-27T00:00:00")
        e.observe(a, 100, 200)
        e.observe(a+86390, 101, 203)
        e.observe(a+86400, 101, 203)
        self.assertAlmostEqual(e.yesterday_balance, 2)
        e.observe(a+86400*4+10, 109, 207)
        self.assertIsNone(e.yesterday_balance)
        self.assertFalse(e.complete)

    def test_counter_reset_marks_partial(self):
        e = DailyEngine(ZONE)
        a = stamp("2026-12-27T00:00:00")
        e.observe(a, 100, 200)
        e.observe(a+100, 101, 200)
        e.observe(a+200, 0, 200)
        e.observe(a+300, .5, 200)
        self.assertAlmostEqual(e.imported, 1.5)
        self.assertFalse(e.complete)

    def test_unavailable_same_day_cumulative_recovery(self):
        e = DailyEngine(ZONE)
        a = stamp("2026-12-27T00:00:00")
        e.observe(a, 100, 200)
        self.assertFalse(e.observe(a+100, None, 200))
        e.observe(a+1000, 101, 203)
        self.assertTrue(e.complete)
        self.assertAlmostEqual(e.balance, 2)

    def test_dst_spring_and_autumn(self):
        for start,end,hours in [
            ("2026-03-29T00:00:00","2026-03-30T00:00:00",23),
            ("2026-10-25T00:00:00","2026-10-26T00:00:00",25),
        ]:
            with self.subTest(start=start):
                a,b=stamp(start),stamp(end)
                self.assertEqual(b-a,hours*3600)
                e=DailyEngine(ZONE)
                e.observe(a, 10, 20)
                e.observe(b-10, 12, 24)
                e.observe(b+10, 12.2, 24.6)
                self.assertAlmostEqual(e.yesterday_balance, 2.2)
                self.assertAlmostEqual(e.balance, .2)
                self.assertEqual(e.day_start,b)
                self.assertTrue(e.complete)

    def test_persistence_restart_and_zone_change(self):
        e = DailyEngine(ZONE)
        a = stamp("2026-12-27T00:00:00")
        e.observe(a, 10, 20)
        e.observe(a+86390, 12, 24)
        e = DailyEngine.restore(e.dump(), ZONE, 180)
        e.observe(a+86400, 12, 24)
        self.assertAlmostEqual(e.yesterday_balance, 2)
        e = DailyEngine.restore(e.dump(), ZONE, 180)
        self.assertAlmostEqual(e.yesterday_balance, 2)
        self.assertTrue(e.complete)
        self.assertIsNone(DailyEngine.restore(e.dump(), "UTC", 180).day_start)
        self.assertIsNone(DailyEngine.restore(None, ZONE, 180).day_start)
        self.assertIsNone(DailyEngine.restore({**e.dump(),"last_sample":"broken"}, ZONE, 180).day_start)

    def test_clock_goes_back_during_dst_but_utc_monotonic(self):
        e = DailyEngine(ZONE)
        a = stamp("2026-10-25T00:00:00")
        e.observe(a, 10, 20)
        e.observe(a+2.5*3600, 11, 20)
        e.observe(a+3.5*3600, 12, 20)
        self.assertTrue(e.complete)
        self.assertAlmostEqual(e.balance, -2)
        self.assertFalse(e.observe(a+2*3600, 12, 20))

if __name__ == "__main__":
    unittest.main()
