"""Sales pipeline numbers for F9 (pure; no I/O)."""

from collections.abc import Iterable
from datetime import date, timedelta
from decimal import Decimal

from app.depts.f9.gst import money
from app.depts.f9.schemas import Deal, Stage

DEFAULT_PROBABILITY: dict[Stage, int] = {
    "lead": 10,
    "qualified": 25,
    "proposal": 50,
    "negotiation": 75,
    "won": 100,
    "lost": 0,
}
OPEN_STAGES: tuple[Stage, ...] = ("lead", "qualified", "proposal", "negotiation")
STALE_DAYS = 14
WIN_RATE_DAYS = 180


def probability(deal: Deal) -> int:
    return deal.probability if deal.probability is not None else DEFAULT_PROBABILITY[deal.stage]


def is_open(deal: Deal) -> bool:
    return deal.stage in OPEN_STAGES


def weighted_value(deal: Deal) -> Decimal:
    return money(deal.value * probability(deal) / 100)


def weighted(deals: Iterable[Deal]) -> Decimal:
    """Σ money(value x probability) over open deals."""
    return sum((weighted_value(d) for d in deals if is_open(d)), Decimal("0.00"))


def stale_reason(deal: Deal, updated_on: date, today: date) -> str | None:
    """Why an open deal is going cold, or None."""
    if not is_open(deal):
        return None
    if deal.next_action_on is not None and deal.next_action_on < today:
        return f"Next action was due {deal.next_action_on.isoformat()}"
    if updated_on < today - timedelta(days=STALE_DAYS):
        return f"No activity for {(today - updated_on).days} days"
    return None


def win_rate(closed: Iterable[tuple[Deal, date]], today: date) -> tuple[Decimal | None, int, int]:
    """(won / (won + lost), won, lost) over deals updated in the last 180 days."""
    since = today - timedelta(days=WIN_RATE_DAYS)
    recent = [d for d, updated in closed if updated >= since]
    won = sum(1 for d in recent if d.stage == "won")
    lost = sum(1 for d in recent if d.stage == "lost")
    if won + lost == 0:
        return None, 0, 0
    return (Decimal(won) / Decimal(won + lost)).quantize(Decimal("0.01")), won, lost
