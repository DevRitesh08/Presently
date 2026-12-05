import math
from datetime import datetime, timedelta

from src.services.errors import ServiceError
from src.utils.timeutil import now_ist

MAX_FAILURES = 5
LOCK_MINUTES = 15

# In-process failure history; a multi-process setup would move this to Redis or Postgres.
_FAILURES: dict[tuple[str, str], list[datetime]] = {}


def _prune(key: tuple[str, str], current: datetime) -> list[datetime]:
    cutoff = current - timedelta(minutes=LOCK_MINUTES)
    recent = [ts for ts in _FAILURES.get(key, []) if ts > cutoff]
    if recent:
        _FAILURES[key] = recent
    else:
        _FAILURES.pop(key, None)
    return recent


def check_allowed(key: tuple[str, str], now: datetime | None = None) -> None:
    """Raise ServiceError if key has 5+ failed attempts in the last 15 minutes."""
    current = now or now_ist()
    recent = _prune(key, current)
    if len(recent) >= MAX_FAILURES:
        unlock_at = recent[0] + timedelta(minutes=LOCK_MINUTES)
        mins = max(1, math.ceil((unlock_at - current).total_seconds() / 60))
        raise ServiceError(
            f"Too many failed login attempts. Try again in {mins} minute(s)."
        )


def record_failure(key: tuple[str, str], now: datetime | None = None) -> None:
    """Record a failed login timestamp for throttling."""
    current = now or now_ist()
    recent = _prune(key, current)
    recent.append(current)
    _FAILURES[key] = recent


def reset(key: tuple[str, str]) -> None:
    """Clear failed login history after a successful sign-in."""
    _FAILURES.pop(key, None)
