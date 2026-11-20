"""Pure calculations for Progress. Days are the owner's days in India time."""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.config import get_settings

WINDOW_DAYS = 7


def zone() -> ZoneInfo:
    return ZoneInfo(get_settings().timezone)


def today() -> date:
    return datetime.now(zone()).date()


def local_date(moment: datetime) -> date:
    return moment.astimezone(zone()).date()


@dataclass(frozen=True)
class GoalProgress:
    total: float
    percent: float
    display_percent: float
    remaining: float
    complete: bool
    days_left: int | None
    required_per_day: float | None
    expected_by_today: float | None
    on_track: bool


def goal_progress(
    target: float, total: float, start: date, deadline: date | None, on: date
) -> GoalProgress:
    """Progress towards `target`.

    - percent is the real share of the target (120.0 when exceeded); display caps it at 100.
    - days_left counts today: a deadline of today leaves 1 day; a passed deadline leaves 0.
    - required_per_day = remaining / days_left (0 when complete, None without a usable day).
    - on_track: complete, or (deadline not passed and total >= the straight-line amount
      expected by the end of yesterday, counting from the start day to the deadline
      inclusive). Today is still in progress, so a goal is never behind on its first day.
      Without a deadline there is nothing to fall behind, so it is on track.
    """
    total = round(total, 4)
    percent = round(100 * total / target, 1)
    remaining = round(max(target - total, 0.0), 4)
    complete = total >= target
    days_left: int | None = None
    required: float | None = None
    expected: float | None = None
    on_track = True
    if deadline is not None:
        days_left = max((deadline - on).days + 1, 0)
        if complete:
            required = 0.0
        elif days_left > 0:
            required = round(remaining / days_left, 2)
        span = max((deadline - start).days + 1, 1)
        elapsed = min(max((on - start).days, 0), span)  # whole days before today
        expected = target * elapsed / span
        on_track = complete or (days_left > 0 and total + 1e-9 >= expected)
    return GoalProgress(
        total=total,
        percent=percent,
        display_percent=min(percent, 100.0),
        remaining=remaining,
        complete=complete,
        days_left=days_left,
        required_per_day=required,
        expected_by_today=None if expected is None else round(expected, 2),
        on_track=on_track,
    )


def window(on: date, days: int = WINDOW_DAYS) -> list[date]:
    """The last `days` days ending with `on`, oldest first."""
    return [on - timedelta(days=offset) for offset in range(days - 1, -1, -1)]


def window_utc_bounds(first: date, last: date) -> tuple[datetime, datetime]:
    """[start of `first`, start of the day after `last`) in the owner's timezone."""
    tz = zone()
    return (
        datetime.combine(first, time.min, tzinfo=tz),
        datetime.combine(last + timedelta(days=1), time.min, tzinfo=tz),
    )


def minutes_by_day_and_subject(
    logs: Iterable[tuple[date, int, str]], days: list[date]
) -> tuple[dict[date, int], list[tuple[str, int]]]:
    """Minutes per day inside `days`, and per-subject totals (most minutes first)."""
    in_window = set(days)
    per_day: dict[date, int] = dict.fromkeys(days, 0)
    per_subject: dict[str, int] = defaultdict(int)
    for day, minutes, subject in logs:
        if day in in_window:
            per_day[day] += minutes
            per_subject[subject] += minutes
    subjects = sorted(per_subject.items(), key=lambda s: (-s[1], s[0]))
    return per_day, subjects
