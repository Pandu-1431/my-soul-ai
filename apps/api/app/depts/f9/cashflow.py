"""13-week cash flow and monthly burn for F9 (pure; no I/O).

Weeks start on Monday (India date). Week 1 is the week containing today; its opening
balance is the latest recorded cash balance. Money in or out dated before week 1 (an
overdue receivable) is counted in week 1; recurring expenses roll forward from their
`next_on` date (earlier occurrences are assumed paid).
"""

import calendar
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from app.depts.f9.gst import money
from app.depts.f9.schemas import Expense

ZERO = Decimal("0.00")
MONTHS_PER_STEP = {"monthly": 1, "quarterly": 3, "yearly": 12}


def monday(day: date) -> date:
    return day - timedelta(days=day.weekday())


def shift_months(day: date, n: int) -> date:
    index = day.year * 12 + day.month - 1 + n
    year, month = index // 12, index % 12 + 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def occurrences(expense: Expense, end: date) -> list[date]:
    """Dates the expense is paid from `next_on` up to `end` (inclusive). Monthly steps keep
    the original day, clamped to short months (31 Jan -> 28 Feb -> 31 Mar)."""
    dates: list[date] = []
    if expense.frequency == "once":
        return [expense.next_on] if expense.next_on <= end else []
    step = 0
    while True:
        if expense.frequency == "weekly":
            day = expense.next_on + timedelta(weeks=step)
        else:
            day = shift_months(expense.next_on, step * MONTHS_PER_STEP[expense.frequency])
        if day > end:
            return dates
        dates.append(day)
        step += 1


def monthly_burn(expenses: Iterable[Expense]) -> Decimal:
    """Σ recurring costs per month: weekly x 52/12, quarterly / 3, yearly / 12 (one-off
    costs are not burn)."""
    total = Decimal(0)
    for e in expenses:
        if e.frequency == "monthly":
            total += e.amount
        elif e.frequency == "weekly":
            total += e.amount * 52 / 12
        elif e.frequency == "quarterly":
            total += e.amount / 3
        elif e.frequency == "yearly":
            total += e.amount / 12
    return money(total)


@dataclass(frozen=True)
class Week:
    week_start: date
    opening: Decimal
    receipts: Decimal
    payments: Decimal
    closing: Decimal


def forecast(
    opening: Decimal,
    receipts: Iterable[tuple[date, Decimal]],
    payments: Iterable[tuple[date, Decimal]],
    today: date,
    weeks: int,
) -> list[Week]:
    """closing_w = opening_w + receipts_w - payments_w; opening_{w+1} = closing_w."""
    first = monday(today)

    def index(day: date) -> int:
        return max(0, (day - first).days // 7)

    money_in = [ZERO] * weeks
    money_out = [ZERO] * weeks
    for day, amount in receipts:
        if index(day) < weeks:
            money_in[index(day)] += amount
    for day, amount in payments:
        if index(day) < weeks:
            money_out[index(day)] += amount
    rows: list[Week] = []
    balance = opening
    for w in range(weeks):
        closing = balance + money_in[w] - money_out[w]
        rows.append(Week(first + timedelta(weeks=w), balance, money_in[w], money_out[w], closing))
        balance = closing
    return rows


def runway_weeks(rows: list[Week]) -> int | None:
    """1-based number of the first week that closes below zero; None if none does."""
    for number, row in enumerate(rows, start=1):
        if row.closing < 0:
            return number
    return None
