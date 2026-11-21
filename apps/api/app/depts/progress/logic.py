"""Pure calculations for Progress. Days are the owner's days in India time."""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Literal
from zoneinfo import ZoneInfo

from app.config import get_settings

WINDOW_DAYS = 7
KrStatus = Literal["on_track", "at_risk", "off_track"]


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


# OKRs and the weekly scorecard (M9b P1-1)

EPSILON = 1e-9


def quarter_of(day: date) -> str:
    return f"{day.year}-Q{(day.month - 1) // 3 + 1}"


def quarter_bounds(quarter: str) -> tuple[date, date]:
    """'2026-Q4' -> (2026-10-01, 2026-12-31). ValueError for anything else."""
    year_text, _, q_text = quarter.partition("-Q")
    if not (year_text.isdigit() and len(year_text) == 4 and q_text in {"1", "2", "3", "4"}):
        raise ValueError(f"not a quarter: {quarter!r}")
    year, q = int(year_text), int(q_text)
    start = date(year, 3 * (q - 1) + 1, 1)
    end = date(year + 1, 1, 1) if q == 4 else date(year, 3 * q + 1, 1)
    return start, end - timedelta(days=1)


def quarter_elapsed(start: date, end: date, on: date) -> float:
    """e = (on - start + 1) / (end - start + 1), clamped to 0..1 (today counts as elapsed)."""
    span = (end - start).days + 1
    return min(max(((on - start).days + 1) / span, 0.0), 1.0)


def kr_score(baseline: float, target: float, current: float) -> float:
    """clamp((current - baseline) / (target - baseline), 0, 1). Works for "down" KRs too
    because numerator and denominator are then both negative."""
    if target == baseline:
        raise ValueError("target must differ from baseline")
    return min(max((current - baseline) / (target - baseline), 0.0), 1.0)


def kr_status(score: float, elapsed: float) -> KrStatus:
    """on_track if s >= e - 0.10, at_risk if s >= e - 0.25, else off_track."""
    if score + EPSILON >= elapsed - 0.10:
        return "on_track"
    if score + EPSILON >= elapsed - 0.25:
        return "at_risk"
    return "off_track"


def objective_score(weighted: Iterable[tuple[int, float]]) -> float | None:
    """sum(w * s) / sum(w); None without key results."""
    pairs = list(weighted)
    total_weight = sum(w for w, _ in pairs)
    if total_weight <= 0:
        return None
    return sum(w * s for w, s in pairs) / total_weight


def habit_rate(habits: Iterable[tuple[int, int]]) -> float | None:
    """sum(min(this_week, target)) / sum(target) for (this_week, target) pairs."""
    pairs = list(habits)
    total = sum(target for _, target in pairs)
    if total <= 0:
        return None
    return sum(min(done, target) for done, target in pairs) / total


def lowest_ratio_first(krs: Iterable[tuple[str, float]], elapsed: float) -> list[str]:
    """KR titles ordered by s/e (worst first); with e == 0, by s."""
    scored = [(s / elapsed if elapsed > 0 else s, i, title) for i, (title, s) in enumerate(krs)]
    return [title for _, _, title in sorted(scored)]
