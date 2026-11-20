"""Pure NGO calculations and the CSR proposal template (no I/O)."""

from collections.abc import Iterable
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

from app.depts.ngo.schemas import Event

CENT = Decimal("0.01")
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
