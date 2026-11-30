"""Pure NGO calculations and the CSR proposal template (no I/O)."""

import calendar
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal

from app.depts.ngo.clock import INDIA
from app.depts.ngo.schemas import Event, EventOutputs, Rag, Verdict

CENT = Decimal("0.01")
HUNDRED = Decimal(100)
EVENT_LABELS = {
    "beach_cleanup": "beach clean-up",
    "blood_camp": "blood donation camp",
    "awareness": "awareness drive",
    "other": "community event",
}


def shortfall(event: Event) -> int:
    return max(0, event.needed - len(event.volunteer_ids))


def is_past(event: Event, now: datetime) -> bool:
    return event.starts_at < now


def volunteer_hours(events: Iterable[Event], now: datetime) -> Decimal:
    """Sum of hours x assigned volunteers over events that have started."""
    total = sum((e.hours * len(e.volunteer_ids) for e in events if is_past(e, now)), Decimal(0))
    return total.quantize(CENT, rounding=ROUND_HALF_UP)


def inr(amount: Decimal) -> str:
    """Indian digit grouping: 500000 -> "₹5,00,000"; 1234567.5 -> "₹12,34,567.50"."""
    value = amount.quantize(CENT, rounding=ROUND_HALF_UP)
    sign = "-" if value < 0 else ""
    whole, _, paise = f"{abs(value):.2f}".partition(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups: list[str] = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        whole = ",".join([*groups, tail])
    return f"{sign}₹{whole}" + ("" if paise == "00" else f".{paise}")


def csr_template(
    company: str, ask_amount: Decimal, purpose: str, events_held: int, hours: Decimal
) -> str:
    """Fill-in-the-blanks CSR proposal used when no real AI is connected."""
    impact = (
        f"- Events held so far: **{events_held}**\n"
        f"- Volunteer-hours contributed: **{hours.normalize():f}**\n"
        if events_held
        else "- Events held so far: [NUMBER]\n- Volunteer-hours contributed: [NUMBER]\n"
    )
    return f"""# CSR Partnership Proposal for {company}

**From:** [YOUR ORGANISATION NAME], Visakhapatnam
**Date:** [DATE]
**Requested support:** {inr(ask_amount)}

## 1. Summary
We request {inr(ask_amount)} from {company} to support: {purpose}

## 2. About us
[YOUR ORGANISATION NAME] is a volunteer-driven group in Vizag. [YEAR FOUNDED], \
[REGISTRATION TYPE AND NUMBER, e.g. Trust/Society; 12A/80G status; CSR-1 registration].

## 3. The need
[DESCRIBE THE PROBLEM IN VIZAG, WITH ONE OR TWO LOCAL FACTS AND THEIR SOURCES]

## 4. What we will do
[ACTIVITIES, LOCATIONS AND TIMELINE]

## 5. Budget
| Item | Amount |
|---|---|
| [ITEM] | [AMOUNT] |
| **Total requested** | **{inr(ask_amount)}** |

## 6. Our impact so far
{impact}
## 7. Fit with CSR rules
This work falls under Schedule VII of the Companies Act, 2013: \
[CONFIRM THE ITEM, e.g. (i) health and sanitation or (iv) environmental sustainability]

## 8. Reporting
[HOW AND WHEN YOU WILL REPORT RESULTS, PHOTOS AND UTILISATION CERTIFICATES]

## 9. Contact
[NAME], [ROLE], [PHONE], [EMAIL]
"""


# Volunteers and attendance


def event_day(event: Event) -> date:
    """The event's calendar date in India."""
    return event.starts_at.astimezone(INDIA).date()


def age_on(dob: date, on: date) -> int:
    """Completed years: dob 2010-03-01 on 2027-02-28 -> 16."""
    return on.year - dob.year - ((on.month, on.day) < (dob.month, dob.day))


def q2(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def ratio(num: Decimal | int | None, den: Decimal | int | None) -> Decimal | None:
    """num / den to 2 places; None when either is missing or den is 0."""
    if num is None or den is None or Decimal(den) == 0:
        return None
    return q2(Decimal(num) / Decimal(den))


def percent(num: Decimal | int | None, den: Decimal | int | None) -> Decimal | None:
    if num is None or den is None or Decimal(den) == 0:
        return None
    return q2(Decimal(num) * HUNDRED / Decimal(den))


@dataclass(frozen=True)
class Mark:
    """One attendance record of a volunteer who is on the roster."""

    checked_in: bool
    hours: Decimal | None


def attended_hours(event_hours: Decimal, marks: Iterable[Mark]) -> Decimal:
    """Sum of (override hours, else the event's hours) over checked-in volunteers."""
    total = sum(
        (m.hours if m.hours is not None else event_hours for m in marks if m.checked_in),
        Decimal(0),
    )
    return q2(total)


def retention(previous: set[int], current: set[int]) -> Decimal | None:
    """Share of the previous window's active volunteers still active now (percent)."""
    return percent(len(previous & current), len(previous))


# Event outputs and conditions


def normalised_gain(outputs: EventOutputs | None) -> Decimal | None:
    """g = (post - pre) / (max - pre); None if a score is missing or pre = max."""
    if outputs is None:
        return None
    pre, post, top = outputs.pre_avg, outputs.post_avg, outputs.max_score
    if pre is None or post is None or top is None or top == pre:
        return None
    return q2((post - pre) / (top - pre))


@dataclass(frozen=True)
class OutputRates:
    kg_per_volunteer_hour: Decimal | None
    plastic_share_pct: Decimal | None
    deferral_rate_pct: Decimal | None
    collection_rate_pct: Decimal | None


def output_rates(
    waste_kg: Decimal | None,
    plastic_kg: Decimal | None,
    registered: int | None,
    deferred: int | None,
    units: int | None,
    hours: Decimal | None,
) -> OutputRates:
    return OutputRates(
        kg_per_volunteer_hour=ratio(waste_kg, hours),
        plastic_share_pct=percent(plastic_kg, waste_kg),
        deferral_rate_pct=percent(deferred, registered),
        collection_rate_pct=percent(units, registered),
    )


def verdict(
    precipitation: float | None, wave: float | None, uv: float | None
) -> tuple[Verdict, list[str]]:
    """Advisory go/no-go: no-go if rain chance >= 70% or waves >= 2.5 m; caution if rain
    chance >= 40% or UV >= 8; else go. Missing values are ignored."""
    stop: list[str] = []
    care: list[str] = []
    if precipitation is not None and precipitation >= 70:
        stop.append(f"Rain chance {precipitation:g}% (70% or more)")
    elif precipitation is not None and precipitation >= 40:
        care.append(f"Rain chance {precipitation:g}% (40% or more)")
    if wave is not None and wave >= 2.5:
        stop.append(f"Waves up to {wave:g} m (2.5 m or more)")
    if uv is not None and uv >= 8:
        care.append(f"UV index {uv:g} (8 or more): shade, water, sunscreen")
    if stop:
        return "no-go", stop + care
    if care:
        return "caution", care
    return "go", []


# Setup navigator


def form_scores(
    weights: Mapping[str, int], table: Mapping[str, Mapping[str, int]], forms: Sequence[str]
) -> dict[str, int]:
    """Sum over criteria of weight x score for each legal form."""
    return {f: sum(w * table[c][f] for c, w in weights.items()) for f in forms}


def best_forms(scores: Mapping[str, int]) -> list[str]:
    top = max(scores.values())
    return [f for f, s in scores.items() if s == top]


def blocked_by(depends_on: Sequence[str], done_keys: set[str], known_keys: set[str]) -> list[str]:
    """Dependencies not yet done (a dependency the owner deleted no longer blocks)."""
    return [k for k in depends_on if k in known_keys and k not in done_keys]


def progress_pct(done: int, total: int) -> int:
    if total == 0:
        return 0
    return int((Decimal(done) * HUNDRED / Decimal(total)).quantize(Decimal(1), ROUND_HALF_UP))


def add_months(day: date, months: int) -> date:
    """Calendar months, clamping to month end: 2030-03-31 - 6 months -> 2029-09-30."""
    index = day.year * 12 + day.month - 1 + months
    year, month = divmod(index, 12)
    last = calendar.monthrange(year, month + 1)[1]
    return date(year, month + 1, min(day.day, last))


# Logframe


def indicator_progress(actual: Decimal, baseline: Decimal, target: Decimal) -> Decimal:
    """(actual - baseline) / (target - baseline) x 100, unclamped (target != baseline)."""
    return q2((actual - baseline) * HUNDRED / (target - baseline))


def clamp_pct(value: Decimal) -> Decimal:
    return min(HUNDRED, max(Decimal(0), value))


def expected_pct(start: date, end: date, today: date) -> Decimal:
    """Share of the indicator's time already elapsed, 0-100."""
    total = (end - start).days
    if total <= 0:
        return HUNDRED
    return clamp_pct(q2(Decimal((today - start).days) * HUNDRED / Decimal(total)))


def rag(progress: Decimal, expected: Decimal) -> Rag:
    """green: on or ahead of pace; amber: at least 75% of the expected pace; else red."""
    if progress >= expected:
        return "green"
    if progress >= expected * Decimal("0.75"):
        return "amber"
    return "red"
