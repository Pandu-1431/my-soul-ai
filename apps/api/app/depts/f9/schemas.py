"""F9 Business & Project Management: record kinds and response shapes.

Money is `Decimal` everywhere (never float) and is stored in `department_items.data`
as a decimal string, e.g. "1250.50".
"""

from datetime import date
from decimal import Decimal
from typing import Annotated, Any, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

from app.depts.f9 import clock
from app.depts.f9.gst import SupplyType, check_gstin
from app.depts.kit import ItemOut

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
OptionalText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
Email = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"),
]
Phone = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=30, pattern=r"^[0-9+()\-\s]*$")
]
ItemId = Annotated[int, Field(ge=1)]
Money = Annotated[Decimal, Field(ge=0, max_digits=14, decimal_places=2)]
Gstin = Annotated[str, AfterValidator(check_gstin)]
StateCode = Annotated[str, StringConstraints(pattern=r"^\d{2}$")]
LongText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=5000)]

ProjectStatus = Literal["lead", "active", "on_hold", "done"]
TaskColumn = Literal["todo", "doing", "done"]
InvoiceStatus = Literal["draft", "sent", "paid"]
GstRate = Literal[0, 5, 12, 18, 28]
Currency = Literal["INR", "USD", "EUR", "GBP", "AUD", "CAD", "SGD", "AED"]
COLUMNS: tuple[TaskColumn, ...] = ("todo", "doing", "done")


class Client(BaseModel):
    model_config = ConfigDict(extra="forbid")

    contact_name: Text
    email: Email | None = None
    phone: Phone | None = None
    # GST fields (P1-2); optional so older clients still validate.
    gstin: Gstin | None = None
    state_code: StateCode | None = Field(default=None, description="Auto from the GSTIN")
    address: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ""
    pincode: Annotated[str, StringConstraints(pattern=r"^[1-9]\d{5}$")] | None = None
    payment_terms_days: int = Field(default=15, ge=0, le=365)
    tds_percent: Decimal = Field(default=Decimal(0), ge=0, le=30, max_digits=5, decimal_places=2)
    country: Annotated[str, StringConstraints(pattern=r"^[A-Z]{2}$")] = "IN"

    @model_validator(mode="after")
    def _state_from_gstin(self) -> "Client":
        _fill_state(self)
        return self


def _fill_state(model: Any) -> None:
    """state_code defaults to the GSTIN's first two digits and must agree with it."""
    if model.gstin is None:
        return
    if model.state_code is None or "state_code" not in model.model_fields_set:
        model.state_code = model.gstin[:2]
    elif model.state_code != model.gstin[:2]:
        raise ValueError("state_code must match the first two digits of the GSTIN")


class Project(BaseModel):
    model_config = ConfigDict(extra="forbid")

    client_id: ItemId
    status: ProjectStatus = "lead"
    budget: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2)


class Task(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project_id: ItemId
    column: TaskColumn = "todo"


class LineItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)
    ]
    quantity: Decimal = Field(gt=0, max_digits=12, decimal_places=3)
    rate: Decimal = Field(ge=0, max_digits=14, decimal_places=2)


class Invoice(BaseModel):
    model_config = ConfigDict(extra="forbid")

    client_id: ItemId
    number: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
    issued_on: date
    items: list[LineItem] = Field(default_factory=list, max_length=100)
    # Old single-rate tax; still read for invoices without gst_rate.
    tax_percent: Decimal = Field(default=Decimal(0), ge=0, le=28, max_digits=4, decimal_places=2)
    invoice_status: InvoiceStatus = "draft"
    # Set automatically (India date) when the invoice becomes "paid"; cleared otherwise.
    paid_on: date | None = None
    # GST (P1-2). gst_rate set = a GST tax invoice (CGST/SGST or IGST split).
    gst_rate: GstRate | None = None
    supply_type: SupplyType | None = Field(
        default=None, description="null = automatic from supplier vs client state"
    )
    sac: Annotated[str, StringConstraints(pattern=r"^\d{4,8}$")] = "998314"
    due_on: date | None = Field(default=None, description="null = issued_on + client terms")
    currency: Currency = "INR"
    fx_rate: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=4)

    @model_validator(mode="after")
    def _paid_date(self) -> "Invoice":
        if self.invoice_status != "paid":
            self.paid_on = None
        elif self.paid_on is None:
            self.paid_on = clock.today()
        if self.gst_rate is not None and len(self.number) > 16:
            raise ValueError("A GST invoice number may have at most 16 characters (Rule 46)")
        if self.currency != "INR" and self.fx_rate is None:
            raise ValueError("fx_rate (₹ per unit) is required for a foreign-currency invoice")
        if self.due_on is not None and self.due_on < self.issued_on:
            raise ValueError("due_on cannot be before issued_on")
        return self


# P1-1 Sales pipeline & proposals

Service = Literal["web", "app", "ai_agent", "marketing", "maintenance", "other"]
Stage = Literal["lead", "qualified", "proposal", "negotiation", "won", "lost"]
STAGES: tuple[Stage, ...] = ("lead", "qualified", "proposal", "negotiation", "won", "lost")


class Bant(BaseModel):
    model_config = ConfigDict(extra="forbid")

    budget: bool = False
    authority: bool = False
    need: bool = False
    timeline: bool = False


class Deal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    client_id: ItemId
    service: Service = "other"
    value: Money = Decimal(0)
    stage: Stage = "lead"
    probability: int | None = Field(default=None, ge=0, le=100, description="null = stage default")
    expected_close: date | None = None
    next_action: OptionalText = ""
    next_action_on: date | None = None
    source: OptionalText = ""
    lost_reason: OptionalText | None = None
    bant: Bant = Field(default_factory=Bant)
    project_id: int | None = Field(default=None, description="Set when the deal is won")


class Milestone(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Text
    percent: int = Field(ge=1, le=100)
    due: date | None = None


class Proposal(BaseModel):
    """The scope (Markdown) lives in the item's body."""

    model_config = ConfigDict(extra="forbid")

    deal_id: ItemId
    milestones: list[Milestone] = Field(default_factory=list, max_length=20)
    pricing: Literal["fixed", "tm", "retainer"] = "fixed"
    payment_terms_days: int = Field(default=15, ge=0, le=365)
    valid_until: date | None = None
    version: int = Field(default=1, ge=1, le=999)

    @model_validator(mode="after")
    def _milestones_total(self) -> "Proposal":
        total = sum(m.percent for m in self.milestones)
        if self.milestones and total != 100:
            raise ValueError(f"Milestone percentages must add up to 100 (now {total})")
        return self


# P1-2 payments and the business profile


class Payment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    invoice_id: ItemId
    received_on: date
    amount: Money = Decimal(0)
    tds_deducted: Money = Decimal(0)
    mode: Literal["neft", "upi", "cheque", "swift", "cash", "other"] = "neft"
    ref: OptionalText = ""

    @model_validator(mode="after")
    def _something_settled(self) -> "Payment":
        if self.amount + self.tds_deducted <= 0:
            raise ValueError("amount + tds_deducted must be more than 0")
        return self


class BusinessProfile(BaseModel):
    """Single settings record for F9 (supplier details + compliance toggles)."""

    model_config = ConfigDict(extra="forbid")

    legal_name: OptionalText = ""
    gstin: Gstin | None = None
    state_code: StateCode = "37"  # Andhra Pradesh
    address: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ""
    lut_arn: OptionalText | None = None
    bank_name: OptionalText = ""
    bank_account: Annotated[str, StringConstraints(pattern=r"^\d{6,18}$")] | None = None
    bank_ifsc: Annotated[str, StringConstraints(pattern=r"^[A-Z]{4}0[A-Z0-9]{6}$")] | None = None
    invoice_prefix: Annotated[str, StringConstraints(pattern=r"^[A-Z0-9]{1,5}$")] = "F9"
    gst_scheme: Literal["monthly", "qrmp"] = "monthly"
    has_employees_pf: bool = False
    tds_deductor: bool = False
    advance_tax: bool = True
    professional_tax: bool = False
    monthly_revenue_target: Money | None = None

    @model_validator(mode="after")
    def _state_from_gstin(self) -> "BusinessProfile":
        _fill_state(self)
        return self


# P1-3 Compliance

Obligation = Literal[
    "gstr1", "gstr3b", "tds_deposit", "tds_return", "advance_tax", "pf_esi", "ptax", "gstr9"
]
Period = Annotated[str, StringConstraints(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")]


class Filing(BaseModel):
    model_config = ConfigDict(extra="forbid")

    obligation: Obligation
    period: Period
    filed_on: date
    reference: OptionalText = ""


# P1-4 Expenses & cash

Frequency = Literal["once", "weekly", "monthly", "quarterly", "yearly"]


class Expense(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: Literal["salary", "rent", "software", "freelancer", "tax", "other"] = "other"
    amount: Annotated[Decimal, Field(gt=0, max_digits=14, decimal_places=2)]
    frequency: Frequency = "monthly"
    next_on: date
    vendor: OptionalText = ""
    gst_input: Money = Decimal(0)


class CashBalance(BaseModel):
    model_config = ConfigDict(extra="forbid")

    as_of: date
    amount: Decimal = Field(max_digits=14, decimal_places=2)


# P1-5 Weekly review


class Kpis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    revenue_invoiced: Decimal
    collected: Decimal
    weighted_pipeline: Decimal
    receivables: Decimal
    overdue_amount: Decimal
    dso: Decimal | None
    utilisation: Decimal | None = Field(description="null until timesheets exist (P2)")
    active_projects: int
    red_projects: int | None = Field(description="null until project RAG exists (P2)")


class WeeklyReview(BaseModel):
    model_config = ConfigDict(extra="forbid")

    week_start: date
    wins: LongText = ""
    misses: LongText = ""
    priorities: list[OptionalText] = Field(default_factory=list, max_length=3)
    kpis: Kpis | None = None

    @model_validator(mode="after")
    def _monday(self) -> "WeeklyReview":
        if self.week_start.weekday() != 0:
            raise ValueError("week_start must be a Monday")
        return self


KINDS: dict[str, type[BaseModel]] = {
    "client": Client,
    "project": Project,
    "task": Task,
    "invoice": Invoice,
    "deal": Deal,
    "proposal": Proposal,
    "payment": Payment,
    "business_profile": BusinessProfile,
    "filing": Filing,
    "expense": Expense,
    "cash_balance": CashBalance,
    "weekly_review": WeeklyReview,
}


class F9LineTotal(BaseModel):
    description: str
    quantity: Decimal
    rate: Decimal
    amount: Decimal


class F9InvoiceTotals(BaseModel):
    invoice_id: int
    number: str
    invoice_status: InvoiceStatus
    lines: list[F9LineTotal]
    subtotal: Decimal
    tax_percent: Decimal
    tax: Decimal
    total: Decimal
    gst_rate: int | None = None
    supply_type: SupplyType | None = None
    cgst: Decimal = Decimal("0.00")
    sgst: Decimal = Decimal("0.00")
    igst: Decimal = Decimal("0.00")
    currency: str = "INR"
    due_on: date | None = None
    settled: Decimal = Field(default=Decimal("0.00"), description="Payments + TDS deducted")
    balance: Decimal = Decimal("0.00")


class F9Board(BaseModel):
    project: ItemOut
    client: ItemOut | None
    todo: list[ItemOut]
    doing: list[ItemOut]
    done: list[ItemOut]


class F9Summary(BaseModel):
    active_projects: int
    outstanding: Decimal = Field(description="Totals of invoices sent but not yet paid")
    outstanding_invoices: int
    paid_this_month: Decimal = Field(description="Totals of invoices paid this month (India)")
    paid_invoices_this_month: int
    month: str = Field(description="The India-time month used, e.g. 2026-11")


# Responses for the P1 endpoints


class F9StageTotal(BaseModel):
    stage: Stage
    count: int
    value: Decimal
    weighted: Decimal


class F9StaleDeal(BaseModel):
    deal_id: int
    title: str
    stage: Stage
    value: Decimal
    next_action: str
    next_action_on: date | None
    reason: str


class F9Pipeline(BaseModel):
    stages: list[F9StageTotal]
    open_value: Decimal
    weighted_total: Decimal = Field(description="Estimate: Σ value x probability, open deals")
    stale: list[F9StaleDeal]
    win_rate: Decimal | None = Field(description="won / (won + lost), last 180 days")
    won: int
    lost: int
    as_of: date


class F9Draft(BaseModel):
    text: str
    ai_connected: bool
    notice: str | None = None


class F9ReminderDraft(F9Draft):
    bucket: str
    tone: Literal["gentle", "firm", "msme_notice"]
    days_overdue: int
    balance: Decimal


class F9DealWon(BaseModel):
    deal: ItemOut
    project: ItemOut


class F9PaymentIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    received_on: date
    amount: Money = Decimal(0)
    tds_deducted: Money = Decimal(0)
    mode: Literal["neft", "upi", "cheque", "swift", "cash", "other"] = "neft"
    ref: OptionalText = ""


class F9PaymentRecorded(BaseModel):
    payment: ItemOut
    invoice: ItemOut
    balance: Decimal
    paid: bool


class F9ReceivableRow(BaseModel):
    invoice_id: int
    number: str
    client_id: int
    client_name: str
    issued_on: date
    due_on: date
    total: Decimal
    settled: Decimal
    balance: Decimal
    days_overdue: int
    bucket: str


class F9Bucket(BaseModel):
    bucket: str
    count: int
    amount: Decimal


class F9ClientBalance(BaseModel):
    client_id: int
    client_name: str
    balance: Decimal
    invoices: int
    oldest_days_overdue: int


class F9Receivables(BaseModel):
    as_of: date
    total: Decimal
    overdue: Decimal
    buckets: list[F9Bucket]
    clients: list[F9ClientBalance]
    invoices: list[F9ReceivableRow]
    dso: Decimal | None = Field(description="Receivables / last-90-days revenue x 90")


class F9GstMonth(BaseModel):
    month: str
    invoices: int
    taxable: Decimal = Field(description="Taxable value of intra + inter-state supplies")
    cgst: Decimal
    sgst: Decimal
    igst: Decimal
    zero_rated: Decimal = Field(description="Exports under LUT (taxable value)")
    total_tax: Decimal
    old_style_invoices: int = Field(description="Invoices with only tax_percent (no GST split)")
    notice: str


class F9Party(BaseModel):
    name: str
    gstin: str | None
    state_code: str | None
    state: str | None
    address: str


class F9PrintedInvoice(BaseModel):
    number: str
    issued_on: date
    due_on: date
    supplier: F9Party
    recipient: F9Party
    place_of_supply: str
    supply_type: SupplyType | None
    sac: str
    reverse_charge: bool
    lines: list[F9LineTotal]
    taxable: Decimal
    gst_rate: int | None
    cgst: Decimal
    sgst: Decimal
    igst: Decimal
    tax: Decimal
    total: Decimal
    currency: str
    fx_rate: Decimal | None
    total_inr: Decimal
    amount_in_words: str
    lut_note: str | None
    bank: str | None
    notice: str


class F9ComplianceRow(BaseModel):
    obligation: Obligation
    label: str
    period: str
    due_on: date
    status: Literal["filed", "overdue", "due_soon", "upcoming"]
    days_left: int
    percent: int | None
    note: str | None
    portal: str
    filing_id: int | None
    filed_on: date | None
    reference: str | None


class F9Compliance(BaseModel):
    as_of: date
    rules_verified_on: date
    rows: list[F9ComplianceRow]
    notice: str


class F9CashWeek(BaseModel):
    week_start: date
    opening: Decimal
    receipts: Decimal
    payments: Decimal
    closing: Decimal


class F9Cashflow(BaseModel):
    as_of: date
    opening_balance: Decimal
    balance_as_of: date | None = Field(description="Date of the latest cash balance, if any")
    weeks: list[F9CashWeek]
    runway_weeks: int | None = Field(description="First week closing below zero; null = 13+")
    monthly_burn: Decimal
    included_deals: bool
    excluded_old_receivables: Decimal = Field(description="Overdue > 90 days, left out")


class F9Scorecard(BaseModel):
    week_start: date
    week_end: date
    kpis: Kpis
    red: list[str]
    notes: list[str]


class F9ReviewDraftIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    week_start: date | None = None
    notes: LongText = ""


class F9ReviewDraft(BaseModel):
    wins: list[str]
    misses: list[str]
    priorities: list[str]
    ai_connected: bool
    notice: str | None = None
    scorecard: F9Scorecard


class F9ReviewIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    week_start: date
    wins: LongText = ""
    misses: LongText = ""
    priorities: list[OptionalText] = Field(default_factory=list, max_length=3)


class F9LessonIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lesson: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class F9LessonProposed(BaseModel):
    approval_id: int
    status: str


class F9NextNumber(BaseModel):
    number: str
    fy: str
