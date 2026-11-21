"""The current India date for UPSC (replaceable in tests)."""

from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

INDIA = ZoneInfo("Asia/Kolkata")


def now() -> datetime:
    return datetime.now(UTC)


def today(at: datetime | None = None) -> date:
    """The calendar date in India: 18:00 UTC is already 23:30 IST, 18:30 UTC is midnight."""
    return (at or now()).astimezone(INDIA).date()
