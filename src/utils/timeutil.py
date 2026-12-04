from datetime import date, datetime
from zoneinfo import ZoneInfo

from src.utils.config import APP_TZ


def now_ist(at: datetime | None = None) -> datetime:
    """Return the current (or converted) timezone-aware datetime in APP_TZ."""
    tz = ZoneInfo(APP_TZ)
    if at is None:
        return datetime.now(tz)
    if at.tzinfo is None:
        return at.replace(tzinfo=tz)
    return at.astimezone(tz)


def today_ist(at: datetime | None = None) -> date:
    """Return today's calendar date in APP_TZ (Asia/Kolkata by default)."""
    return now_ist(at).date()
