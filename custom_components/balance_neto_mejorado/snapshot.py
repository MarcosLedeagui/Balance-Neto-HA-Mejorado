"""Build the published sensor snapshot without Home Assistant or side effects."""
from datetime import datetime, timezone
import math

from .accounting import quality_of
from .daily import DailyEngine
from .engine import BalanceEngine
from .measurements import estimates

SensorValue = float | int | str | datetime | None


def _date(value: int | None) -> datetime | None:
    return datetime.fromtimestamp(value, timezone.utc) if value is not None else None


def _published_value(key: str, value: SensorValue) -> SensorValue:
    """Limit Recorder precision, never the precision of the accounting engines."""
    if not isinstance(value, float):
        return value
    if not math.isfinite(value):
        return None
    precision = 0 if key.endswith("_power") else 6 if key.startswith("net_") else 3
    return round(value, precision)


def build_snapshot(
    interval: BalanceEngine,
    daily: DailyEngine,
    timestamp: float,
    interval_valid: bool,
    daily_valid: bool,
    power: dict[str, float | None],
) -> dict[str, SensorValue]:
    """Combine the two independent balances and instantaneous measurements."""
    remaining = max(0, (interval.period_end or timestamp) - timestamp)
    quality = quality_of(interval_valid, interval.complete)
    forecast = (
        estimates(interval.balance, remaining, power["grid_power"])
        if quality == "complete"
        else {"available_power": None, "forecast": None}
    )
    data: dict[str, SensorValue] = {
        "balance": interval.balance if interval_valid else None,
        "period_imported": interval.imported if interval_valid else None,
        "period_exported": interval.exported if interval_valid else None,
        "net_imported": interval.net_imported,
        "net_exported": interval.net_exported,
        "last_balance": interval.last_balance,
        "period_start": _date(interval.period_start),
        "period_end": _date(interval.period_end),
        "last_closed_start": _date(interval.last_closed_start),
        "remaining_minutes": math.ceil(remaining / 60),
        "quality": quality,
        "incomplete_periods": interval.incomplete_periods,
        "daily_balance": daily.balance if daily_valid else None,
        "daily_imported": daily.imported if daily_valid else None,
        "daily_exported": daily.exported if daily_valid else None,
        "daily_quality": quality_of(daily_valid, daily.complete),
        "yesterday_balance": daily.yesterday_balance,
        **power,
        **forecast,
    }
    return {key: _published_value(key, value) for key, value in data.items()}
