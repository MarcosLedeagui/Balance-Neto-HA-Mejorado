"""Small, framework-independent rules shared by both accounting engines."""
from datetime import datetime, timezone
import math
from typing import Any


def valid_number(value: Any, *, nullable: bool = False, signed: bool = False) -> bool:
    """Accept finite JSON numbers only, including safely handling huge integers."""
    if value is None:
        return nullable
    if type(value) not in (int, float):
        return False
    try:
        return math.isfinite(value) and (signed or value >= 0)
    except OverflowError:
        return False


def valid_timestamp(value: Any) -> bool:
    """Reject timestamps that cannot be represented as UTC datetimes."""
    if not valid_number(value, signed=True):
        return False
    try:
        datetime.fromtimestamp(value, timezone.utc)
    except (OverflowError, OSError, ValueError):
        return False
    return True


def consistent_baseline(saved: dict[str, Any]) -> bool:
    """An accumulated subtotal requires a complete previous counter reading."""
    if type(saved.get("complete")) is not bool:
        return False
    previous = (saved.get("last_sample"), saved.get("last_import"), saved.get("last_export"))
    if all(value is None for value in previous):
        return not (saved["complete"] or saved["imported"] or saved["exported"])
    return all(value is not None for value in previous)


def valid_counter_pair(imported: float | None, exported: float | None) -> bool:
    return valid_number(imported) and valid_number(exported)


def split_at_boundary(
    imported_delta: float, exported_delta: float, previous: float, now: float, boundary: int
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Partition a monotonic increment using a bracketed, validated boundary."""
    before = (boundary - previous) / (now - previous)
    return (
        (imported_delta * before, exported_delta * before),
        (imported_delta * (1 - before), exported_delta * (1 - before)),
    )


def quality_of(valid: bool, complete: bool) -> str:
    """Both accounting engines expose the same three quality states."""
    return ("complete" if complete else "partial") if valid else "missing"
