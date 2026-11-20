"""Exact invoice arithmetic and summary numbers for F9 (pure functions, no I/O)."""

from collections.abc import Iterable
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from app.depts.f9.schemas import F9LineTotal, Invoice

CENT = Decimal("0.01")


def money(value: Decimal) -> Decimal:
    """Round half-up to 2 places (₹0.005 -> ₹0.01)."""
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def line_totals(invoice: Invoice) -> list[F9LineTotal]:
    return [
        F9LineTotal(
            description=line.description,
            quantity=line.quantity,
            rate=line.rate,
            amount=money(line.quantity * line.rate),
        )
        for line in invoice.items
    ]


def totals(invoice: Invoice) -> tuple[list[F9LineTotal], Decimal, Decimal, Decimal]:
    """(lines, subtotal, tax, total). Each line is rounded, then tax on the subtotal."""
    lines = line_totals(invoice)
    subtotal = money(sum((line.amount for line in lines), Decimal(0)))
    tax = money(subtotal * invoice.tax_percent / 100)
    return lines, subtotal, tax, subtotal + tax


def invoice_total(invoice: Invoice) -> Decimal:
    return totals(invoice)[3]


def outstanding(invoices: Iterable[Invoice]) -> tuple[Decimal, int]:
    """Sum and count of invoices sent but not yet paid (drafts are not owed yet)."""
    sent = [i for i in invoices if i.invoice_status == "sent"]
    return sum((invoice_total(i) for i in sent), Decimal("0.00")), len(sent)


def paid_in_month(invoices: Iterable[Invoice], today: date) -> tuple[Decimal, int]:
    """Sum and count of invoices paid in the same calendar month as `today`."""
    paid = [
        i
        for i in invoices
        if i.invoice_status == "paid"
        and i.paid_on is not None
        and (i.paid_on.year, i.paid_on.month) == (today.year, today.month)
    ]
    return sum((invoice_total(i) for i in paid), Decimal("0.00")), len(paid)
