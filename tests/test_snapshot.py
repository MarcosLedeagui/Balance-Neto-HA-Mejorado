"""Contract tests at the boundaries between accounting, persistence and HA."""
from datetime import datetime, timezone
import json
import unittest

import domain_imports  # Registers the dependency-free test package.
from balance_test_domain.daily import DailyEngine
from balance_test_domain.engine import BalanceEngine
from balance_test_domain.measurements import normalize, POWER_FACTORS, power_metrics
from balance_test_domain.persistence import accounting_payload, restore_accounting
from balance_test_domain.snapshot import build_snapshot

START = int(datetime(2026, 12, 27, tzinfo=timezone.utc).timestamp())
SOURCES = ["sensor.import", "sensor.export"]
EXPECTED_KEYS = {
    "balance", "daily_balance", "daily_imported", "daily_exported", "yesterday_balance",
    "daily_quality", "period_imported", "period_exported", "net_imported",
    "net_exported", "last_balance", "forecast", "house_power", "solar_power",
    "grid_power", "grid_import_power", "grid_export_power", "available_power",
    "period_start", "period_end", "last_closed_start", "remaining_minutes",
    "quality", "incomplete_periods",
}


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.interval = BalanceEngine(900)
        self.daily = DailyEngine("UTC")
        self.power = power_metrics(house=1350.2, solar=2100.4, grid=-750.2,
                                   inverter=None, derive_house=False)
        for engine in (self.interval, self.daily):
            engine.observe(START, 100, 200)
            engine.observe(START+60, 100.123456, 200.423456)

    def test_snapshot_preserves_all_keys_units_and_internal_precision(self):
        before = (self.interval.dump(), self.daily.dump(), dict(self.power))
        result = build_snapshot(self.interval, self.daily, START+60, True, True, self.power)
        self.assertEqual(set(result), EXPECTED_KEYS)
        self.assertEqual(result["period_imported"], .123)
        self.assertEqual(result["daily_exported"], .423)
        self.assertEqual(result["daily_balance"], .3)
        self.assertEqual(result["balance"], .3)
        self.assertEqual(result["remaining_minutes"], 14)
        self.assertEqual(result["period_start"], datetime.fromtimestamp(START, timezone.utc))
        self.assertEqual(result["period_end"], datetime.fromtimestamp(START+900, timezone.utc))
        self.assertEqual(result["grid_power"], -750)
        self.assertEqual(result["grid_export_power"], 750)
        self.assertEqual(result["house_power"], 1350)
        self.assertEqual(result["available_power"], 1286)
        self.assertEqual(result["forecast"], .475)
        self.assertEqual(result["quality"], "complete")
        self.assertEqual(result["daily_quality"], "complete")
        self.assertEqual(before, (self.interval.dump(), self.daily.dump(), self.power))

    def test_snapshot_distinguishes_partial_and_missing_from_zero(self):
        self.interval.complete = False
        self.daily.complete = False
        partial = build_snapshot(self.interval, self.daily, START+60, True, True, self.power)
        self.assertEqual(partial["quality"], "partial")
        self.assertEqual(partial["daily_quality"], "partial")
        self.assertIsNone(partial["forecast"])
        self.assertIsNone(partial["available_power"])
        self.assertEqual(partial["daily_balance"], .3)
        missing = build_snapshot(self.interval, self.daily, START+60, False, False, self.power)
        for key in ("balance", "period_imported", "period_exported", "daily_balance",
                    "daily_imported", "daily_exported", "forecast", "available_power"):
            self.assertIsNone(missing[key], key)
        self.assertEqual(missing["quality"], "missing")
        self.assertEqual(missing["daily_quality"], "missing")
        self.assertEqual(missing["grid_power"], -750)
        self.assertEqual(missing["net_exported"], 0)

    def test_normalization_rejects_malformed_units(self):
        for unit in (None, [], {}, 123, "V"):
            with self.subTest(unit=unit):
                self.assertIsNone(normalize("123", unit, POWER_FACTORS))


class StorageContractTests(unittest.TestCase):
    def setUp(self):
        self.interval = BalanceEngine(900)
        self.daily = DailyEngine("UTC")
        for engine in (self.interval, self.daily):
            engine.observe(START, 100, 200)
            engine.observe(START+890, 100.25, 201)
            engine.observe(START+900, 100.25, 201)
            engine.observe(START+960, 100.5, 201.25)
        self.saved = json.loads(json.dumps(accounting_payload(SOURCES, self.interval, self.daily)))

    def test_legacy_storage_schema_round_trip(self):
        self.assertEqual(set(self.saved), {"sources", "engine", "daily"})
        self.assertEqual(set(self.saved["engine"]), {
            "period_seconds", "max_gap", "period_start", "imported", "exported",
            "complete", "last_sample", "last_import", "last_export", "net_imported",
            "net_exported", "last_closed_start", "last_balance", "incomplete_periods",
        })
        self.assertEqual(set(self.saved["daily"]), {
            "zone", "max_gap", "day_start", "imported", "exported", "complete",
            "last_sample", "last_import", "last_export", "yesterday_balance",
        })
        interval, daily = restore_accounting(self.saved, SOURCES, 900, 180, "UTC")
        self.assertEqual(interval.dump(), self.interval.dump())
        self.assertEqual(daily.dump(), self.daily.dump())

    def test_new_counters_do_not_reuse_previous_measurements(self):
        interval, daily = restore_accounting(self.saved, ["sensor.new_import", SOURCES[1]], 900, 180, "UTC")
        self.assertEqual(interval.net_exported, .75)
        self.assertIsNone(interval.period_start)
        self.assertIsNone(daily.day_start)
        for engine in (interval, daily):
            engine.observe(START+1000, 1000, 2000)
            self.assertEqual(engine.balance, 0)
            self.assertFalse(engine.complete)

    def test_period_change_preserves_daily_and_historical_totals(self):
        interval, daily = restore_accounting(self.saved, SOURCES, 3600, 180, "UTC")
        self.assertEqual(interval.net_exported, .75)
        self.assertIsNone(interval.period_start)
        self.assertEqual(daily.dump(), self.daily.dump())

    def test_timezone_change_preserves_interval_but_not_daily_baseline(self):
        interval, daily = restore_accounting(self.saved, SOURCES, 900, 180, "Europe/Madrid")
        self.assertEqual(interval.dump(), self.interval.dump())
        self.assertIsNone(daily.day_start)
        self.assertIsNone(daily.yesterday_balance)
