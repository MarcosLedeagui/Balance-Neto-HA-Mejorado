"""Integration smoke test against an installed Home Assistant Core.

Run separately from the dependency-free unittest suite:
python tests/ha_smoke.py
"""
from __future__ import annotations

import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile
from unittest.mock import patch

from homeassistant import bootstrap, loader
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.setup import async_setup_component
from homeassistant.helpers import entity_registry as er

DOMAIN = "balance_neto_mejorado"
ENTRY = "balance_neto_mejorado_entry"
KEY = "balance_neto_mejorado_key"
SOURCE = Path(__file__).resolve().parents[1] / "custom_components" / DOMAIN
SENSOR_KEYS = {
    "balance", "daily_balance", "daily_imported", "daily_exported", "yesterday_balance",
    "daily_quality", "period_imported", "period_exported", "net_imported",
    "net_exported", "last_balance", "forecast", "house_power", "solar_power",
    "grid_power", "grid_import_power", "grid_export_power", "available_power",
    "period_start", "period_end", "last_closed_start", "remaining_minutes",
    "quality", "incomplete_periods",
}


async def run():
    with tempfile.TemporaryDirectory() as temp:
        config = Path(temp)
        shutil.copytree(SOURCE, config / "custom_components" / DOMAIN, ignore=shutil.ignore_patterns("__pycache__"))
        sys.path.insert(0, temp)
        hass = HomeAssistant(temp)
        loader.async_setup(hass)
        hass.config.skip_pip = True
        try:
            # Local CI may prohibit network adapter enumeration; the integration
            # only reads local HA state, so simulate an isolated machine.
            with patch('ifaddr.get_adapters', return_value=[]), patch('homeassistant.components.network.async_get_source_ip', return_value='127.0.0.1'), patch('homeassistant.bootstrap._async_set_up_integrations'):
                assert await bootstrap.async_from_config_dict({}, hass) is hass
                assert await async_setup_component(hass, 'http', {})
            for entity, state, unit in [
                ("sensor.import_meter", "1000", "Wh"),
                ("sensor.export_meter", "5", "kWh"),
                ("sensor.house_meter", "1.8", "kW"),
                ("sensor.solar_meter", "2400", "W"),
                ("sensor.grid_meter", "-0.6", "kW"),
                ("sensor.inverter_meter", "2400", "W"),
            ]:
                hass.states.async_set(entity, state, {"unit_of_measurement": unit})
            form = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
            assert form["type"] == FlowResultType.FORM, form
            data = {
                "grid_import": "sensor.import_meter", "grid_export": "sensor.export_meter",
                "period": "60", "max_age": 180, "house_power": "sensor.house_meter",
                "solar_power": "sensor.solar_meter", "grid_power": "sensor.grid_meter",
                "invert_grid": False, "derive_house": False,
            }
            invalid = await hass.config_entries.flow.async_configure(form["flow_id"], {**data, "grid_export": "sensor.import_meter"})
            assert invalid["type"] == FlowResultType.FORM and invalid["errors"]["grid_export"] == "same_sensor", invalid
            for changes, key, error in (
                ({"grid_import": "sensor.house_meter"}, "grid_import", "invalid_unit"),
                ({"derive_house": True}, "derive_house", "invalid_derivation"),
            ):
                invalid = await hass.config_entries.flow.async_configure(
                    form["flow_id"], {**data, **changes}
                )
                assert invalid["type"] == FlowResultType.FORM and invalid["errors"][key] == error, invalid
            result = await hass.config_entries.flow.async_configure(form["flow_id"], data)
            assert result["type"] == FlowResultType.CREATE_ENTRY, result
            await hass.async_block_till_done()
            entry = result["result"]
            assert entry.state == ConfigEntryState.LOADED, entry.state
            registry = er.async_get(hass)
            registered = {item.unique_id.removeprefix(entry.entry_id + "-"): item.entity_id
                          for item in er.async_entries_for_config_entry(registry, entry.entry_id)}
            def read(key):
                state = hass.states.get(registered[key])
                assert state is not None, key
                return state.state
            assert set(registered) == SENSOR_KEYS, registered.keys()

            def assert_sensor_identity():
                current = {item.unique_id: item.entity_id
                           for item in er.async_entries_for_config_entry(registry, entry.entry_id)}
                assert current == {f"{entry.entry_id}-{key}": entity_id
                                   for key, entity_id in registered.items()}, current
                # Available sensors expose the metadata used by the dashboard;
                # registration must remain stable even for unavailable sensors.
                for key, entity_id in registered.items():
                    state = hass.states.get(entity_id)
                    assert state is not None, entity_id
                    if state.state not in ("unknown", "unavailable"):
                        assert state.attributes[ENTRY] == entry.entry_id, entity_id
                        assert state.attributes[KEY] == key, entity_id

            assert_sensor_identity()
            assert float(read("grid_power")) == -600
            assert float(read("grid_import_power")) == 0
            assert float(read("house_power")) == 1800, read("house_power")
            assert float(read("solar_power")) == 2400
            assert float(read("grid_export_power")) == 600
            hass.states.async_set("sensor.import_meter", "1100", {"unit_of_measurement": "Wh"})
            hass.states.async_set("sensor.export_meter", "5.4", {"unit_of_measurement": "kWh"})
            await hass.async_block_till_done()
            assert abs(float(read("balance"))-.3) < 1e-6, read("balance")
            assert abs(float(read("daily_balance"))-.3) < 1e-6
            assert abs(float(read("daily_imported"))-.1) < 1e-6
            assert abs(float(read("daily_exported"))-.4) < 1e-6
            assert read("daily_quality") in ("partial", "complete")
            assert read("yesterday_balance") == "unavailable"
            hass.states.async_set("sensor.house_meter", "unavailable", {"unit_of_measurement": "kW"})
            await hass.async_block_till_done()
            assert read("house_power") == "unavailable"
            hass.states.async_set("sensor.import_meter", "unavailable", {"unit_of_measurement": "Wh"})
            await hass.async_block_till_done()
            assert read("balance") == "unavailable"
            assert read("daily_balance") == "unavailable"
            assert read("daily_quality") == "missing"
            hass.states.async_set("sensor.import_meter", "1100", {"unit_of_measurement": "Wh"})
            await hass.async_block_till_done()
            assert abs(float(read("balance"))-.3) < 1e-6
            assert await hass.config_entries.async_reload(entry.entry_id)
            await hass.async_block_till_done()
            assert abs(float(read("balance"))-.3) < 1e-6
            assert abs(float(read("daily_balance"))-.3) < 1e-6
            assert_sensor_identity()
            reconfigure = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "reconfigure", "entry_id": entry.entry_id})
            new_data = {k:v for k,v in data.items() if k != "house_power"}
            # The same export sign should be shown even with the opposite
            # raw convention when the installation is reconfigured.
            hass.states.async_set("sensor.grid_meter", "0.6", {"unit_of_measurement": "kW"})
            new_data.update(inverter_power="sensor.inverter_meter", derive_house=True, invert_grid=True)
            result = await hass.config_entries.flow.async_configure(reconfigure["flow_id"], new_data)
            assert result["type"] == FlowResultType.ABORT and result["reason"] == "reconfigure_successful", result
            await hass.async_block_till_done()
            assert entry.state == ConfigEntryState.LOADED, entry.state
            assert float(read("house_power")) == 1800, read("house_power")
            assert abs(float(read("balance"))-.3) < 1e-6
            assert_sensor_identity()
            assert float(read("grid_power")) == -600
            assert float(read("grid_import_power")) == 0
            assert float(read("grid_export_power")) == 600
            hass.states.async_set("sensor.grid_meter", "-0.5", {"unit_of_measurement": "kW"})
            hass.states.async_set("sensor.inverter_meter", "0", {"unit_of_measurement": "W"})
            hass.states.async_set("sensor.solar_meter", "0", {"unit_of_measurement": "W"})
            await hass.async_block_till_done()
            assert float(read("house_power")) == 500
            assert float(read("solar_power")) == 0
            assert float(read("grid_power")) == 500
            assert float(read("grid_import_power")) == 500
            assert float(read("grid_export_power")) == 0
            assert abs(float(read("daily_balance"))-.3) < 1e-6
            assert await hass.config_entries.async_unload(entry.entry_id)
            await hass.async_block_till_done()
            print("HA smoke: validation, configuration/reconfiguration, 24 stable sensor identities and metadata, units, inverted grid sign, day/night, updates, unavailable, persistence and unload passed.")
        finally:
            await hass.async_stop(force=True)
            sys.path.remove(temp)


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    asyncio.run(run())
