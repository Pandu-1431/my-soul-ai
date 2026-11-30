"""Exact invoice arithmetic and summary numbers for F9 (pure functions, no I/O)."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.depts.f9.gst import CENT, SupplyType, gst_split, money
from app.depts.f9.schemas import F9LineTotal, Invoice

__all__ = ["CENT", "money"]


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


@dataclass(frozen=True)
class Amounts:
    lines: list[F9LineTotal]
    subtotal: Decimal  # taxable value
    cgst: Decimal
    sgst: Decimal
    igst: Decimal
    tax: Decimal
    total: Decimal


def amounts(invoice: Invoice, supply: SupplyType = "intra") -> Amounts:
    """Each line is rounded half-up, then tax on the subtotal. GST invoices (gst_rate set)
    split into CGST+SGST (intra), IGST (inter) or nothing (export under LUT); older
    invoices use their single tax_percent."""
    lines = line_totals(invoice)
    subtotal = money(sum((line.amount for line in lines), Decimal(0)))
    zero = Decimal("0.00")
    if invoice.gst_rate is None:
        tax = money(subtotal * invoice.tax_percent / 100)
        return Amounts(lines, subtotal, zero, zero, zero, tax, subtotal + tax)
    cgst, sgst, igst = gst_split(subtotal, invoice.gst_rate, supply)
    tax = cgst + sgst + igst
    return Amounts(lines, subtotal, cgst, sgst, igst, tax, subtotal + tax)


def totals(
    invoice: Invoice, supply: SupplyType = "intra"
) -> tuple[list[F9LineTotal], Decimal, Decimal, Decimal]:
    """(lines, subtotal, tax, total)."""
    result = amounts(invoice, supply)
    return result.lines, result.subtotal, result.tax, result.total


def invoice_total(invoice: Invoice) -> Decimal:
    return totals(invoice)[3]


def outstanding(
    invoices: Iterable[Invoice], total: Callable[[Invoice], Decimal] = invoice_total
) -> tuple[Decimal, int]:
    """Sum and count of invoices sent but not yet paid (drafts are not owed yet)."""
    sent = [i for i in invoices if i.invoice_status == "sent"]
    return sum((total(i) for i in sent), Decimal("0.00")), len(sent)


def paid_in_month(
    invoices: Iterable[Invoice], today: date, total: Callable[[Invoice], Decimal] = invoice_total
) -> tuple[Decimal, int]:
    """Sum and count of invoices paid in the same calendar month as `today`."""
    paid = [
        i
        for i in invoices
        if i.invoice_status == "paid"
        and i.paid_on is not None
        and (i.paid_on.year, i.paid_on.month) == (today.year, today.month)
    ]
    return sum((total(i) for i in paid), Decimal("0.00")), len(paid)
