"""Compliance calendar for F9: GST, TDS, advance tax, PF/ESI and professional-tax dates.

The rules are a code table (not records), verified on RULES_VERIFIED_ON against the
official portals. Dates move by notification, so every row says "verify on the portal".
A due date on a Sunday is shown unchanged with a note (no guessing about extensions).
"""

import calendar
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal

from app.depts.f9.schemas import BusinessProfile, Obligation

RULES_VERIFIED_ON = date(2026, 11, 20)
DUE_SOON_DAYS = 7
LOOK_BACK_DAYS = 60  # overdue (or recently filed) rows stay on the list this long

LABELS: dict[Obligation, str] = {
    "gstr1": "GSTR-1 (outward supplies)",
    "gstr3b": "GSTR-3B (summary return + GST payment)",
    "tds_deposit": "TDS deposit (challan)",
    "tds_return": "TDS return (24Q/26Q)",
    "advance_tax": "Advance tax instalment",
    "pf_esi": "PF / ESI contribution + ECR",
    "ptax": "Professional tax (AP)",
    "gstr9": "GSTR-9 annual return",
}
PORTALS: dict[Obligation, str] = {
    "gstr1": "https://www.gst.gov.in/",
    "gstr3b": "https://www.gst.gov.in/",
    "gstr9": "https://www.gst.gov.in/",
    "tds_deposit": "https://www.incometax.gov.in/iec/foportal/",
    "tds_return": "https://www.incometax.gov.in/iec/foportal/",
    "advance_tax": "https://www.incometax.gov.in/iec/foportal/",
    "pf_esi": "https://www.epfindia.gov.in/",
    "ptax": "https://ctd.ap.gov.in/",
}
# QRMP GSTR-3B is due on the 22nd for these states/UTs, otherwise the 24th.
QRMP_22ND = {
    "22",
    "23",
    "24",
    "25",
    "26",
    "27",
    "29",
    "30",
    "31",
    "32",
    "33",
    "34",
    "35",
    "36",
    "37",
}
ADVANCE_TAX_PERCENT = {6: 15, 9: 45, 12: 75, 3: 100}  # due month -> cumulative %
TDS_RETURN_DUE = {6: (0, 7, 31), 9: (0, 10, 31), 12: (1, 1, 31), 3: (0, 5, 31)}  # (+year, m, d)


@dataclass(frozen=True)
class Due:
    obligation: Obligation
    period: str  # "YYYY-MM": the month (or quarter's last month / FY's March) it covers
    due_on: date
    percent: int | None = None  # advance tax: cumulative share of the year's tax


def add_months(year: int, month: int, n: int) -> tuple[int, int]:
    index = year * 12 + (month - 1) + n
    return index // 12, index % 12 + 1


def _next(year: int, month: int, day: int) -> date:
    y, m = add_months(year, month, 1)
    return date(y, m, day)


def _dues(profile: BusinessProfile, year: int, month: int) -> Iterator[Due]:
    """Obligations whose period is the given month."""
    period = f"{year:04d}-{month:02d}"
    quarter_end = month in (3, 6, 9, 12)
    if profile.gst_scheme == "monthly":
        yield Due("gstr1", period, _next(year, month, 11))
        yield Due("gstr3b", period, _next(year, month, 20))
    elif quarter_end:
        yield Due("gstr1", period, _next(year, month, 13))
        day = 22 if profile.state_code in QRMP_22ND else 24
        yield Due("gstr3b", period, _next(year, month, day))
    if month == 3:
        yield Due("gstr9", period, date(year, 12, 31))
    if profile.tds_deductor:
        yield Due("tds_deposit", period, date(year, 4, 30) if month == 3 else _next(year, month, 7))
        if quarter_end:
            plus, m, d = TDS_RETURN_DUE[month]
            yield Due("tds_return", period, date(year + plus, m, d))
    if profile.has_employees_pf:
        yield Due("pf_esi", period, _next(year, month, 15))
    if profile.professional_tax:
        yield Due("ptax", period, _next(year, month, 10))
    if profile.advance_tax and month in ADVANCE_TAX_PERCENT:
        yield Due("advance_tax", period, date(year, month, 15), ADVANCE_TAX_PERCENT[month])


def calendar_rows(profile: BusinessProfile, today: date, months: int) -> list[Due]:
    """Every obligation due from LOOK_BACK_DAYS ago up to `months` months ahead."""
    end_y, end_m = add_months(today.year, today.month, months)
    end = date(end_y, end_m, min(today.day, calendar.monthrange(end_y, end_m)[1]))
    start = today - timedelta(days=LOOK_BACK_DAYS)
    rows: list[Due] = []
    for n in range(-12, months + 1):  # GSTR-9 is due 9 months after its period
        y, m = add_months(today.year, today.month, n)
        rows.extend(d for d in _dues(profile, y, m) if start <= d.due_on <= end)
    return sorted(rows, key=lambda d: (d.due_on, d.obligation))


FilingStatus = Literal["filed", "overdue", "due_soon", "upcoming"]


def status(due_on: date, filed: bool, today: date) -> FilingStatus:
    if filed:
        return "filed"
    if due_on < today:
        return "overdue"
    if (due_on - today).days <= DUE_SOON_DAYS:
        return "due_soon"
    return "upcoming"


def sunday_note(due_on: date) -> str | None:
    if due_on.weekday() == 6:
        return "Falls on a Sunday: check the portal for extensions"
    return None
