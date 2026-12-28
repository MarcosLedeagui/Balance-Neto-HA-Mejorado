"""Regression targets found in the pre-refactor audit.

Expected failures describe desired behavior, not an endorsement of current
defects. Remove the decorators when the corresponding production fixes land.
"""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components" / "balance_neto_mejorado"))
from daily import DailyEngine
from engine import BalanceEngine


class KnownPersistenceLimitations(unittest.TestCase):
    @unittest.expectedFailure
    def test_period_restore_without_counter_baseline_does_not_invent_energy(self):
        saved = BalanceEngine(900).dump()
        saved.update(period_start=0, imported=5.0)
        restored = BalanceEngine.restore(saved, 900, 180)
        restored.observe(60, 100, 200)
        self.assertEqual(restored.balance, 0)

    @unittest.expectedFailure
    def test_period_restore_rejects_out_of_range_integer(self):
        saved = BalanceEngine(900).dump()
        saved["net_imported"] = 10**400
        restored = BalanceEngine.restore(saved, 900, 180)
        self.assertEqual(restored.net_imported, 0)

    @unittest.expectedFailure
    def test_daily_restore_rejects_out_of_range_integer(self):
        saved = DailyEngine("UTC").dump()
        saved["imported"] = 10**400
        restored = DailyEngine.restore(saved, "UTC", 180)
        self.assertEqual(restored.imported, 0)
