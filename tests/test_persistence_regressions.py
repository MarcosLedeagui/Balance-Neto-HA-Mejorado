"""Regression tests for persistence defects found in the pre-refactor audit."""
import unittest

import domain_imports  # Registers the dependency-free test package.
from balance_test_domain.daily import DailyEngine
from balance_test_domain.engine import BalanceEngine


class PersistenceRegressionTests(unittest.TestCase):
    def test_period_restore_without_counter_baseline_does_not_invent_energy(self):
        saved = BalanceEngine(900).dump()
        saved.update(period_start=0, imported=5.0)
        restored = BalanceEngine.restore(saved, 900, 180)
        restored.observe(60, 100, 200)
        self.assertEqual(restored.balance, 0)

    def test_period_restore_rejects_out_of_range_integer(self):
        saved = BalanceEngine(900).dump()
        saved["net_imported"] = 10**400
        restored = BalanceEngine.restore(saved, 900, 180)
        self.assertEqual(restored.net_imported, 0)

    def test_daily_restore_rejects_out_of_range_integer(self):
        saved = DailyEngine("UTC").dump()
        saved["imported"] = 10**400
        restored = DailyEngine.restore(saved, "UTC", 180)
        self.assertEqual(restored.imported, 0)

    def test_corrupt_subtotal_does_not_discard_valid_historical_totals(self):
        saved = BalanceEngine(900).dump()
        saved.update(period_start=900, exported=8, net_imported=2.5,
                     net_exported=1.5, incomplete_periods=3)
        restored = BalanceEngine.restore(saved, 900, 180)
        self.assertEqual(restored.net_imported, 2.5)
        self.assertEqual(restored.net_exported, 1.5)
        self.assertEqual(restored.incomplete_periods, 3)
        restored.observe(960, 100, 200)
        self.assertEqual(restored.balance, 0)

    def test_unrepresentable_period_timestamps_cannot_reach_sensor_publication(self):
        for key in ("period_start", "last_closed_start"):
            with self.subTest(key=key):
                saved = BalanceEngine(900).dump()
                saved[key] = 900 * 10**400
                restored = BalanceEngine.restore(saved, 900, 180)
                self.assertIsNone(restored.period_start)
                self.assertIsNone(restored.last_closed_start)

    def test_both_engines_reject_invalid_live_samples_without_exceptions(self):
        for engine in (BalanceEngine(900), DailyEngine("UTC")):
            engine.observe(0, 100, 200)
            initial = engine.dump()
            for timestamp, imported, exported in (
                (10**400, 100, 200), (1e300, 100, 200), (60, 10**400, 200),
                (60, True, 200), (60, 100, float("inf")), (True, 100, 200),
            ):
                with self.subTest(engine=type(engine).__name__, timestamp=timestamp, imported=imported, exported=exported):
                    self.assertFalse(engine.observe(timestamp, imported, exported))
                    self.assertEqual(engine.dump(), initial)
