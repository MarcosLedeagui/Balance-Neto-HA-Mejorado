"""Balance Neto HA Mejorado (MIT; based on Miguel Ángel López Vicente's integration)."""
from pathlib import Path

from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import DOMAIN, STORAGE_VERSION, storage_key
from .coordinator import BalanceCoordinator

PLATFORMS = [Platform.SENSOR]


async def async_setup(hass: HomeAssistant, _config: dict) -> bool:
    """Expose the bundled dashboard resource once, without changing dashboards."""
    await hass.http.async_register_static_paths([
        StaticPathConfig(
            f"/{DOMAIN}/card.js",
            str(Path(__file__).parent / "www" / "card.js"),
            False,
        )
    ])
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    coordinator = BalanceCoordinator(hass, entry)
    entry.runtime_data = coordinator
    try:
        await coordinator.async_initialize()
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    except Exception:
        await coordinator.async_stop()
        raise
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    if await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        await entry.runtime_data.async_stop()
        return True
    return False


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Remove only this entry's persisted accounting when explicitly deleted."""
    await Store(hass, STORAGE_VERSION, storage_key(entry.entry_id)).async_remove()
