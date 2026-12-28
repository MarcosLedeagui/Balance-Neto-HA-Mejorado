"""Expose calculated values as Home Assistant entities."""
from homeassistant.components.sensor import (
    SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass,
)
from homeassistant.const import UnitOfEnergy, UnitOfPower, UnitOfTime
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, ENTRY_ATTRIBUTE, KEY_ATTRIBUTE


def energy(key: str, icon: str, total: bool = False) -> SensorEntityDescription:
    return SensorEntityDescription(
        key=key, translation_key=key, icon=icon,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY if total else None,
        state_class=SensorStateClass.TOTAL_INCREASING if total else None,
        suggested_display_precision=3,
    )


def power(key: str, icon: str) -> SensorEntityDescription:
    return SensorEntityDescription(
        key=key, translation_key=key, icon=icon,
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    )


def timestamp(key: str) -> SensorEntityDescription:
    return SensorEntityDescription(
        key=key, translation_key=key, device_class=SensorDeviceClass.TIMESTAMP,
    )


DESCRIPTIONS = (
    energy("balance", "mdi:scale-balance"),
    energy("daily_balance", "mdi:scale-balance"),
    energy("daily_imported", "mdi:home-import-outline"),
    energy("daily_exported", "mdi:home-export-outline"),
    energy("yesterday_balance", "mdi:calendar-clock"),
    SensorEntityDescription(
        key="daily_quality", translation_key="daily_quality", device_class=SensorDeviceClass.ENUM,
        options=["complete", "partial", "missing"],
    ),
    energy("period_imported", "mdi:home-import-outline"),
    energy("period_exported", "mdi:home-export-outline"),
    energy("net_imported", "mdi:home-import-outline", True),
    energy("net_exported", "mdi:home-export-outline", True),
    energy("last_balance", "mdi:history"),
    energy("forecast", "mdi:chart-line"),
    power("house_power", "mdi:home-lightning-bolt"),
    power("solar_power", "mdi:solar-power"),
    power("grid_power", "mdi:transmission-tower"),
    power("grid_import_power", "mdi:arrow-down-bold"),
    power("grid_export_power", "mdi:arrow-up-bold"),
    power("available_power", "mdi:flash"),
    timestamp("period_start"),
    timestamp("period_end"),
    timestamp("last_closed_start"),
    SensorEntityDescription(
        key="remaining_minutes", translation_key="remaining_minutes",
        native_unit_of_measurement=UnitOfTime.MINUTES, icon="mdi:timer-outline",
    ),
    SensorEntityDescription(
        key="quality", translation_key="quality", device_class=SensorDeviceClass.ENUM,
        options=["complete", "partial", "missing"],
    ),
    SensorEntityDescription(
        key="incomplete_periods", translation_key="incomplete_periods", icon="mdi:alert-circle-outline",
    ),
)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([BalanceSensor(entry, description) for description in DESCRIPTIONS])


class BalanceSensor(CoordinatorEntity, SensorEntity):
    """A stable sensor identity, independent of the source entity's name."""

    _attr_has_entity_name = True

    def __init__(self, entry, description):
        super().__init__(entry.runtime_data)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}-{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name=entry.title,
            manufacturer="Balance Neto HA Mejorado", model="Balance energético",
        )
        self._attr_extra_state_attributes = {
            ENTRY_ATTRIBUTE: entry.entry_id,
            KEY_ATTRIBUTE: description.key,
        }

    @property
    def native_value(self):
        return self.coordinator.data.get(self.entity_description.key)

    @property
    def available(self):
        return super().available and self.native_value is not None
