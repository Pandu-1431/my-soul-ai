"""Spaced repetition (SM-2) and dates for the languages department. Pure functions."""

import math
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

INDIA = ZoneInfo("Asia/Kolkata")
MIN_EASE = 1.3
MAX_INTERVAL_DAYS = 36_500  # 100 years: keeps due dates far from date.max


def today_india() -> date:
    """Today's date in India (the owner's day). Replaced in tests."""
    return datetime.now(INDIA).date()


@dataclass(frozen=True)
class Schedule:
    repetitions: int
    interval_days: int
    ease: float


def round_half_up(value: float) -> int:
    """12.5 -> 13 (Python's round() would give 12, banker's rounding)."""
    return math.floor(value + 0.5)


def sm2(quality: int, repetitions: int, interval_days: int, ease: float) -> Schedule:
    """One SM-2 review step.

    q < 3: repetitions = 0, interval = 1.
    q >= 3: repetitions += 1; interval = 1 (first), 6 (second), else round(previous * ease)
    using the ease from before this review (at least 1 day, at most MAX_INTERVAL_DAYS).
    ease = max(1.3, ease + 0.1 - (5 - q) * (0.08 + (5 - q) * 0.02)), for every grade.
    """
    if not 0 <= quality <= 5:
        raise ValueError("quality must be 0-5")
    if quality < 3:
        repetitions, interval_days = 0, 1
    else:
        repetitions += 1
        if repetitions == 1:
            interval_days = 1
        elif repetitions == 2:
            interval_days = 6
        else:
            interval_days = min(MAX_INTERVAL_DAYS, max(1, round_half_up(interval_days * ease)))
    miss = 5 - quality
    new_ease = max(MIN_EASE, ease + 0.1 - miss * (0.08 + miss * 0.02))
    return Schedule(repetitions, interval_days, round(new_ease, 6))


def next_due(today: date, interval_days: int) -> date:
    return today + timedelta(days=interval_days)
