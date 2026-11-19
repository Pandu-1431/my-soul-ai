"""Pure date and ordering rules for Daily Life. "Today" is the owner's day in India
time (settings.timezone), because the servers run on UTC."""

from collections.abc import Iterable
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from app.config import get_settings

PRIORITY_RANK = {"high": 0, "medium": 1, "low": 2}


def today() -> date:
    return datetime.now(ZoneInfo(get_settings().timezone)).date()


def local_date(moment: datetime) -> date:
    """The calendar day of `moment` in the owner's timezone."""
    return moment.astimezone(ZoneInfo(get_settings().timezone)).date()


def parse_days(values: Iterable[object]) -> set[date]:
    """ISO day strings -> dates; anything unreadable is ignored."""
    days: set[date] = set()
    for value in values:
        if isinstance(value, str):
            try:
                days.add(date.fromisoformat(value))
            except ValueError:
                continue
    return days


def current_streak(days: set[date], on: date) -> int:
    """Consecutive check-in days ending today, or ending yesterday when today is not
    checked in yet (the streak is still alive until the day is over)."""
    cursor = on if on in days else on - timedelta(days=1)
    streak = 0
    while cursor in days:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def week_bounds(on: date) -> tuple[date, date]:
    """Monday and Sunday of the week containing `on`."""
    monday = on - timedelta(days=on.weekday())
    return monday, monday + timedelta(days=6)


def checkins_in_week(days: set[date], on: date) -> int:
    """Check-ins from Monday of `on`'s week up to and including `on` (future days never count)."""
    monday, _ = week_bounds(on)
    return sum(monday <= d <= on for d in days)


def plan_key(priority: str, due_at: datetime | None, item_id: int) -> tuple[int, int, float, int]:
    """Deterministic plan order: high > medium > low, then earliest due (undated last)."""
    return (
        PRIORITY_RANK.get(priority, PRIORITY_RANK["medium"]),
        due_at is None,
        due_at.timestamp() if due_at else 0.0,
        item_id,
    )
