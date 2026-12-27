"""Pure period accounting, independent of Home Assistant.

Energy is normalized to kWh and timestamps are UTC Unix seconds. A complete
period means both boundaries were observed/estimated without a detected gap,
not that the meter delivered billing-grade readings at those instants.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from typing import Any

ENERGY_FACTORS = {"Wh": 0.001, "kWh": 1.0, "MWh": 1000.0}
POWER_FACTORS = {"W": 1.0, "kW": 1000.0, "MW": 1_000_000.0}


def normalize(value: Any, unit: str | None, factors: dict[str, float]) -> float | None:
    """Reject unavailable, unknown, nonfinite and unrecognized units."""
    if unit not in factors or isinstance(value, bool):
        return None
    try:
        result = float(value) * factors[unit]
    except (ValueError, TypeError, OverflowError):
        return None
    return result if math.isfinite(result) else None


@dataclass
class BalanceEngine:
    period_seconds: int = 3600
    max_gap: int = 180
    period_start: int | None = None
    imported: float = 0.0
    exported: float = 0.0
    complete: bool = False
    last_sample: float | None = None
    last_import: float | None = None
    last_export: float | None = None
    net_imported: float = 0.0
    net_exported: float = 0.0
    last_closed_start: int | None = None
    last_balance: float | None = None
    incomplete_periods: int = 0

    def __post_init__(self) -> None:
        if self.period_seconds not in (900, 3600) or not 15 <= self.max_gap <= 900:
            raise ValueError("Invalid period or maximum gap")

    @property
    def balance(self) -> float:
        return self.exported - self.imported

    @property
    def period_end(self) -> int | None:
        return None if self.period_start is None else self.period_start + self.period_seconds

    def _open(self, start: int, complete: bool = False) -> None:
        self.period_start = start
        self.imported = self.exported = 0.0
        self.complete = complete

    def _close(self) -> None:
        self.last_closed_start = self.period_start
        self.last_balance = self.balance if self.complete else None
        if self.last_balance is None:
            self.incomplete_periods += 1
        else:
            self.net_exported += max(0.0, self.last_balance)
            self.net_imported += max(0.0, -self.last_balance)

    def _skip_to(self, target: int) -> None:
        """A missing boundary cannot be assigned energy to either interval."""
        assert self.period_start is not None
        count = (target - self.period_start) // self.period_seconds
        self.incomplete_periods += count
        self.last_closed_start = target - self.period_seconds
        self.last_balance = None
        self._open(target)
        self.last_sample = self.last_import = self.last_export = None

    def observe(self, now: float, imported: float | None, exported: float | None) -> bool:
        """Account for a pair of observed cumulative readings.

        Returns whether the current pair is usable. Interpolate only a single
        crossed boundary with sufficiently close observations; otherwise flag
        the missing periods. Within a period a cumulative counter can recover
        an interruption without guessing energy.
        """
        if not math.isfinite(now):
            return False
        target = math.floor(now / self.period_seconds) * self.period_seconds
        if (self.period_start is not None and target < self.period_start) or (
            self.last_sample is not None and now < self.last_sample
        ):
            return False
        valid = all(
            isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v >= 0
            for v in (imported, exported)
        )
        if self.period_start is None:
            self._open(target, bool(valid and now == target))
        assert self.period_start is not None
        if not valid:
            if target > self.period_start:
                self._skip_to(target)
            return False
        assert imported is not None and exported is not None

        if self.last_sample is None or self.last_import is None or self.last_export is None:
            if target > self.period_start:
                self._skip_to(target)
            if now == target and self.imported == self.exported == 0:
                self.complete = True
        else:
            di = imported - self.last_import
            de = exported - self.last_export
            reset = di < 0 or de < 0
            if target == self.period_start:
                if reset:
                    self.complete = False
                else:
                    self.imported += di
                    self.exported += de
            elif (target == self.period_start + self.period_seconds
                  and not reset
                  and 0 < now - self.last_sample <= self.max_gap):
                before = (target - self.last_sample) / (now - self.last_sample)
                self.imported += di * before
                self.exported += de * before
                self._close()
                self._open(target, True)
                self.imported = di * (1 - before)
                self.exported = de * (1 - before)
            else:
                self._skip_to(target)
                self.complete = now == target
        self.last_sample, self.last_import, self.last_export = now, imported, exported
        return True

    def dump(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def restore(cls, saved: Any, period_seconds: int, max_gap: int) -> BalanceEngine:
        """Restore only validated data; retain totals when the period changes."""
        clean = cls(period_seconds, max_gap)
        if not isinstance(saved, dict):
            return clean
        def number(key: str, nullable: bool = False, signed: bool = False) -> bool:
            v = saved.get(key)
            return (nullable and v is None) or (
                type(v) in (float, int) and math.isfinite(v) and (signed or v >= 0)
            )
        def integer(key: str, nullable: bool = False) -> bool:
            v = saved.get(key)
            return (nullable and v is None) or (type(v) is int and v >= 0)
        if not all(number(key) for key in ("net_imported", "net_exported")):
            return clean
        clean.net_imported = float(saved["net_imported"])
        clean.net_exported = float(saved["net_exported"])
        if integer("incomplete_periods"):
            clean.incomplete_periods = saved["incomplete_periods"]
        if saved.get("period_seconds") != period_seconds:
            return clean
        if not (
            all(number(key) for key in ("imported", "exported"))
            and all(number(key, True) for key in ("last_sample", "last_import", "last_export"))
            and number("last_balance", True, True)
            and all(integer(key, True) for key in ("period_start", "last_closed_start"))
            and type(saved.get("complete")) is bool
        ):
            return clean
        start = saved.get("period_start")
        stamp = saved.get("last_sample")
        pair = (stamp, saved.get("last_import"), saved.get("last_export"))
        if any(v is None for v in pair) and any(v is not None for v in pair):
            return clean
        if start is not None and start % period_seconds:
            return clean
        if stamp is not None and (start is None or not start <= stamp < start + period_seconds):
            return clean
        if saved["complete"] and stamp is None:
            return clean
        if start is None and (saved["imported"] or saved["exported"] or saved["complete"]):
            return clean
        previous = saved.get("last_closed_start")
        if previous is not None and (previous % period_seconds or (start is not None and previous >= start)):
            return clean
        if saved.get("last_balance") is not None and previous is None:
            return clean
        for key in ("period_start", "imported", "exported", "complete", "last_sample",
                    "last_import", "last_export", "last_closed_start", "last_balance"):
            setattr(clean, key, saved.get(key))
        return clean


def power_metrics(*, house: float | None, solar: float | None, grid: float | None,
                  inverter: float | None, derive_house: bool,
                  invert_grid: bool = False) -> dict[str, float | None]:
    """Grid sign convention: positive import, negative export."""
    if grid is not None and invert_grid:
        grid = -grid
    # When a direct measurement is configured, the caller never requests fallback.
    if derive_house and house is None and grid is not None and inverter is not None:
        house = inverter + grid
    return {
        "house_power": house if house is not None and house >= 0 else None,
        "solar_power": solar if solar is not None and solar >= 0 else None,
        "grid_import_power": max(0.0, grid) if grid is not None else None,
        "grid_export_power": max(0.0, -grid) if grid is not None else None,
        "grid_power": grid,
    }


def estimates(balance: float, remaining: float, grid: float | None) -> dict[str, float | None]:
    """Conditional budget and linear forecast, not load-control setpoints."""
    if remaining <= 0:
        return {"available_power": None, "forecast": None}
    return {
        "available_power": max(0.0, balance) * 3_600_000 / remaining,
        "forecast": balance - grid * remaining / 3_600_000 if grid is not None else None,
    }
