"""Pure period accounting, independent of Home Assistant.

Energy is normalized to kWh and timestamps are UTC Unix seconds. A complete
period means both boundaries were observed/estimated without a detected gap,
not that the meter delivered billing-grade readings at those instants.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from typing import Any

from .accounting import (
    consistent_baseline, split_at_boundary, valid_counter_pair, valid_number, valid_timestamp,
)
from .const import DEFAULT_AGE_LIMIT_SECONDS, DEFAULT_PERIOD_MINUTES, MAX_AGE_LIMIT_SECONDS, MIN_AGE_LIMIT_SECONDS, SUPPORTED_PERIOD_SECONDS

# Former internal import paths remain usable during the transition.
from .measurements import (
    ENERGY_FACTORS as ENERGY_FACTORS, POWER_FACTORS as POWER_FACTORS,
    estimates as estimates, normalize as normalize, power_metrics as power_metrics,
)


@dataclass
class BalanceEngine:
    period_seconds: int = DEFAULT_PERIOD_MINUTES * 60
    max_gap: int = DEFAULT_AGE_LIMIT_SECONDS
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
        if (self.period_seconds not in SUPPORTED_PERIOD_SECONDS
                or not MIN_AGE_LIMIT_SECONDS <= self.max_gap <= MAX_AGE_LIMIT_SECONDS):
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
        if not valid_timestamp(now):
            return False
        target = math.floor(now / self.period_seconds) * self.period_seconds
        if not valid_timestamp(target) or not valid_timestamp(target + self.period_seconds):
            return False
        if (self.period_start is not None and target < self.period_start) or (
            self.last_sample is not None and now < self.last_sample
        ):
            return False
        valid = valid_counter_pair(imported, exported)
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
                before, after = split_at_boundary(di, de, self.last_sample, now, target)
                self.imported += before[0]
                self.exported += before[1]
                self._close()
                self._open(target, True)
                self.imported, self.exported = after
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

        def integer(key: str, nullable: bool = False) -> bool:
            v = saved.get(key)
            return (nullable and v is None) or (type(v) is int and valid_number(v))

        if not all(valid_number(saved.get(key)) for key in ("net_imported", "net_exported")):
            return clean
        clean.net_imported = float(saved["net_imported"])
        clean.net_exported = float(saved["net_exported"])
        if integer("incomplete_periods"):
            clean.incomplete_periods = saved["incomplete_periods"]
        if saved.get("period_seconds") != period_seconds:
            return clean
        if not (
            all(valid_number(saved.get(key)) for key in ("imported", "exported"))
            and all(valid_number(saved.get(key), nullable=True)
                    for key in ("last_sample", "last_import", "last_export"))
            and valid_number(saved.get("last_balance"), nullable=True, signed=True)
            and all(integer(key, True) for key in ("period_start", "last_closed_start"))
            and consistent_baseline(saved)
        ):
            return clean
        start = saved.get("period_start")
        stamp = saved.get("last_sample")
        if start is not None and (
            start % period_seconds or not valid_timestamp(start)
            or not valid_timestamp(start + period_seconds)
        ):
            return clean
        if stamp is not None and (start is None or not start <= stamp < start + period_seconds):
            return clean
        previous = saved.get("last_closed_start")
        if previous is not None and (
            previous % period_seconds or not valid_timestamp(previous)
            or (start is not None and previous >= start)
        ):
            return clean
        if saved.get("last_balance") is not None and previous is None:
            return clean
        for key in ("period_start", "imported", "exported", "complete", "last_sample",
                    "last_import", "last_export", "last_closed_start", "last_balance"):
            setattr(clean, key, saved.get(key))
        return clean
