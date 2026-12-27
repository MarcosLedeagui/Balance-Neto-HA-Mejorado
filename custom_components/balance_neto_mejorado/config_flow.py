"""Graphical setup and reconfiguration of source sensors."""
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import ATTR_UNIT_OF_MEASUREMENT
from homeassistant.helpers import selector

from .const import (
    DOMAIN, GRID_IMPORT, GRID_EXPORT, PERIOD, MAX_AGE, HOUSE_POWER, SOLAR_POWER,
    GRID_POWER, INVERTER_POWER, POWER_INPUTS, SOURCE_KEYS, INVERT_GRID, DERIVE_HOUSE,
)
from .engine import ENERGY_FACTORS, POWER_FACTORS


def _schema():
    entity = selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor"))
    return vol.Schema({
        vol.Required(GRID_IMPORT): entity,
        vol.Required(GRID_EXPORT): entity,
        vol.Required(PERIOD, default="60"): selector.SelectSelector(selector.SelectSelectorConfig(
            options=["60", "15"], translation_key="period", mode=selector.SelectSelectorMode.DROPDOWN,
        )),
        vol.Required(MAX_AGE, default=180): selector.NumberSelector(selector.NumberSelectorConfig(
            min=15, max=900, step=15, unit_of_measurement="s", mode=selector.NumberSelectorMode.BOX,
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

    def _validate(self, data, entry_id=None):
        errors = {}
        if data[GRID_IMPORT] == data[GRID_EXPORT]:
            errors[GRID_EXPORT] = "same_sensor"
        for key in SOURCE_KEYS:
            entity_id = data.get(key)
            if not entity_id:
                continue
            state = self.hass.states.get(entity_id)
            if state is None:
                errors[key] = "missing_sensor"
            elif state.attributes.get("balance_neto_mejorado_entry"):
                errors[key] = "own_sensor"
            elif state.attributes.get(ATTR_UNIT_OF_MEASUREMENT) not in (
                POWER_FACTORS if key in POWER_INPUTS else ENERGY_FACTORS
            ):
                errors[key] = "invalid_unit"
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
