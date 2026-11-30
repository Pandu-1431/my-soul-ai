"""Record kinds and calculator inputs/outputs for the finance department.

Money amounts are Decimals with at most 2 decimal places; rates are percentages
with at most 4 decimal places. Decimals are returned as JSON strings so no
precision is lost on the way to the screen.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

MAX_AMOUNT = Decimal("1000000000000")  # 1 lakh crore: far above any personal calculation

Money = Annotated[Decimal, Field(gt=0, le=MAX_AMOUNT, max_digits=15, decimal_places=2)]
NonNegativeMoney = Annotated[Decimal, Field(ge=0, le=MAX_AMOUNT, max_digits=15, decimal_places=2)]
Rate = Annotated[Decimal, Field(ge=0, le=100, max_digits=8, decimal_places=4)]
WholeYears = Annotated[int, Field(ge=1, le=100)]
Text = Annotated[str, StringConstraints(strip_whitespace=True, max_length=5000)]
Compounding = Literal["yearly", "half_yearly", "quarterly", "monthly"]


Units = Annotated[Decimal, Field(gt=0, le=MAX_AMOUNT, max_digits=17, decimal_places=4)]
Symbol = Annotated[
    str,
    BeforeValidator(lambda v: v.strip().upper() if isinstance(v, str) else v),
    StringConstraints(min_length=1, max_length=20, pattern=r"^[A-Z0-9][A-Z0-9.&_-]*$"),
]
SchemeCode = Annotated[int, Field(ge=1, le=99_999_999)]
Isin = Annotated[
    str,
    BeforeValidator(lambda v: v.strip().upper() if isinstance(v, str) else v),
    StringConstraints(pattern=r"^IN[A-Z0-9]{10}$"),
]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
Score = Annotated[int, Field(ge=1, le=5)]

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
    scheme_code: SchemeCode | None = None  # an AMFI mutual-fund code instead of an NSE symbol
    isin: Isin | None = None


class Note(BaseModel):
    """A learning note; the note text itself lives in the item body."""

    model_config = ConfigDict(extra="forbid")

    topic: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


AssetType = Literal["equity", "mf", "etf", "gold", "fd", "other"]
Side = Literal["buy", "sell", "dividend", "charge"]


class Txn(BaseModel):
    """One ledger line. Equity/ETF use an NSE symbol; mutual funds an AMFI scheme code;
    gold, FD and other use `symbol` as the owner's own label (priced by a manual price item).
    For a dividend or charge, the amount is units x price (e.g. units 1, price = amount)."""

    model_config = ConfigDict(extra="forbid")

    asset_type: AssetType
    symbol: Symbol | None = None
    scheme_code: SchemeCode | None = None
    isin: Isin | None = None
    side: Side
    units: Units
    price: Money
    charges: NonNegativeMoney = Decimal(0)
    trade_date: date
    account: ShortText = ""

    @model_validator(mode="after")
    def _identifier(self) -> "Txn":
        if self.asset_type == "mf" and self.scheme_code is None:
            raise ValueError("a mutual fund needs its AMFI scheme_code")
        if self.asset_type != "mf" and not self.symbol:
            raise ValueError("symbol is required (NSE symbol or your own label)")
        return self

    def key(self) -> str:
        if self.asset_type == "mf":
            return f"AMFI:{self.scheme_code}"
        if self.asset_type in ("equity", "etf"):
            return f"NSE:{self.symbol}"
        return f"MANUAL:{self.symbol}"


class PePoint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    as_of: date
    pe: Decimal


class Price(BaseModel):
    """An end-of-day close for one key ("NSE:INFY", "AMFI:120503", "IDX:Nifty 50",
    "MANUAL:<label>"). One item per key; refresh upserts it. Owners may add manual ones."""

    model_config = ConfigDict(extra="forbid")

    key: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True, pattern=r"^(NSE|AMFI|BSE|IDX|MANUAL):[A-Za-z0-9 .&_-]{1,60}$"
        ),
    ]
    close: Annotated[Decimal, Field(gt=0, le=MAX_AMOUNT, max_digits=20, decimal_places=4)]
    as_of: date
    source: Literal["amfi", "nse", "bse", "manual"] = "manual"
    fetched_at: datetime | None = None
    pe: Decimal | None = None
    pb: Decimal | None = None
    div_yield: Decimal | None = None
    pe_history: Annotated[list[PePoint], Field(max_length=600)] = Field(default_factory=list)


Confidence = Annotated[int, Field(ge=50, le=99)]


class Decision(BaseModel):
    """A decision-journal entry. The review date is the item's `due_at`."""

    model_config = ConfigDict(extra="forbid")

    asset_ref: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
    ]
    decision: Literal["buy", "sell", "hold", "skip", "fund_venture", "stop_venture"]
    amount: Money | None = None
    thesis: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)]
    base_rate: Text = ""
    pre_mortem: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)
    ]
    confidence_pct: Confidence
    prediction: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)
    ]
    emotion: Literal["calm", "fomo", "fear", "greed", "bored"]
    # Filled in on review
    outcome_true: bool | None = None
    process_score: Score | None = None
    outcome_score: Score | None = None
    lesson: Text = ""


VentureType = Literal["ai_agent", "app", "startup", "ngo", "school"]


class Venture(BaseModel):
    model_config = ConfigDict(extra="forbid")

    vtype: VentureType
    stage: Literal["idea", "validating", "mvp", "traction", "scale", "stopped"] = "idea"
    problem: Text = ""
    customer: Text = ""
    uvp: Text = ""
    riskiest_assumption: Text = ""
    capital_cap: Money
    kill_criteria: Text = ""
    legal_form: (
        Literal["none", "proprietorship", "llp", "pvt_ltd", "section8", "trust", "society"] | None
    ) = None


class VentureModelIn(BaseModel):
    """Unit-economics and runway inputs (also the stateless /venture/calc body)."""

    model_config = ConfigDict(extra="forbid")

    price: Money
    variable_cost: NonNegativeMoney
    fixed_cost_month: NonNegativeMoney
    cac: NonNegativeMoney
    monthly_churn_pct: Rate
    cash: NonNegativeMoney
    revenue_month: NonNegativeMoney
    cost_month: NonNegativeMoney


class VentureModel(VentureModelIn):
    venture_id: Annotated[int, Field(ge=1)]


class Experiment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    venture_id: Annotated[int, Field(ge=1)]
    hypothesis: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
    ]
    metric: ShortText
    target: Annotated[Decimal, Field(max_digits=20, decimal_places=4)]
    cost: NonNegativeMoney = Decimal(0)
    result: Annotated[Decimal, Field(max_digits=20, decimal_places=4)] | None = None
    decision: Literal["keep", "pivot", "kill"] | None = None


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


# Portfolio (P1-1)


class Holding(BaseModel):
    key: str
    asset_type: str
    label: str
    units: Decimal
    avg_cost: Decimal
    cost: Decimal
    last_price: Decimal | None
    price_as_of: date | None
    price_source: str | None
    market_value: Decimal | None
    unrealised: Decimal | None
    weight_percent: Decimal | None


class PortfolioTotals(BaseModel):
    cost: Decimal
    priced_cost: Decimal
    market_value: Decimal
    unrealised: Decimal
    realised: Decimal
    dividends: Decimal
    charges: Decimal


class PortfolioOut(BaseModel):
    holdings: list[Holding]
    totals: PortfolioTotals
    xirr_percent: Decimal | None
    xirr_note: str
    prices_as_of: date | None
    stale_days: int | None
    unpriced: list[str]
    formulas: dict[str, str]
    disclaimer: str


class RealisedLot(BaseModel):
    key: str
    label: str
    buy_date: date
    sell_date: date
    units: Decimal
    cost: Decimal
    proceeds: Decimal
    gain: Decimal
    held_days: int
    term: Literal["short", "long"] | None  # equity-style 12-month rule; None for other assets


class RealisedOut(BaseModel):
    fy: str
    start: date
    end: date
    lots: list[RealisedLot]
    short_term_gain: Decimal
    long_term_gain: Decimal
    other_gain: Decimal
    dividends: Decimal
    note: str


class CashFlowIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    on: date
    amount: Annotated[Decimal, Field(ge=-MAX_AMOUNT, le=MAX_AMOUNT, decimal_places=2)]


class XirrIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    flows: Annotated[list[CashFlowIn], Field(min_length=2, max_length=2000)]


class XirrOut(BaseModel):
    inputs: XirrIn
    xirr_percent: Decimal
    formula: str


class RefreshOut(BaseModel):
    refreshed: bool
    message: str
    updated: list[str]
    missing: list[str]
    as_of: dict[str, date]  # source -> trading day used


# Decisions (P1-2)


class ReviewIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    outcome_true: bool
    process_score: Score
    outcome_score: Score
    lesson: Text = ""


class CalibrationBucket(BaseModel):
    band: str
    n: int
    hit_rate_percent: Decimal | None
    mean_confidence_percent: Decimal | None


class CalibrationOut(BaseModel):
    n: int
    brier: Decimal | None
    buckets: list[CalibrationBucket]
    grid: dict[str, int]  # earned, lucky, unlucky, deserved
    formula: str


class DevilIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    thesis: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)]


class DevilAi(BaseModel):
    counter_arguments: Annotated[
        list[Annotated[str, StringConstraints(max_length=1000)]], Field(max_length=5)
    ]
    base_rate_questions: Annotated[
        list[Annotated[str, StringConstraints(max_length=1000)]], Field(max_length=5)
    ]


class DevilOut(BaseModel):
    counter_arguments: list[str]
    base_rate_questions: list[str]
    connected: bool
    disclaimer: str


class ApprovalRef(BaseModel):
    approval_id: int
    status: str


# Ventures (P1-3)


class VentureCalcOut(BaseModel):
    inputs: VentureModelIn
    contribution_margin: Decimal
    contribution_margin_percent: Decimal
    break_even_units: int | None
    ltv: Decimal | None
    ltv_to_cac: Decimal | None
    cac_payback_months: Decimal | None
    net_burn: Decimal
    runway_months: Decimal | None
    default_alive: bool
    notes: list[str]
    formulas: dict[str, str]


class VentureSummary(BaseModel):
    venture_id: int
    title: str
    venture: Venture
    model_item_id: int | None
    model: VentureCalcOut | None
    experiments: list[dict[str, object]]
    spend: Decimal
    capital_used_percent: Decimal
    spend_note: str


class CritiqueItem(BaseModel):
    assumption: Annotated[str, StringConstraints(max_length=1000)]
    cheapest_test: Annotated[str, StringConstraints(max_length=1000)]


class CritiqueAi(BaseModel):
    items: Annotated[list[CritiqueItem], Field(min_length=1, max_length=6)]


class CritiqueOut(BaseModel):
    items: list[CritiqueItem]
    connected: bool


# Market context (P1-4)


class MarketOut(BaseModel):
    index: str
    available: bool
    close: Decimal | None
    as_of: date | None
    pe: Decimal | None
    pb: Decimal | None
    div_yield: Decimal | None
    earnings_yield_percent: Decimal | None
    gsec_yield_percent: Decimal | None
    yield_gap: Decimal | None
    pe_percentile: Decimal | None
    history_n: int
    caption: str
    formulas: dict[str, str]
