"""The current India date/time for F9 (replaceable in tests)."""

from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

INDIA = ZoneInfo("Asia/Kolkata")


def now() -> datetime:
    return datetime.now(UTC)


def today(at: datetime | None = None) -> date:
    """The calendar date in India at `at` (default: now). 19:00 UTC on the 30th is
    already 00:30 on the 1st in India, so month boundaries follow India time."""
    return (at or now()).astimezone(INDIA).date()
