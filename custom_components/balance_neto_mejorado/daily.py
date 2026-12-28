"""Calendar-day accounting of physical grid counters, independent of netting."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from .accounting import (
    consistent_baseline, split_at_boundary, valid_counter_pair, valid_number, valid_timestamp,
)
from .const import DEFAULT_AGE_LIMIT_SECONDS, MAX_AGE_LIMIT_SECONDS, MIN_AGE_LIMIT_SECONDS


@dataclass
class DailyEngine:
    """Track local midnight boundaries (including 23/25-hour DST days)."""

    zone: str
    max_gap: int = DEFAULT_AGE_LIMIT_SECONDS
    day_start: int | None = None
    imported: float = 0.0
    exported: float = 0.0
    complete: bool = False
    last_sample: float | None = None
    last_import: float | None = None
    last_export: float | None = None
    yesterday_balance: float | None = None

    def __post_init__(self) -> None:
        self._zone = ZoneInfo(self.zone)
        if not MIN_AGE_LIMIT_SECONDS <= self.max_gap <= MAX_AGE_LIMIT_SECONDS:
            raise ValueError("Invalid maximum gap")

    def _boundary(self, now: float, offset: int = 0) -> int:
        day = datetime.fromtimestamp(now, self._zone).date() + timedelta(days=offset)
        return int(datetime.combine(day, time.min, tzinfo=self._zone).timestamp())

    @property
    def balance(self) -> float:
        return self.exported - self.imported

    def _open(self, start: int, complete: bool = False) -> None:
        self.day_start = start
        self.imported = self.exported = 0.0
        self.complete = complete
        self.last_sample = self.last_import = self.last_export = None

    def observe(self, now: float, imported: float | None, exported: float | None) -> bool:
        """Return whether today's measured subtotal is currently usable.

        A partial day is explicitly identified. At midnight, interpolate only
        when both counter observations are close, monotonic and bracket that
        boundary. An unobserved midnight is never filled with guessed energy.
        """
        if not valid_timestamp(now):
            return False
        try:
            target = self._boundary(now)
        except (OverflowError, OSError, ValueError):
            return False
        if (self.day_start is not None and target < self.day_start) or (
            self.last_sample is not None and now < self.last_sample
        ):
            return False
        valid = valid_counter_pair(imported, exported)
        if self.day_start is None:
            self._open(target, bool(valid and now == target))
        if not valid:
            if target != self.day_start:
                self.yesterday_balance = None
                self._open(target)
            return False
        assert imported is not None and exported is not None
        if self.last_sample is None:
            if target != self.day_start:
                self.yesterday_balance = None
                self._open(target)
            if now == target:
                self.complete = True
        else:
            assert self.last_import is not None and self.last_export is not None
            di, de = imported - self.last_import, exported - self.last_export
            reset = di < 0 or de < 0
            if target == self.day_start:
                if reset:
                    self.complete = False
                else:
                    self.imported += di
                    self.exported += de
            elif (self.day_start == self._boundary(now, -1) and not reset
                  and 0 < now - self.last_sample <= self.max_gap):
                before, after = split_at_boundary(di, de, self.last_sample, now, target)
                self.imported += before[0]
                self.exported += before[1]
                self.yesterday_balance = self.balance if self.complete else None
                self._open(target, True)
                self.imported, self.exported = after
            else:
                self.yesterday_balance = None
                self._open(target, now == target)
        self.last_sample, self.last_import, self.last_export = now, imported, exported
        return True

    def dump(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def restore(cls, saved: Any, zone: str, max_gap: int) -> DailyEngine:
        """Restore only validated data for the same timezone and counter pair."""
        clean = cls(zone, max_gap)
        if not isinstance(saved, dict) or saved.get("zone") != zone:
            return clean

        start = saved.get("day_start")
        stamp = saved.get("last_sample")
        if not (
            all(valid_number(saved.get(key)) for key in ("imported", "exported"))
            and all(valid_number(saved.get(key), nullable=True)
                    for key in ("last_sample", "last_import", "last_export"))
            and valid_number(saved.get("yesterday_balance"), nullable=True, signed=True)
            and (start is None or type(start) is int)
            and consistent_baseline(saved)
        ):
            return clean
        if start is None:
            return clean
        try:
            if clean._boundary(start) != start or (stamp is not None and clean._boundary(stamp) != start):
                return clean
        except (OverflowError, OSError, ValueError):
            return clean
        for key in ("day_start", "imported", "exported", "complete", "last_sample",
                    "last_import", "last_export", "yesterday_balance"):
            setattr(clean, key, saved.get(key))
        return clean
