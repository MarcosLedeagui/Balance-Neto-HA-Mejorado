"""Pure measurement normalization and instantaneous power calculations."""
from __future__ import annotations

import math
from typing import Any

ENERGY_FACTORS = {"Wh": 0.001, "kWh": 1.0, "MWh": 1000.0}
POWER_FACTORS = {"W": 1.0, "kW": 1000.0, "MW": 1_000_000.0}


def normalize(value: Any, unit: str | None, factors: dict[str, float]) -> float | None:
    """Reject unavailable, unknown, nonfinite and unrecognized units."""
    if not isinstance(unit, str) or unit not in factors or isinstance(value, bool):
        return None
    try:
        result = float(value) * factors[unit]
    except (ValueError, TypeError, OverflowError):
        return None
    return result if math.isfinite(result) else None


def power_metrics(*, house: float | None, solar: float | None, grid: float | None,
                  inverter: float | None, derive_house: bool,
                  invert_grid: bool = False) -> dict[str, float | None]:
    """Grid sign convention: positive import, negative export."""
    if grid is not None and invert_grid:
        grid = -grid
    # When a direct measurement is configured, the caller never requests fallback.
    if derive_house and house is None and grid is not None and inverter is not None:
        house = inverter + grid
    return {
        "house_power": house if house is not None and house >= 0 else None,
        "solar_power": solar if solar is not None and solar >= 0 else None,
        "grid_import_power": max(0.0, grid) if grid is not None else None,
        "grid_export_power": max(0.0, -grid) if grid is not None else None,
        "grid_power": grid,
    }


def estimates(balance: float, remaining: float, grid: float | None) -> dict[str, float | None]:
    """Conditional budget and linear forecast, not load-control setpoints."""
    if remaining <= 0:
        return {"available_power": None, "forecast": None}
    return {
        "available_power": max(0.0, balance) * 3_600_000 / remaining,
        "forecast": balance - grid * remaining / 3_600_000 if grid is not None else None,
    }
