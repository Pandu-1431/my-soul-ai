"""Record kinds and calculator inputs/outputs for the finance department.

Money amounts are Decimals with at most 2 decimal places; rates are percentages
with at most 4 decimal places. Decimals are returned as JSON strings so no
precision is lost on the way to the screen.
"""

from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints

MAX_AMOUNT = Decimal("1000000000000")  # 1 lakh crore: far above any personal calculation

Money = Annotated[Decimal, Field(gt=0, le=MAX_AMOUNT, max_digits=15, decimal_places=2)]
NonNegativeMoney = Annotated[Decimal, Field(ge=0, le=MAX_AMOUNT, max_digits=15, decimal_places=2)]
Rate = Annotated[Decimal, Field(ge=0, le=100, max_digits=8, decimal_places=4)]
WholeYears = Annotated[int, Field(ge=1, le=100)]
Text = Annotated[str, StringConstraints(strip_whitespace=True, max_length=5000)]
Compounding = Literal["yearly", "half_yearly", "quarterly", "monthly"]


# Record kinds (stored in department_items.data)


class Watch(BaseModel):
    """A company or fund the owner is studying. No live prices: they need paid APIs."""

    model_config = ConfigDict(extra="forbid")

    # Normalised before the pattern check (pydantic checks the pattern on the raw input).
    symbol: Annotated[
        str,
        BeforeValidator(lambda v: v.strip().upper() if isinstance(v, str) else v),
        StringConstraints(min_length=1, max_length=20, pattern=r"^[A-Z0-9][A-Z0-9.&_-]*$"),
    ]
    name: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)] = ""
    thesis: Text = ""
    risks: Text = ""


class Note(BaseModel):
    """A learning note; the note text itself lives in the item body."""

    model_config = ConfigDict(extra="forbid")

    topic: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


# Calculators


class _In(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SipIn(_In):
    monthly_investment: Money
    annual_return_percent: Rate
    years: WholeYears


class LumpsumIn(_In):
    principal: Money
    annual_return_percent: Rate
    years: WholeYears


class FdIn(_In):
    principal: Money
    annual_rate_percent: Rate
    years: WholeYears
    compounding: Compounding = "quarterly"


class EmiIn(_In):
    principal: Money
    annual_rate_percent: Rate
    months: Annotated[int, Field(ge=1, le=600)]


class CagrIn(_In):
    start_value: Money
    end_value: NonNegativeMoney
    years: Annotated[Decimal, Field(gt=0, le=100, max_digits=7, decimal_places=4)]


class SipOut(BaseModel):
    inputs: SipIn
    months: int
    future_value: Decimal
    total_invested: Decimal
    estimated_returns: Decimal
    formula: str


class LumpsumOut(BaseModel):
    inputs: LumpsumIn
    future_value: Decimal
    total_invested: Decimal
    estimated_returns: Decimal
    formula: str


class FdOut(BaseModel):
    inputs: FdIn
    maturity_value: Decimal
    total_invested: Decimal
    total_interest: Decimal
    formula: str


class EmiOut(BaseModel):
    inputs: EmiIn
    emi: Decimal
    total_payment: Decimal
    total_interest: Decimal
    formula: str


class CagrOut(BaseModel):
    inputs: CagrIn
    cagr_percent: Decimal
    absolute_return_percent: Decimal
    formula: str


# Explain


class ExplainIn(_In):
    topic: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]


class ExplainOut(BaseModel):
    text: str
    connected: bool  # False: mock provider or AI unavailable
