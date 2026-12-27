"""Regression cases for energy accounting without Home Assistant."""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components" / "balance_neto_mejorado"))
from engine import BalanceEngine, ENERGY_FACTORS, POWER_FACTORS, normalize, power_metrics, estimates


class EngineTests(unittest.TestCase):
    def test_zero_counter_first_increment(self):
        e = BalanceEngine()
        e.observe(0, 0, 0)
        e.observe(30, 0.1, 0.3)
        self.assertAlmostEqual(e.balance, 0.2)
        self.assertTrue(e.complete)

    def test_export_and_import_close_separately(self):
        e = BalanceEngine()
        e.observe(0, 10, 20)
        e.observe(3500, 10.45, 20.75)
        e.observe(3600, 10.45, 20.75)
        self.assertAlmostEqual(e.last_balance, .3)
        self.assertAlmostEqual(e.net_exported, .3)
        self.assertEqual(e.balance, 0)
        e.observe(7100, 10.95, 20.85)
        e.observe(7200, 10.95, 20.85)
        self.assertAlmostEqual(e.net_imported, .4)
        self.assertAlmostEqual(e.net_exported, .3)

    def test_interpolation_conserves_energy(self):
        e = BalanceEngine(900)
        e.observe(0, 0, 0)
        e.observe(890, 0.2, 0.4)
        e.observe(910, 0.4, 0.8)
        self.assertAlmostEqual(e.last_balance, 0.3)
        self.assertAlmostEqual(e.balance, 0.1)
        self.assertAlmostEqual(e.imported, 0.1)
        self.assertAlmostEqual(e.net_exported + e.balance, .4)

    def test_first_partial_excluded(self):
        e = BalanceEngine(900)
        e.observe(100, 4, 5)
        e.observe(890, 4, 6)
        e.observe(900, 4, 6)
        self.assertIsNone(e.last_balance)
        self.assertEqual(e.net_exported, 0)
        self.assertEqual(e.incomplete_periods, 1)
        self.assertTrue(e.complete)

    def test_counter_reset_marks_partial(self):
        e = BalanceEngine(900)
        e.observe(0, 10, 10)
        e.observe(20, 10.3, 10.4)
        e.observe(30, 0, 10.5)
        self.assertFalse(e.complete)
        e.observe(890, 0.2, 10.7)
        e.observe(900, 0.2, 10.7)
        self.assertIsNone(e.last_balance)
        self.assertEqual(e.net_exported, 0)

    def test_unavailable_same_period_can_recover(self):
        e = BalanceEngine(900)
        e.observe(0, 1, 2)
        self.assertFalse(e.observe(20, None, 2))
        e.observe(40, 1.2, 2.5)
        self.assertAlmostEqual(e.balance, .3)
        self.assertTrue(e.complete)

    def test_unavailability_at_boundary(self):
        e = BalanceEngine(900)
        e.observe(0, 0, 0)
        e.observe(890, 1, 2)
        self.assertFalse(e.observe(900, None, 2))
        e.observe(910, 1.1, 2.1)
        self.assertIsNone(e.last_balance)
        self.assertEqual(e.net_exported, 0)
        self.assertFalse(e.complete)

    def test_long_gap_across_multiple_periods(self):
        e = BalanceEngine(900, 60)
        e.observe(0, 0, 0)
        e.observe(100, 1, 2)
        e.observe(2800, 4, 6)
        self.assertEqual(e.incomplete_periods, 3)
        self.assertEqual(e.last_closed_start, 1800)
        self.assertFalse(e.complete)
        self.assertEqual(e.balance, 0)

    def test_restore_within_period(self):
        e = BalanceEngine(900)
        e.observe(0, 0, 0)
        e.observe(100, 1, 2)
        restored = BalanceEngine.restore(e.dump(), 900, 180)
        restored.observe(200, 1.2, 2.4)
        self.assertAlmostEqual(restored.balance, 1.2)
        self.assertTrue(restored.complete)

    def test_restore_after_gap(self):
        e = BalanceEngine(900, 60)
        e.observe(0, 0, 0)
        e.observe(800, 1, 2)
        restored = BalanceEngine.restore(e.dump(), 900, 60)
        restored.observe(1000, 1.5, 2.5)
        self.assertEqual(restored.incomplete_periods, 1)
        self.assertFalse(restored.complete)

    def test_period_change_keeps_totals(self):
        e = BalanceEngine(900)
        e.observe(0, 0, 0)
        e.observe(890, 0, 2)
        e.observe(900, 0, 2)
        r = BalanceEngine.restore(e.dump(), 3600, 180)
        self.assertEqual(r.net_exported, 2)
        self.assertIsNone(r.period_start)

    def test_invalid_and_backward_samples(self):
        e = BalanceEngine(900)
        e.observe(0, 0, 0)
        e.observe(30, 1, 2)
        for t, i, x in [(20, 1, 2), (40, math.nan, 2), (40, -1, 2), (math.inf, 2, 3)]:
            self.assertFalse(e.observe(t, i, x))
        self.assertEqual(e.balance, 1)

    def test_units_and_nonfinite(self):
        self.assertEqual(normalize("750", "Wh", ENERGY_FACTORS), .75)
        self.assertEqual(normalize("2.4", "kW", POWER_FACTORS), 2400)
        for v, u in [("unavailable", "kWh"), ("nan", "kWh"), ("inf", "kWh"), ("3", "W"), (True, "kWh")]:
            self.assertIsNone(normalize(v, u, ENERGY_FACTORS))

    def test_power_sign_and_house(self):
        p = power_metrics(house=None, solar=2400, grid=600, inverter=2400,
                          derive_house=True, invert_grid=True)
        self.assertEqual(p["house_power"], 1800)
        self.assertEqual(p["grid_export_power"], 600)
        self.assertEqual(p["grid_import_power"], 0)
        p = power_metrics(house=None, solar=2400, grid=-600, inverter=2400, derive_house=False)
        self.assertIsNone(p["house_power"])

    def test_budget_and_forecast(self):
        result = estimates(.3, 900, 600)
        self.assertEqual(result["available_power"], 1200)
        self.assertAlmostEqual(result["forecast"], .15)
        self.assertEqual(estimates(-.1, 900, None)["available_power"], 0)
        self.assertIsNone(estimates(.3, 0, 600)["available_power"])

    def test_corrupt_storage_does_not_inflate(self):
        e = BalanceEngine.restore({"net_imported": "bad", "net_exported": 1}, 900, 180)
        self.assertEqual(e.net_imported, 0)
        self.assertEqual(e.net_exported, 0)


if __name__ == "__main__":
    unittest.main()
