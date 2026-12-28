"""Graphical setup and reconfiguration of source sensors."""
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import ATTR_UNIT_OF_MEASUREMENT
from homeassistant.helpers import selector

from .const import (
    DOMAIN, GRID_IMPORT, GRID_EXPORT, PERIOD, MAX_AGE, HOUSE_POWER, SOLAR_POWER,
    GRID_POWER, INVERTER_POWER, POWER_INPUTS, SOURCE_KEYS, INVERT_GRID, DERIVE_HOUSE,
    SUPPORTED_PERIOD_MINUTES, DEFAULT_PERIOD_MINUTES, DEFAULT_AGE_LIMIT_SECONDS, MIN_AGE_LIMIT_SECONDS, MAX_AGE_LIMIT_SECONDS,
    ENTRY_ATTRIBUTE,
)
from .measurements import ENERGY_FACTORS, POWER_FACTORS


def _schema() -> vol.Schema:
    entity = selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor"))
    return vol.Schema({
        vol.Required(GRID_IMPORT): entity,
        vol.Required(GRID_EXPORT): entity,
        vol.Required(PERIOD, default=str(DEFAULT_PERIOD_MINUTES)): selector.SelectSelector(selector.SelectSelectorConfig(
            options=[str(minutes) for minutes in SUPPORTED_PERIOD_MINUTES], translation_key="period", mode=selector.SelectSelectorMode.DROPDOWN,
        )),
        vol.Required(MAX_AGE, default=DEFAULT_AGE_LIMIT_SECONDS): selector.NumberSelector(selector.NumberSelectorConfig(
            min=MIN_AGE_LIMIT_SECONDS, max=MAX_AGE_LIMIT_SECONDS, step=15, unit_of_measurement="s", mode=selector.NumberSelectorMode.BOX,
        )),
        vol.Optional(HOUSE_POWER): entity,
        vol.Optional(SOLAR_POWER): entity,
        vol.Optional(GRID_POWER): entity,
        vol.Optional(INVERTER_POWER): entity,
        vol.Required(INVERT_GRID, default=False): selector.BooleanSelector(),
        vol.Required(DERIVE_HOUSE, default=False): selector.BooleanSelector(),
    })


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def _source_error(self, key: str, entity_id: str) -> str | None:
        state = self.hass.states.get(entity_id)
        if state is None:
            return "missing_sensor"
        if state.attributes.get(ENTRY_ATTRIBUTE):
            return "own_sensor"
        unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
        factors = POWER_FACTORS if key in POWER_INPUTS else ENERGY_FACTORS
        if not isinstance(unit, str) or unit not in factors:
            return "invalid_unit"
        return None

    def _validate(self, data: dict[str, Any], entry_id: str | None = None) -> dict[str, str]:
        errors = {}
        if data[GRID_IMPORT] == data[GRID_EXPORT]:
            errors[GRID_EXPORT] = "same_sensor"
        for key in SOURCE_KEYS:
            entity_id = data.get(key)
            if not entity_id:
                continue
            error = self._source_error(key, entity_id)
            if error:
                errors[key] = error
        if data.get(DERIVE_HOUSE) and (
            data.get(HOUSE_POWER) or not data.get(GRID_POWER) or not data.get(INVERTER_POWER)
        ):
            errors[DERIVE_HOUSE] = "invalid_derivation"
        for other in self._async_current_entries():
            if other.entry_id != entry_id and (
                other.data.get(GRID_IMPORT), other.data.get(GRID_EXPORT)
            ) == (data[GRID_IMPORT], data[GRID_EXPORT]):
                errors["base"] = "duplicate"
        return errors

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            errors = self._validate(user_input)
            if not errors:
                return self.async_create_entry(title="Balance Neto Mejorado", data=user_input)
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(_schema(), user_input or {}),
            errors=errors,
        )

    async def async_step_reconfigure(self, user_input=None):
        entry = self._get_reconfigure_entry()
        errors = {}
        if user_input is not None:
            errors = self._validate(user_input, entry.entry_id)
            if not errors:
                data = {**user_input, **{k: user_input.get(k) for k in POWER_INPUTS}}
                return self.async_update_reload_and_abort(entry, data_updates=data)
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                _schema(), {k: v for k, v in (user_input or entry.data).items() if v is not None}
            ),
            errors=errors,
        )
