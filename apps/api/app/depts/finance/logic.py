"""Exact calculators for learning about money (education only, never advice).

All arithmetic is Decimal at 100 significant digits; only the final figures are
rounded, half-up, to 2 decimal places (paise/cents). Formulas:

- SIP (annuity-due, monthly compounding): i = R / 12 / 100, n = 12 * years,
  FV = P * [((1 + i)^n - 1) / i] * (1 + i); with R = 0, FV = P * n.
- Lumpsum (yearly compounding): FV = P * (1 + R / 100)^years.
- Fixed deposit: m periods a year, A = P * (1 + R / (100 * m))^(m * years).
- EMI: r = R / 12 / 100, EMI = P * r * (1 + r)^n / ((1 + r)^n - 1); with R = 0,
  EMI = P / n. Total payment = unrounded EMI * n, rounded once.
- CAGR: (end / start)^(1 / years) - 1, as a percentage. A short period with big
  growth (e.g. 1 -> 1000 in 0.01 years = 1000^100) is rejected as too large.

"Returns" and "interest" are differences of the rounded figures, so the numbers
on screen always add up.
"""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation, localcontext

from app.depts.finance.schemas import (
    CagrIn,
    CagrOut,
    EmiIn,
    EmiOut,
    FdIn,
    FdOut,
    LumpsumIn,
    LumpsumOut,
    SipIn,
    SipOut,
)

PRECISION = 100
CENT = Decimal("0.01")
PERIODS_PER_YEAR = {"yearly": 1, "half_yearly": 2, "quarterly": 4, "monthly": 12}
DISCLAIMER = "Educational only, not investment advice."
MAX_PERCENT = Decimal(10) ** 15  # beyond this a percentage is meaningless (and may not fit)


class ResultTooLargeError(ValueError):
    """The exact result is too large to show meaningfully."""


def round_money(value: Decimal) -> Decimal:
    """Round half-up to 2 places (10.605 -> 10.61, where banker's rounding gives 10.60)."""
    with localcontext() as ctx:
        ctx.prec = PRECISION
        return value.quantize(CENT, rounding=ROUND_HALF_UP)


def sip(inp: SipIn) -> SipOut:
    with localcontext() as ctx:
        ctx.prec = PRECISION
        p = inp.monthly_investment
        n = inp.years * 12
        i = inp.annual_return_percent / Decimal(1200)
        fv = p * n if i == 0 else p * (((1 + i) ** n - 1) / i) * (1 + i)
        value = round_money(fv)
        invested = round_money(p * n)
    return SipOut(
        inputs=inp,
        months=n,
        future_value=value,
        total_invested=invested,
        estimated_returns=value - invested,
        formula="FV = P × [((1 + i)^n − 1) / i] × (1 + i), i = annual rate / 12, n = months",
    )


def lumpsum(inp: LumpsumIn) -> LumpsumOut:
    with localcontext() as ctx:
        ctx.prec = PRECISION
        rate = inp.annual_return_percent / Decimal(100)
        value = round_money(inp.principal * (1 + rate) ** inp.years)
    return LumpsumOut(
        inputs=inp,
        future_value=value,
        total_invested=round_money(inp.principal),
        estimated_returns=value - inp.principal,
        formula="FV = P × (1 + r)^years, compounded yearly",
    )


def fixed_deposit(inp: FdIn) -> FdOut:
    m = PERIODS_PER_YEAR[inp.compounding]
    with localcontext() as ctx:
        ctx.prec = PRECISION
        rate = inp.annual_rate_percent / Decimal(100 * m)
        value = round_money(inp.principal * (1 + rate) ** (m * inp.years))
    return FdOut(
        inputs=inp,
        maturity_value=value,
        total_invested=round_money(inp.principal),
        total_interest=value - inp.principal,
        formula=f"A = P × (1 + r / {m})^({m} × years), compounded {inp.compounding}",
    )


def emi(inp: EmiIn) -> EmiOut:
    p, n = inp.principal, inp.months
    with localcontext() as ctx:
        ctx.prec = PRECISION
        r = inp.annual_rate_percent / Decimal(1200)
        if r == 0:
            exact = p / n
        else:
            growth = (1 + r) ** n
            exact = p * r * growth / (growth - 1)
        payment = round_money(exact)
        total = round_money(exact * n)
    return EmiOut(
        inputs=inp,
        emi=payment,
        total_payment=total,
        total_interest=total - p,
        formula="EMI = P × r × (1 + r)^n / ((1 + r)^n − 1), r = annual rate / 12, n = months",
    )


def cagr(inp: CagrIn) -> CagrOut:
    with localcontext() as ctx:
        ctx.prec = PRECISION
        ratio = inp.end_value / inp.start_value
        growth = ratio ** (1 / inp.years) if ratio != 0 else Decimal(0)
        percent = (growth - 1) * 100
        if percent > MAX_PERCENT:
            raise ResultTooLargeError("Result too large: use a longer period")
        try:
            rate = round_money(percent)
        except InvalidOperation as error:  # defensive: quantize cannot fit the digits
            raise ResultTooLargeError("Result too large: use a longer period") from error
        absolute = round_money((ratio - 1) * 100)
    return CagrOut(
        inputs=inp,
        cagr_percent=rate,
        absolute_return_percent=absolute,
        formula="CAGR = (end / start)^(1 / years) − 1",
    )


def with_disclaimer(text: str) -> str:
    """Every explanation ends with the disclaimer, exactly once."""
    body = text.strip()
    if body.endswith(DISCLAIMER):
        body = body[: -len(DISCLAIMER)].rstrip()
    return f"{body}\n\n{DISCLAIMER}" if body else DISCLAIMER
