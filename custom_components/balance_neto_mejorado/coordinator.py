"""Read HA source entities and publish normalized sensor snapshots."""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
import logging
import math
from typing import Any

from homeassistant.const import ATTR_UNIT_OF_MEASUREMENT, EVENT_HOMEASSISTANT_STOP
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_time_interval,
    async_track_utc_time_change,
)
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import (
    DOMAIN, GRID_IMPORT, GRID_EXPORT, PERIOD, MAX_AGE, HOUSE_POWER,
    SOLAR_POWER, GRID_POWER, INVERTER_POWER, INVERT_GRID, DERIVE_HOUSE, SOURCE_KEYS,
)
from .daily import DailyEngine
from .engine import BalanceEngine, ENERGY_FACTORS, POWER_FACTORS, normalize, power_metrics, estimates

_LOGGER = logging.getLogger(__name__)


def _date(value: int | None) -> datetime | None:
    return datetime.fromtimestamp(value, timezone.utc) if value is not None else None


class BalanceCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Use event updates plus a clock heartbeat and persistent accounting."""

    def __init__(self, hass: HomeAssistant, entry) -> None:
        super().__init__(hass, _LOGGER, name=DOMAIN, config_entry=entry)
        self.entry = entry
        self.settings = dict(entry.data)
        self.period_seconds = int(self.settings[PERIOD]) * 60
        self.max_age = int(self.settings.get(MAX_AGE, 180))
        self.engine = BalanceEngine(self.period_seconds, self.max_age)
        self.daily = DailyEngine(hass.config.time_zone, self.max_age)
        self._store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")
        self._save_lock = asyncio.Lock()
        self._saved: dict | None = None
        self._unsub = []
        self._stopping = False
        self._save_task = None
        self._sources = [self.settings[GRID_IMPORT], self.settings[GRID_EXPORT]]

    async def async_initialize(self) -> None:
        try:
            saved = await self._store.async_load()
        except Exception:
            _LOGGER.exception("Could not read previous balance; starting a partial period")
            saved = None
        if isinstance(saved, dict) and saved.get("sources") == self._sources:
            self.engine = BalanceEngine.restore(saved.get("engine"), self.period_seconds, self.max_age)
            self.daily = DailyEngine.restore(saved.get("daily"), self.hass.config.time_zone, self.max_age)
        elif isinstance(saved, dict):
            # A different pair of physical counters cannot resume the old period.
            previous = BalanceEngine.restore(saved.get("engine"), self.period_seconds, self.max_age)
            self.engine.net_imported = previous.net_imported
            self.engine.net_exported = previous.net_exported
            self.engine.incomplete_periods = previous.incomplete_periods
        self._saved = saved
        self._refresh()
        ids = sorted({self.settings[k] for k in SOURCE_KEYS if self.settings.get(k)})
        self._unsub.extend([
            async_track_state_change_event(self.hass, ids, self._refresh),
            async_track_time_interval(self.hass, self._refresh, timedelta(seconds=10)),
            async_track_utc_time_change(
                self.hass, self._refresh,
                minute=list(range(0, 60, self.period_seconds // 60)), second=0,
            ),
            async_track_time_interval(self.hass, self._schedule_save, timedelta(seconds=60)),
            self.hass.bus.async_listen(EVENT_HOMEASSISTANT_STOP, self._on_stop),
        ])

    def _value(self, key: str, now: datetime, factors: dict[str, float]) -> float | None:
        entity_id = self.settings.get(key)
        state = self.hass.states.get(entity_id) if entity_id else None
        if state is None:
            return None
        stamp = getattr(state, "last_reported", state.last_updated)
        age = (now - stamp).total_seconds()
        if age > self.max_age or age < -5:
            return None
        return normalize(state.state, state.attributes.get(ATTR_UNIT_OF_MEASUREMENT), factors)

    @callback
    def _refresh(self, _event=None) -> None:
        if self._stopping:
            return
        now = dt_util.utcnow()
        timestamp = now.timestamp()
        previous = self.engine.last_closed_start
        previous_day = self.daily.day_start
        imported = self._value(GRID_IMPORT, now, ENERGY_FACTORS)
        exported = self._value(GRID_EXPORT, now, ENERGY_FACTORS)
        valid = self.engine.observe(timestamp, imported, exported)
        daily_valid = self.daily.observe(timestamp, imported, exported)
        power = power_metrics(
            house=self._value(HOUSE_POWER, now, POWER_FACTORS),
            solar=self._value(SOLAR_POWER, now, POWER_FACTORS),
            grid=self._value(GRID_POWER, now, POWER_FACTORS),
            inverter=self._value(INVERTER_POWER, now, POWER_FACTORS),
            derive_house=bool(self.settings.get(DERIVE_HOUSE) and not self.settings.get(HOUSE_POWER)),
            invert_grid=bool(self.settings.get(INVERT_GRID)),
        )
        remaining = max(0, (self.engine.period_end or timestamp) - timestamp)
        quality = "complete" if valid and self.engine.complete else "partial" if valid else "missing"
        forecast = estimates(self.engine.balance, remaining, power["grid_power"]) if quality == "complete" else {
            "available_power": None, "forecast": None,
        }
        data = {
            "balance": self.engine.balance if valid else None,
            "period_imported": self.engine.imported if valid else None,
            "period_exported": self.engine.exported if valid else None,
            "net_imported": self.engine.net_imported,
            "net_exported": self.engine.net_exported,
            "last_balance": self.engine.last_balance,
            "period_start": _date(self.engine.period_start),
            "period_end": _date(self.engine.period_end),
            "last_closed_start": _date(self.engine.last_closed_start),
            "remaining_minutes": math.ceil(remaining / 60),
            "quality": quality,
            "incomplete_periods": self.engine.incomplete_periods,
            "daily_balance": self.daily.balance if daily_valid else None,
            "daily_imported": self.daily.imported if daily_valid else None,
            "daily_exported": self.daily.exported if daily_valid else None,
            "daily_quality": "complete" if daily_valid and self.daily.complete else "partial" if daily_valid else "missing",
            "yesterday_balance": self.daily.yesterday_balance,
            **power, **forecast,
        }
        # Limit the precision published to Recorder while keeping full internal precision.
        for key, value in data.items():
            if isinstance(value, float):
                if not math.isfinite(value):
                    data[key] = None
                else:
                    data[key] = round(value, 0 if key.endswith("_power") else 6 if key.startswith("net_") else 3)
        if data != self.data:
            self.async_set_updated_data(data)
        if previous != self.engine.last_closed_start or previous_day != self.daily.day_start:
            self._schedule_save()

    @callback
    def _schedule_save(self, _now=None) -> None:
        if not self._stopping and (self._save_task is None or self._save_task.done()):
            self._save_task = self.hass.async_create_task(self.async_persist())

    async def async_persist(self) -> None:
        async with self._save_lock:
            payload = {"sources": self._sources, "engine": self.engine.dump(), "daily": self.daily.dump()}
            if payload != self._saved:
                try:
                    await self._store.async_save(payload)
                    self._saved = payload
                except Exception:
                    _LOGGER.exception("Could not persist balance accounting")

    async def _on_stop(self, _event) -> None:
        await self.async_stop()

    async def async_stop(self) -> None:
        if not self._stopping:
            self._stopping = True
            for unsubscribe in self._unsub:
                unsubscribe()
            self._unsub.clear()
        if self._save_task is not None:
            await self._save_task
        await self.async_persist()
