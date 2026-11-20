"""The current time for the NGO department (replaceable in tests)."""

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

INDIA = ZoneInfo("Asia/Kolkata")


def now() -> datetime:
    return datetime.now(UTC)
