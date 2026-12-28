"""Integration constants."""
DOMAIN = "balance_neto_mejorado"
GRID_IMPORT = "grid_import"
GRID_EXPORT = "grid_export"
PERIOD = "period"
MAX_AGE = "max_age"
HOUSE_POWER = "house_power"
SOLAR_POWER = "solar_power"
GRID_POWER = "grid_power"
INVERTER_POWER = "inverter_power"
INVERT_GRID = "invert_grid"
DERIVE_HOUSE = "derive_house"
POWER_INPUTS = (HOUSE_POWER, SOLAR_POWER, GRID_POWER, INVERTER_POWER)
SOURCE_KEYS = (GRID_IMPORT, GRID_EXPORT, *POWER_INPUTS)

# Configuration and persistence contracts shared by the pure core and HA adapter.
SUPPORTED_PERIOD_MINUTES = (60, 15)
SUPPORTED_PERIOD_SECONDS = tuple(minutes * 60 for minutes in SUPPORTED_PERIOD_MINUTES)
DEFAULT_PERIOD_MINUTES = SUPPORTED_PERIOD_MINUTES[0]
DEFAULT_AGE_LIMIT_SECONDS = 180
MIN_AGE_LIMIT_SECONDS = 15
MAX_AGE_LIMIT_SECONDS = 900
HEARTBEAT_SECONDS = 10
SAVE_INTERVAL_SECONDS = 60
MAX_FUTURE_SKEW_SECONDS = 5
STORAGE_VERSION = 1
ENTRY_ATTRIBUTE = "balance_neto_mejorado_entry"
KEY_ATTRIBUTE = "balance_neto_mejorado_key"


def storage_key(entry_id: str) -> str:
    return f"{DOMAIN}.{entry_id}"
