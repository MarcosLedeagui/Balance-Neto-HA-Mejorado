"""Cross-component characterization of the existing energy-accounting contract."""
from datetime import datetime
import json
from pathlib import Path
import sys
import unittest
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components" / "balance_neto_mejorado"))
from daily import DailyEngine
from engine import BalanceEngine, ENERGY_FACTORS, POWER_FACTORS, normalize, power_metrics

ZONE = "Europe/Madrid"
START = int(datetime(2026, 12, 27, tzinfo=ZoneInfo(ZONE)).timestamp())


class AccountingContractTests(unittest.TestCase):
    def test_full_day_with_alternating_import_and_export(self):
        # A physical meter advances in Wh. Quarter-hour netting must not
        # change the physical daily balance, even when hourly netting cancels it.
        for period, net_import, net_export, last in (
            (900, 10.8, 18.0, .30),
            (3600, 0.0, 7.2, .30),
        ):
            with self.subTest(period=period):
                interval, daily = BalanceEngine(period), DailyEngine(ZONE)
                imported, exported = 100_000, 200_000
                for minute in range(1441):
                    if minute:
                        di, de = ((20, 0), (0, 30), (10, 0), (0, 20))[((minute-1) % 60)//15]
                        imported += di
                        exported += de
                    t = START + minute * 60
                    for engine in (interval, daily):
                        self.assertTrue(engine.observe(t, imported/1000, exported/1000))
                        self.assertTrue(engine.complete)
                    if minute == 720:
                        self.assertAlmostEqual(daily.imported, 5.4)
                        self.assertAlmostEqual(daily.exported, 9.0)
                        self.assertAlmostEqual(daily.balance, 3.6)
                    if minute == 1439:
                        self.assertAlmostEqual(daily.imported, 10.8)
                        self.assertAlmostEqual(daily.exported, 17.98)
                self.assertAlmostEqual(interval.net_imported, net_import)
                self.assertAlmostEqual(interval.net_exported, net_export)
                self.assertAlmostEqual(interval.last_balance, last)
                self.assertEqual(interval.incomplete_periods, 0)
                self.assertAlmostEqual(daily.yesterday_balance, 7.2)
                self.assertEqual(daily.day_start, START + 86400)
                self.assertEqual(daily.imported, 0)
                self.assertEqual(daily.exported, 0)
                self.assertEqual(interval.balance, 0)

    def test_json_restart_keeps_same_results_as_continuous_operation(self):
        for period in (900, 3600):
            with self.subTest(period=period):
                continuous = (BalanceEngine(period), DailyEngine(ZONE))
                restarted = (BalanceEngine(period), DailyEngine(ZONE))
                for minute in range(1461):
                    t = START + minute * 60
                    readings = (100 + minute*.01, 200 + minute*.025)
                    for engine in (*continuous, *restarted):
                        self.assertTrue(engine.observe(t, *readings))
                    if minute in (0, 7, 61, 1439, 1440, 1450):
                        hour, day = (json.loads(json.dumps(e.dump())) for e in restarted)
                        restarted = (BalanceEngine.restore(hour, period, 180),
                                     DailyEngine.restore(day, ZONE, 180))
                        for expected, actual in zip(continuous, restarted):
                            self.assertEqual(expected.dump(), actual.dump())
                for expected, actual in zip(continuous, restarted):
                    self.assertEqual(expected.dump(), actual.dump())

    def test_boundary_gap_threshold_and_conservation(self):
        boundary = START + 86400
        for period in (900, 3600):
            for gap in (119, 120):
                with self.subTest(period=period, max_gap=gap):
                    interval, daily = BalanceEngine(period, gap), DailyEngine(ZONE, gap)
                    interval.observe(boundary-period, 100, 200)
                    daily.observe(START, 100, 200)
                    for engine in (interval, daily):
                        engine.observe(boundary-30, 101, 204)
                        engine.observe(boundary+90, 101.4, 204.8)
                    if gap == 120:
                        self.assertAlmostEqual(interval.last_balance, 3.1)
                        self.assertAlmostEqual(daily.yesterday_balance, 3.1)
                        for engine in (interval, daily):
                            self.assertTrue(engine.complete)
                            self.assertAlmostEqual(engine.imported, .3)
                            self.assertAlmostEqual(engine.exported, .6)
                            self.assertAlmostEqual(engine.balance, .3)
                        self.assertAlmostEqual(interval.net_exported + interval.balance, 3.4)
                    else:
                        self.assertIsNone(interval.last_balance)
                        self.assertIsNone(daily.yesterday_balance)
                        self.assertEqual(interval.incomplete_periods, 1)
                        for engine in (interval, daily):
                            self.assertFalse(engine.complete)
                            self.assertEqual(engine.balance, 0)

    def test_duplicate_readings_do_not_double_count(self):
        for engine in (BalanceEngine(900), DailyEngine(ZONE)):
            with self.subTest(engine=type(engine).__name__):
                engine.observe(START, 100, 200)
                engine.observe(START+60, 100.25, 200.5)
                before = engine.dump()
                engine.observe(START+60, 100.25, 200.5)
                self.assertEqual(engine.dump(), before)
                engine.observe(START+120, 100.25, 200.5)
                self.assertAlmostEqual(engine.balance, .25)


class PowerContractTests(unittest.TestCase):
    def test_supported_units_and_zero(self):
        for unit, raw in (("Wh", 1250), ("kWh", 1.25), ("MWh", .00125)):
            with self.subTest(unit=unit):
                self.assertAlmostEqual(normalize(str(raw), unit, ENERGY_FACTORS), 1.25)
                self.assertEqual(normalize("0", unit, ENERGY_FACTORS), 0)
        for unit, raw in (("W", 1250), ("kW", 1.25), ("MW", .00125)):
            with self.subTest(unit=unit):
                self.assertAlmostEqual(normalize(str(raw), unit, POWER_FACTORS), 1250)
                self.assertEqual(normalize("0", unit, POWER_FACTORS), 0)

    def test_house_power_and_grid_sign_in_day_night_and_missing_cases(self):
        cases = [
            # solar, raw grid, invert, inverter, derive, direct, house, import, export
            (2400, -600, False, 2400, True, None, 1800, 0, 600),
            (2400, 600, True, 2400, True, None, 1800, 0, 600),
            (0, 500, False, 0, True, None, 500, 500, 0),
            (0, 0, False, 0, True, None, 0, 0, 0),
            (2400, -600, False, 2400, True, 1700, 1700, 0, 600),
            (2400, -600, False, 2400, False, None, None, 0, 600),
            (2400, None, False, 2400, True, None, None, None, None),
            (None, 500, False, None, True, None, None, 500, 0),
            (0, -500, False, 0, True, None, None, 0, 500),
        ]
        for solar, grid, invert, inverter, derive, direct, house, imp, exp in cases:
            with self.subTest(solar=solar, grid=grid, invert=invert, direct=direct, derive=derive):
                result = power_metrics(house=direct, solar=solar, grid=grid, inverter=inverter,
                                       derive_house=derive, invert_grid=invert)
                self.assertEqual(result["house_power"], house)
                self.assertEqual(result["solar_power"], solar)
                self.assertEqual(result["grid_import_power"], imp)
                self.assertEqual(result["grid_export_power"], exp)
                self.assertEqual(result["grid_power"], -grid if invert else grid)


if __name__ == "__main__":
    unittest.main()
