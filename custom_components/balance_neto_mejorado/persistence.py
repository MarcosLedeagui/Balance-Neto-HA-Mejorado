"""Pure storage schema and restoration policy; the HA adapter performs I/O."""
from typing import Any

from .daily import DailyEngine
from .engine import BalanceEngine


def restore_accounting(
    saved: Any, sources: list[str], period_seconds: int, max_age: int, zone: str
) -> tuple[BalanceEngine, DailyEngine]:
    """Resume compatible baselines or retain only validated historical totals."""
    interval = BalanceEngine(period_seconds, max_age)
    daily = DailyEngine(zone, max_age)
    if not isinstance(saved, dict):
        return interval, daily

    previous = BalanceEngine.restore(saved.get("engine"), period_seconds, max_age)
    if saved.get("sources") == sources:
        return previous, DailyEngine.restore(saved.get("daily"), zone, max_age)

    # A different pair of physical counters cannot resume the old period/day.
    interval.net_imported = previous.net_imported
    interval.net_exported = previous.net_exported
    interval.incomplete_periods = previous.incomplete_periods
    return interval, daily


def accounting_payload(
    sources: list[str], interval: BalanceEngine, daily: DailyEngine
) -> dict[str, Any]:
    """Keep the original on-disk keys and version for existing installations."""
    return {"sources": list(sources), "engine": interval.dump(), "daily": daily.dump()}
