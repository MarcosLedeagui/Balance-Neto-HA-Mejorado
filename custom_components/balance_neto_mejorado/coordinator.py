"""Read HA source entities and publish normalized sensor snapshots."""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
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
    DEFAULT_AGE_LIMIT_SECONDS, HEARTBEAT_SECONDS, SAVE_INTERVAL_SECONDS, MAX_FUTURE_SKEW_SECONDS,
    STORAGE_VERSION, storage_key,
)
from .daily import DailyEngine
from .engine import BalanceEngine
from .measurements import ENERGY_FACTORS, POWER_FACTORS, normalize, power_metrics
from .persistence import accounting_payload, restore_accounting
from .snapshot import SensorValue, build_snapshot

_LOGGER = logging.getLogger(__name__)


class BalanceCoordinator(DataUpdateCoordinator[dict[str, SensorValue]]):
    """Use event updates plus a clock heartbeat and persistent accounting."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(hass, _LOGGER, name=DOMAIN, config_entry=entry)
        self.entry = entry
        self.settings = dict(entry.data)
        self.period_seconds = int(self.settings[PERIOD]) * 60
        self.max_age = int(self.settings.get(MAX_AGE, DEFAULT_AGE_LIMIT_SECONDS))
        self.engine = BalanceEngine(self.period_seconds, self.max_age)
        self.daily = DailyEngine(hass.config.time_zone, self.max_age)
        self._store = Store(hass, STORAGE_VERSION, storage_key(entry.entry_id))
        self._save_lock = asyncio.Lock()
        self._saved: Any = None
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
        self.engine, self.daily = restore_accounting(
            saved, self._sources, self.period_seconds, self.max_age, self.hass.config.time_zone
        )
        self._saved = saved
        self._refresh()
        ids = sorted({self.settings[k] for k in SOURCE_KEYS if self.settings.get(k)})
        self._unsub.extend([
            async_track_state_change_event(self.hass, ids, self._refresh),
            async_track_time_interval(self.hass, self._refresh, timedelta(seconds=HEARTBEAT_SECONDS)),
            async_track_utc_time_change(
                self.hass, self._refresh,
                minute=list(range(0, 60, self.period_seconds // 60)), second=0,
            ),
            async_track_time_interval(self.hass, self._schedule_save, timedelta(seconds=SAVE_INTERVAL_SECONDS)),
            self.hass.bus.async_listen(EVENT_HOMEASSISTANT_STOP, self._on_stop),
        ])

    def _value(self, key: str, now: datetime, factors: dict[str, float]) -> float | None:
        entity_id = self.settings.get(key)
        state = self.hass.states.get(entity_id) if entity_id else None
        if state is None:
            return None
        stamp = getattr(state, "last_reported", state.last_updated)
        age = (now - stamp).total_seconds()
        if age > self.max_age or age < -MAX_FUTURE_SKEW_SECONDS:
            return None
        return normalize(state.state, state.attributes.get(ATTR_UNIT_OF_MEASUREMENT), factors)

    def _read_power(self, now: datetime) -> dict[str, float | None]:
        return power_metrics(
            house=self._value(HOUSE_POWER, now, POWER_FACTORS),
            solar=self._value(SOLAR_POWER, now, POWER_FACTORS),
            grid=self._value(GRID_POWER, now, POWER_FACTORS),
            inverter=self._value(INVERTER_POWER, now, POWER_FACTORS),
            derive_house=bool(self.settings.get(DERIVE_HOUSE) and not self.settings.get(HOUSE_POWER)),
            invert_grid=bool(self.settings.get(INVERT_GRID)),
        )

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
        data = build_snapshot(
            self.engine, self.daily, timestamp, valid, daily_valid, self._read_power(now)
        )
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
            payload = accounting_payload(self._sources, self.engine, self.daily)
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
