"""Compliance calendar: expand obligation rules into due dates (pure, no I/O).

The calendar for financial year `fy` (1 April fy - 31 March fy+1) lists every filing that
falls due inside that year, e.g. FY 2027 shows 10BD due 31 May 2027 (for donations of
FY 2026-27). Relative rules are anchored on an AGM date or a statutory ID's validity.
"""

from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta

from app.depts.ngo.logic import add_months
from app.depts.ngo.schemas import ComplianceState, DueRule

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


@dataclass(frozen=True)
class Due:
    due: date
    period: str
    provisional: bool = False


def fy_of(day: date) -> int:
    return day.year if day.month >= 4 else day.year - 1


def fy_label(fy: int) -> str:
    return f"FY {fy}-{(fy + 1) % 100:02d}"


def fy_bounds(fy: int) -> tuple[date, date]:
    return date(fy, 4, 1), date(fy + 1, 3, 31)


def in_fy(day: date, fy: int) -> bool:
    start, end = fy_bounds(fy)
    return start <= day <= end


def monthly_due(year: int, month: int, rule: DueRule) -> date:
    """Due date for something incurred in (year, month): `day` of the next month, except
    March with `march_due_day` (TDS: 7th of next month, 30 April for March)."""
    if month == 3 and rule.march_due_day is not None:
        return date(year, 4, rule.march_due_day)
    nxt = add_months(date(year, month, 1), 1)
    return _safe(nxt.year, nxt.month, rule.day or 1)


def _safe(year: int, month: int, day: int) -> date:
    """date() that clamps the day to the month's end (31 -> 30 in a 30-day month)."""
    return date(year, month, min(day, monthrange(year, month)[1]))


def monthly(rule: DueRule, fy: int) -> list[Due]:
    out: list[Due] = []
    for index in range(-2, 13):  # incurred Feb fy .. Mar fy+1, filtered to the FY
        incurred = add_months(date(fy, 4, 1), index)
        due = monthly_due(incurred.year, incurred.month, rule)
        if in_fy(due, fy):
            out.append(Due(due, f"{MONTHS[incurred.month - 1]} {incurred.year}"))
    return out


def quarterly(rule: DueRule, fy: int) -> list[Due]:
    """`dates` are the four quarters' due (month, day) in order; the year rolls forward
    each time the month goes backwards (Q1 31 Jul, Q2 31 Oct, Q3 31 Jan, Q4 31 May)."""
    out: list[Due] = []
    for q_fy in (fy - 1, fy):
        year, previous = q_fy, 0
        for number, (month, day) in enumerate(rule.dates, start=1):
            if month < previous:
                year += 1
            previous = month
            due = _safe(year, month, day)
            if in_fy(due, fy):
                out.append(Due(due, f"Q{number} {fy_label(q_fy)}"))
    return out


def yearly(rule: DueRule, fy: int) -> list[Due]:
    assert rule.month is not None and rule.day is not None
    year = fy if rule.month >= 4 else fy + 1
    due = _safe(year, rule.month, rule.day)
    # Filings due after March are usually about the year that just ended
    return [Due(due, fy_label(fy - 1 if rule.month >= 4 else fy))]


def relative(rule: DueRule, anchors: list[tuple[date, bool]], fy: int) -> list[Due]:
    """anchors: (anchor date, provisional). AGM-anchored dues follow the FY's AGM even
    when they spill into the next FY; validity-anchored dues must fall inside the FY."""
    out: list[Due] = []
    for anchor, provisional in anchors:
        due = add_months(anchor, rule.offset_months) + timedelta(days=rule.offset_days)
        if rule.anchor == "agm" or in_fy(due, fy):
            label = fy_label(fy - 1) if rule.anchor == "agm" else f"before {anchor:%d %b %Y}"
            out.append(Due(due, label, provisional))
    return out


def once(rule: DueRule, fy: int) -> list[Due]:
    if rule.on is not None and in_fy(rule.on, fy):
        return [Due(rule.on, "one-time")]
    return []


def occurrences(
    frequency: str, rule: DueRule, fy: int, anchors: list[tuple[date, bool]] | None = None
) -> list[Due]:
    if frequency == "monthly":
        return monthly(rule, fy)
    if frequency == "quarterly":
        return quarterly(rule, fy)
    if frequency == "yearly":
        return yearly(rule, fy)
    if frequency == "once":
        return once(rule, fy)
    return relative(rule, anchors or [], fy)


def state(due: date, today: date, filed: bool) -> tuple[int, ComplianceState]:
    """days_left and state: overdue < 0, due_soon 0-14, upcoming > 14, or filed."""
    days = (due - today).days
    if filed:
        return days, "filed"
    if days < 0:
        return days, "overdue"
    if days <= 14:
        return days, "due_soon"
    return days, "upcoming"
