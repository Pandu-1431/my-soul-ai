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


# Retention and drill measures (M9b P1-3)

UPSC_TIME_LIMITS = {150: 7.0, 250: 11.0}  # words -> minutes per answer


def retention(qualities: list[int]) -> float | None:
    """Reviews with q >= 3 / all reviews; None without reviews."""
    if not qualities:
        return None
    return sum(q >= 3 for q in qualities) / len(qualities)


def words_per_minute(words: int, seconds: float) -> float:
    """WPM = words / (seconds / 60)."""
    return words / (seconds / 60)


def fillers_per_100(fillers: int, words: int) -> float | None:
    return None if words == 0 else fillers / words * 100


def writing_pace(words: int, minutes: float) -> float:
    return words / minutes


def required_pace(limit_words: int, time_limit_min: float | None) -> float | None:
    """Words per minute needed to write `limit_words` in the time limit (UPSC: 150 words in
    7 minutes, 250 in 11); None when no limit is known."""
    limit = time_limit_min or UPSC_TIME_LIMITS.get(limit_words)
    return None if limit is None else limit_words / limit


def review_streak(days: set[date], on: date) -> int:
    """Consecutive review days ending today, or yesterday while today is still open."""
    cursor = on if on in days else on - timedelta(days=1)
    streak = 0
    while cursor in days:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def count_words(text: str) -> int:
    return len(text.split())
