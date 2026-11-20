"""F9 Business & Project Management: record kinds and response shapes.

Money is `Decimal` everywhere (never float) and is stored in `department_items.data`
as a decimal string, e.g. "1250.50".
"""

from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.depts.f9 import clock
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

ProjectStatus = Literal["lead", "active", "on_hold", "done"]
TaskColumn = Literal["todo", "doing", "done"]
InvoiceStatus = Literal["draft", "sent", "paid"]
COLUMNS: tuple[TaskColumn, ...] = ("todo", "doing", "done")


class Client(BaseModel):
    model_config = ConfigDict(extra="forbid")

    contact_name: Text
    email: Email | None = None
    phone: Phone | None = None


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
    tax_percent: Decimal = Field(default=Decimal(0), ge=0, le=28, max_digits=4, decimal_places=2)
    invoice_status: InvoiceStatus = "draft"
    # Set automatically (India date) when the invoice becomes "paid"; cleared otherwise.
    paid_on: date | None = None

    @model_validator(mode="after")
    def _paid_date(self) -> "Invoice":
        if self.invoice_status != "paid":
            self.paid_on = None
        elif self.paid_on is None:
            self.paid_on = clock.today()
        return self


KINDS: dict[str, type[BaseModel]] = {
    "client": Client,
    "project": Project,
    "task": Task,
    "invoice": Invoice,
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
