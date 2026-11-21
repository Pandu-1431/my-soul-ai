"""Text drafts for F9 that work without AI: proposal template, payment-reminder
templates by aging bucket and rule-based weekly-review bullets. All deterministic.
Nothing here sends anything: the owner copies the text (email sending will come
through Approvals)."""

from decimal import Decimal
from typing import Literal

from app.depts.f9.schemas import Deal, Kpis, Proposal

TEMPLATE_NOTICE = "Template, AI off: fill in the details before sending."

SERVICE_NAMES = {
    "web": "Website design and development",
    "app": "Mobile app development",
    "ai_agent": "AI agent development",
    "marketing": "Digital marketing",
    "maintenance": "Maintenance and support retainer",
    "other": "IT services",
}


def rupees(amount: Decimal) -> str:
    """Indian grouping: 1234567.5 -> "₹12,34,567.50"."""
    whole, _, fraction = f"{amount:.2f}".partition(".")
    sign = "-" if whole.startswith("-") else ""
    whole = whole.lstrip("-")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups: list[str] = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        whole = ",".join([*groups, tail])
    return f"{sign}₹{whole}.{fraction}"


def proposal_template(
    deal_title: str, client_name: str, deal: Deal, proposal: Proposal, notes: str
) -> str:
    service = SERVICE_NAMES[deal.service]
    lines = [
        f"# Proposal: {deal_title}",
        f"Prepared for {client_name} · version {proposal.version}",
        "",
        "## Scope",
        f"{service} for {client_name}.",
    ]
    if notes.strip():
        lines += ["", notes.strip()]
    lines += [
        "",
        "## Out of scope",
        "- Anything not listed under Scope; it becomes a priced change request.",
        "- Third-party fees (domains, hosting, app-store and API charges).",
        "",
        "## Milestones",
    ]
    if proposal.milestones:
        lines += ["| Milestone | % | Amount | Due |", "|---|---|---|---|"]
        for m in proposal.milestones:
            amount = rupees(deal.value * m.percent / 100)
            due = m.due.isoformat() if m.due else "TBD"
            lines.append(f"| {m.name} | {m.percent}% | {amount} | {due} |")
    else:
        lines.append("- To be agreed (for example 40% on start, 40% on delivery, 20% on go-live).")
    pricing = {"fixed": "Fixed price", "tm": "Time and materials", "retainer": "Monthly retainer"}
    lines += [
        "",
        "## Commercials",
        f"- {pricing[proposal.pricing]}: {rupees(deal.value)} plus GST at 18%.",
        f"- Payment due within {proposal.payment_terms_days} days of each invoice.",
    ]
    if proposal.valid_until:
        lines.append(f"- This proposal is valid until {proposal.valid_until.isoformat()}.")
    lines += [
        "",
        "## Assumptions",
        "- The client shares content, access and feedback within 3 working days of a request.",
        "- One round of revisions per milestone is included.",
    ]
    return "\n".join(lines)


Tone = Literal["gentle", "firm", "msme_notice"]


def reminder_tone(days_overdue: int) -> Tone:
    if days_overdue <= 30:
        return "gentle"
    if days_overdue <= 60:
        return "firm"
    return "msme_notice"


def reminder_template(
    tone: str, sender: str, contact: str, number: str, due_on: str, balance: str, days: int
) -> str:
    greeting = f"Dear {contact},"
    if tone == "gentle":
        body = (
            f"I hope you are well. This is a friendly reminder that invoice {number} for "
            f"{balance} was due on {due_on}. If it has already been paid, please share the "
            "payment reference so we can match it. Otherwise we would be grateful if you could "
            "arrange the payment this week."
        )
    elif tone == "firm":
        body = (
            f"Invoice {number} for {balance} is now {days} days past its due date ({due_on}). "
            "Please arrange payment within the next 7 days, or let us know today if there is "
            "any issue with the invoice so we can resolve it. Further work may need to be "
            "paused until the account is brought up to date."
        )
    else:
        body = (
            f"Invoice {number} for {balance} has been outstanding for {days} days past its due "
            f"date ({due_on}). As a registered micro/small enterprise (Udyam), we are entitled "
            "under section 15 of the MSMED Act, 2006 to payment within the agreed terms and in "
            "any case within 45 days, failing which interest applies and the matter may be "
            "referred to the MSME Samadhaan portal. Please clear the balance within 7 days."
        )
    return (
        f"Subject: Payment reminder: invoice {number}\n\n{greeting}\n\n{body}\n\n"
        f"Regards,\nAccounts, {sender}"
    )


def review_bullets(kpis: Kpis, red: list[str]) -> tuple[list[str], list[str], list[str]]:
    """Rule-based (mock) weekly review: wins from healthy numbers, misses from red KPIs,
    and three priorities that address the misses first."""
    wins: list[str] = []
    misses: list[str] = []
    priorities: list[str] = []
    if kpis.collected > 0:
        wins.append(f"Collected {rupees(kpis.collected)} this week.")
    if kpis.revenue_invoiced > 0:
        wins.append(f"Invoiced {rupees(kpis.revenue_invoiced)} this week.")
    if "overdue_amount" not in red and kpis.receivables > 0:
        wins.append("Overdue invoices are within 20% of receivables.")
    if "overdue_amount" in red:
        misses.append(
            f"Overdue {rupees(kpis.overdue_amount)} is more than 20% of receivables "
            f"({rupees(kpis.receivables)})."
        )
        priorities.append("Chase the oldest overdue invoices (one follow-up per day).")
    if "weighted_pipeline" in red:
        misses.append(
            f"Weighted pipeline {rupees(kpis.weighted_pipeline)} is below 3x the monthly target."
        )
        priorities.append("Add and qualify new leads; send two proposals.")
    if "utilisation" in red:
        misses.append("Team utilisation is outside the 60-90% healthy range.")
        priorities.append("Rebalance team capacity across projects.")
    for default in (
        "Refresh the 13-week cash forecast.",
        "Update next actions on every open deal.",
        "Review project health and next milestones.",
    ):
        if len(priorities) < 3:
            priorities.append(default)
    if not wins:
        wins.append("No collections or invoices recorded this week.")
    if not misses:
        misses.append("No KPI is red this week.")
    return wins, misses, priorities[:3]
