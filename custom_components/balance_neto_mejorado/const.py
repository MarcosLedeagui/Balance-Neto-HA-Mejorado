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
