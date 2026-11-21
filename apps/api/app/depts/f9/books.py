"""Receivables, payments, DSO and GST-month numbers for F9 (pure; no I/O).

`Books` holds one user's already-validated records keyed by item id; the router loads
them. All money is Decimal rounded half-up to paise.
"""

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from app.depts.f9.gst import SupplyType, money, resolve_supply
from app.depts.f9.logic import Amounts, amounts
from app.depts.f9.schemas import BusinessProfile, Client, Invoice, Payment

ZERO = Decimal("0.00")
BUCKETS = ("current", "1-30", "31-60", "61-90", "90+")


def bucket(days_overdue: int) -> str:
    if days_overdue <= 0:
        return "current"
    if days_overdue <= 30:
        return "1-30"
    if days_overdue <= 60:
        return "31-60"
    if days_overdue <= 90:
        return "61-90"
    return "90+"


@dataclass(frozen=True)
class Receivable:
    invoice_id: int
    number: str
    client_id: int
    issued_on: date
    due_on: date
    total: Decimal  # in ₹
    settled: Decimal
    balance: Decimal
    days_overdue: int
    bucket: str


@dataclass
class Books:
    profile: BusinessProfile
    clients: dict[int, Client]
    invoices: dict[int, Invoice]
    payments: dict[int, list[Payment]] = field(default_factory=dict)  # by invoice id

    def supply(self, invoice: Invoice) -> SupplyType:
        client = self.clients.get(invoice.client_id)
        return resolve_supply(
            invoice.supply_type,
            client.country if client else "IN",
            client.state_code if client else None,
            self.profile.state_code,
        )

    def amounts(self, invoice: Invoice) -> Amounts:
        return amounts(invoice, self.supply(invoice))

    def total_inr(self, invoice: Invoice) -> Decimal:
        """Invoice total in rupees (foreign currency x the fx_rate locked on the invoice)."""
        total = self.amounts(invoice).total
        if invoice.currency != "INR" and invoice.fx_rate is not None:
            return money(total * invoice.fx_rate)
        return total

    def due_on(self, invoice: Invoice) -> date:
        if invoice.due_on is not None:
            return invoice.due_on
        client = self.clients.get(invoice.client_id)
        return invoice.issued_on + timedelta(days=client.payment_terms_days if client else 15)

    def settled(self, invoice_id: int) -> Decimal:
        """Σ(amount + tds_deducted): TDS the client withholds still settles the invoice."""
        return sum((p.amount + p.tds_deducted for p in self.payments.get(invoice_id, [])), ZERO)

    def balance(self, invoice_id: int) -> Decimal:
        invoice = self.invoices[invoice_id]
        if invoice.invoice_status == "paid":
            return ZERO  # marked paid by hand (or by the payment that settled it)
        return self.total_inr(invoice) - self.settled(invoice_id)

    def receivables(self, today: date) -> list[Receivable]:
        """Sent invoices that still have a balance, oldest due first."""
        rows = []
        for invoice_id, invoice in self.invoices.items():
            if invoice.invoice_status == "draft":
                continue
            balance = self.balance(invoice_id)
            if balance <= 0:
                continue
            due = self.due_on(invoice)
            days = max(0, (today - due).days)
            rows.append(
                Receivable(
                    invoice_id=invoice_id,
                    number=invoice.number,
                    client_id=invoice.client_id,
                    issued_on=invoice.issued_on,
                    due_on=due,
                    total=self.total_inr(invoice),
                    settled=self.settled(invoice_id),
                    balance=balance,
                    days_overdue=days,
                    bucket=bucket(days),
                )
            )
        return sorted(rows, key=lambda r: (r.due_on, r.invoice_id))

    def revenue(self, start: date, end: date) -> Decimal:
        """Σ ₹ totals of non-draft invoices issued in [start, end]."""
        return sum(
            (
                self.total_inr(i)
                for i in self.invoices.values()
                if i.invoice_status != "draft" and start <= i.issued_on <= end
            ),
            ZERO,
        )

    def collected(self, start: date, end: date) -> Decimal:
        """Payments (amount + TDS) received in [start, end], plus invoices marked paid by
        hand in that range that have no payment records."""
        total = ZERO
        for invoice_id, invoice in self.invoices.items():
            payments = self.payments.get(invoice_id, [])
            if payments:
                total += sum(
                    (p.amount + p.tds_deducted for p in payments if start <= p.received_on <= end),
                    ZERO,
                )
            elif invoice.paid_on is not None and start <= invoice.paid_on <= end:
                total += self.total_inr(invoice)
        return total

    def dso(self, today: date) -> Decimal | None:
        """Days sales outstanding = receivables today / revenue of the last 90 days x 90
        (one decimal); None without revenue."""
        revenue = self.revenue(today - timedelta(days=89), today)
        if revenue <= 0:
            return None
        receivable = sum((r.balance for r in self.receivables(today)), ZERO)
        return (receivable / revenue * 90).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)

    def settled_on(self, invoice_id: int) -> date | None:
        """The date an invoice was fully settled (last payment, or paid_on), else None."""
        invoice = self.invoices[invoice_id]
        payments = self.payments.get(invoice_id, [])
        if payments and self.total_inr(invoice) - self.settled(invoice_id) <= 0:
            return max(p.received_on for p in payments)
        if invoice.invoice_status == "paid":
            return invoice.paid_on or (max(p.received_on for p in payments) if payments else None)
        return None

    def average_delay(self, client_id: int) -> int:
        """Mean days paid after the due date over the client's settled invoices (floored at
        0, whole days rounded down)."""
        delays = []
        for invoice_id, invoice in self.invoices.items():
            if invoice.client_id != client_id or invoice.invoice_status == "draft":
                continue
            settled = self.settled_on(invoice_id)
            if settled is not None:
                delays.append((settled - self.due_on(invoice)).days)
        if not delays:
            return 0
        return max(0, sum(delays) // len(delays))
