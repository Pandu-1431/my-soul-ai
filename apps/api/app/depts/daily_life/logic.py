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


# Time-blocking, time audit and energy (M9b P1-2)

DEEP_MIN = 90
SHALLOW_MIN = 30
BREAK_MIN = 15
DEEP_LATEST_END = 12 * 60
SHALLOW_EARLIEST = 14 * 60
SLEEP_NEED_H = 7.5
WHO_WEEKLY_MIN = 150


def to_minutes(hhmm: str) -> int:
    hours, minutes = hhmm.split(":")
    return int(hours) * 60 + int(minutes)


def to_hhmm(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def overlaps(a: tuple[int, int], b: tuple[int, int]) -> bool:
    """start < other.end and end > other.start; touching edges do not overlap."""
    return a[0] < b[1] and a[1] > b[0]


def adherence(blocks: Iterable[tuple[int, int]]) -> float | None:
    """sum(min(actual, planned)) / sum(planned) over (planned, actual) pairs."""
    pairs = list(blocks)
    planned = sum(p for p, _ in pairs)
    if planned <= 0:
        return None
    return sum(min(a, p) for p, a in pairs) / planned


def deep_ratio(by_category: dict[str, int]) -> float | None:
    """(deep + study) / total planned minutes."""
    total = sum(by_category.values())
    if total <= 0:
        return None
    return (by_category.get("deep", 0) + by_category.get("study", 0)) / total


def activity_minutes(moderate: int, vigorous: int) -> int:
    """WHO equivalence: one vigorous minute counts as two moderate minutes."""
    return moderate + 2 * vigorous


def sleep_debt(hours: list[float]) -> float:
    """max(0, 7.5 * n - sum(sleep_h)) over the n logged days."""
    return max(0.0, SLEEP_NEED_H * len(hours) - sum(hours))


Slot = tuple[int, int, str, int | None]  # start, end, category, task id


def _first_free(
    occupied: list[tuple[int, int]], earliest: int, duration: int, latest_end: int
) -> int | None:
    start = earliest
    while start + duration <= latest_end:
        clash = [o for o in occupied if overlaps((start, start + duration), o)]
        if not clash:
            return start
        start = max(o[1] for o in clash)
    return None


def suggest_blocks(
    busy: list[tuple[int, int]],
    high: list[int],
    other: list[int],
    day_start: int,
    day_end: int,
) -> tuple[list[Slot], list[int]]:
    """Fill free time between day_start and day_end around the `busy` blocks.

    High-priority tasks get 90-minute deep blocks ending by 12:00, each followed by a
    15-minute break when that time is free; the rest (and high tasks that did not fit
    in the morning) get 30-minute shallow blocks from 14:00. Returns the slots in time
    order and the task ids that did not fit.
    """
    occupied = list(busy)
    slots: list[Slot] = []
    shallow_queue: list[int] = []
    cursor = day_start
    for task_id in high:
        start = _first_free(occupied, cursor, DEEP_MIN, min(DEEP_LATEST_END, day_end))
        if start is None:
            shallow_queue.append(task_id)
            continue
        end = start + DEEP_MIN
        slots.append((start, end, "deep", task_id))
        occupied.append((start, end))
        cursor = end
        rest = (end, end + BREAK_MIN)
        if rest[1] <= day_end and not any(overlaps(rest, o) for o in occupied):
            slots.append((rest[0], rest[1], "break", None))
            occupied.append(rest)
            cursor = rest[1]
    unscheduled: list[int] = []
    cursor = max(SHALLOW_EARLIEST, day_start)
    for task_id in shallow_queue + other:
        start = _first_free(occupied, cursor, SHALLOW_MIN, day_end)
        if start is None:
            unscheduled.append(task_id)
            continue
        slots.append((start, start + SHALLOW_MIN, "shallow", task_id))
        occupied.append((start, start + SHALLOW_MIN))
        cursor = start + SHALLOW_MIN
    return sorted(slots), unscheduled


def reorder_slots(slots: list[Slot], order: list[int]) -> list[Slot] | None:
    """Put tasks into the same slot grid in a new order, keeping deep tasks in deep slots
    and shallow in shallow. None unless `order` holds every scheduled id exactly once."""
    ids = [s[3] for s in slots if s[3] is not None]
    if len(order) != len(ids) or set(order) != set(ids):
        return None
    category = {s[3]: s[2] for s in slots if s[3] is not None}
    queues = {c: [i for i in order if category[i] == c] for c in set(category.values())}
    out: list[Slot] = []
    for start, end, cat, task_id in slots:
        out.append((start, end, cat, queues[cat].pop(0) if task_id is not None else None))
    return out
