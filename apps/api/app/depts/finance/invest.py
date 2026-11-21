"""Portfolio maths, decision calibration and market context (education only, never advice).

Everything is derived at request time from the owner's own records:

- Holdings use FIFO lots (the order Indian tax rules assume for demat): each buy is a
  lot costing units x price + charges; a sell consumes the oldest lots first.
  avg_cost = remaining lot cost / remaining units.
- market_value = units x close; unrealised = market_value - cost; weight% = mv / total mv x 100.
- XIRR: the r with sum(CF_k / (1 + r)^((d_k - d_0) / 365)) = 0; buys and charges are
  negative, sells and dividends positive, today's market value is the final flow.
  Newton-Raphson from 0.1 (100 iterations, tolerance 1e-10), then bisection on
  [-0.9999, 100].
- Brier score = mean((p - o)^2), p = confidence / 100, o = 1 if the prediction came true.
- Earnings yield = 100 / PE; P/E percentile = (stored readings <= today's) / readings x 100.
"""

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, localcontext

from app.depts.finance.logic import DISCLAIMER, PRECISION, round_money
from app.depts.finance.schemas import (
    CalibrationBucket,
    CalibrationOut,
    Decision,
    Holding,
    MarketOut,
    PortfolioOut,
    PortfolioTotals,
    Price,
    RealisedLot,
    RealisedOut,
    Txn,
)

XIRR_FORMULA = "Σ CF_k / (1 + r)^((d_k − d_0) / 365) = 0, solved for r"
BRIER_FORMULA = "Brier = mean((p − o)²), p = confidence / 100, o = 1 if the prediction came true"
EQUITY_LIKE = ("equity", "etf", "mf")


class XirrError(ValueError):
    """No XIRR exists for these flows; the message is safe to show."""


class OversellError(ValueError):
    """A sell is larger than the units held at that date."""


def _q(value: Decimal, places: str = "0.01") -> Decimal:
    with localcontext() as ctx:
        ctx.prec = PRECISION
        return value.quantize(Decimal(places), rounding=ROUND_HALF_UP)


# XIRR


def _npv(rate: float, flows: Sequence[tuple[float, float]]) -> float:
    total = 0.0
    for years, amount in flows:
        try:
            total += amount / float((1 + rate) ** years)
        except OverflowError:
            return math.copysign(math.inf, amount)
    return total


def _npv_slope(rate: float, flows: Sequence[tuple[float, float]]) -> float:
    return float(sum(-years * amount / float((1 + rate) ** (years + 1)) for years, amount in flows))


def xirr(cash_flows: Iterable[tuple[date, Decimal]]) -> float:
    """The annual rate as a fraction (0.1 = 10%). Raises XirrError when none exists."""
    ordered = sorted((d, a) for d, a in cash_flows if a != 0)
    if not any(a > 0 for _, a in ordered) or not any(a < 0 for _, a in ordered):
        raise XirrError("XIRR needs at least one negative and one positive cash flow")
    start = ordered[0][0]
    flows = [((d - start).days / 365, float(a)) for d, a in ordered]
    if all(years == 0 for years, _ in flows):
        raise XirrError("XIRR needs cash flows on at least two different dates")

    rate = 0.1
    for _ in range(100):
        try:
            value, slope = _npv(rate, flows), _npv_slope(rate, flows)
        except (OverflowError, ZeroDivisionError):
            break
        if slope == 0 or not math.isfinite(value) or not math.isfinite(slope):
            break
        step = value / slope
        nxt = rate - step
        if nxt <= -1 or not math.isfinite(nxt):
            break
        if abs(nxt - rate) < 1e-10:
            if abs(_npv(nxt, flows)) < 1e-6 * max(abs(a) for _, a in flows):
                return nxt
            break
        rate = nxt

    low, high = -0.9999, 100.0
    f_low, f_high = _npv(low, flows), _npv(high, flows)
    if f_low == 0:
        return low
    if math.copysign(1, f_low) == math.copysign(1, f_high):
        raise XirrError("No XIRR between −99.99% and 10,000% for these flows")
    for _ in range(300):
        mid = (low + high) / 2
        f_mid = _npv(mid, flows)
        if abs(high - low) < 1e-12 or f_mid == 0:
            return mid
        if math.copysign(1, f_mid) == math.copysign(1, f_low):
            low, f_low = mid, f_mid
        else:
            high = mid
    return (low + high) / 2


def xirr_percent(cash_flows: Iterable[tuple[date, Decimal]]) -> Decimal:
    return _q(Decimal(repr(xirr(cash_flows) * 100)))


# FIFO ledger


@dataclass
class _Lot:
    buy_date: date
    units: Decimal
    cost: Decimal  # remaining cost of the remaining units (incl. buy charges)


@dataclass
class _Position:
    key: str
    asset_type: str
    label: str
    lots: list[_Lot] = field(default_factory=list)
    flows: list[tuple[date, Decimal]] = field(default_factory=list)
    realised: list[RealisedLot] = field(default_factory=list)
    dividends: list[tuple[date, Decimal]] = field(default_factory=list)
    charges: Decimal = Decimal(0)

    @property
    def units(self) -> Decimal:
        return sum((lot.units for lot in self.lots), Decimal(0))

    @property
    def cost(self) -> Decimal:
        return sum((lot.cost for lot in self.lots), Decimal(0))


def _label(txn: Txn) -> str:
    return f"AMFI {txn.scheme_code}" if txn.asset_type == "mf" else str(txn.symbol)


def _is_long_term(asset_type: str, bought: date, sold: date) -> bool | None:
    if asset_type not in EQUITY_LIKE:
        return None
    try:
        anniversary = bought.replace(year=bought.year + 1)
    except ValueError:  # 29 Feb
        anniversary = bought.replace(year=bought.year + 1, day=28)
    return sold > anniversary


def run_ledger(txns: Iterable[tuple[int, Txn]]) -> dict[str, _Position]:
    """Replay transactions in (trade_date, id) order. Raises OversellError."""
    positions: dict[str, _Position] = {}
    with localcontext() as ctx:
        ctx.prec = PRECISION
        for _, txn in sorted(txns, key=lambda pair: (pair[1].trade_date, pair[0])):
            key = txn.key()
            pos = positions.setdefault(key, _Position(key, txn.asset_type, _label(txn)))
            gross = txn.units * txn.price
            if txn.side == "buy":
                pos.lots.append(_Lot(txn.trade_date, txn.units, gross + txn.charges))
                pos.flows.append((txn.trade_date, -(gross + txn.charges)))
            elif txn.side == "dividend":
                pos.dividends.append((txn.trade_date, gross - txn.charges))
                pos.flows.append((txn.trade_date, gross - txn.charges))
            elif txn.side == "charge":
                pos.charges += gross + txn.charges
                pos.flows.append((txn.trade_date, -(gross + txn.charges)))
            else:  # sell
                if txn.units > pos.units:
                    raise OversellError(
                        f"Sell of {txn.units} units of {key} on {txn.trade_date.isoformat()} "
                        f"is more than the {pos.units} units held then"
                    )
                proceeds = gross - txn.charges
                pos.flows.append((txn.trade_date, proceeds))
                remaining = txn.units
                while remaining > 0:
                    lot = pos.lots[0]
                    take = min(remaining, lot.units)
                    lot_cost = lot.cost if take == lot.units else lot.cost * take / lot.units
                    share = proceeds * take / txn.units
                    term = _is_long_term(pos.asset_type, lot.buy_date, txn.trade_date)
                    pos.realised.append(
                        RealisedLot(
                            key=key,
                            label=pos.label,
                            buy_date=lot.buy_date,
                            sell_date=txn.trade_date,
                            units=take,
                            cost=lot_cost,
                            proceeds=share,
                            gain=share - lot_cost,
                            held_days=(txn.trade_date - lot.buy_date).days,
                            term=None if term is None else ("long" if term else "short"),
                        )
                    )
                    lot.units -= take
                    lot.cost -= lot_cost
                    remaining -= take
                    if lot.units == 0:
                        pos.lots.pop(0)
    return positions


def portfolio(
    txns: Iterable[tuple[int, Txn]], prices: dict[str, Price], today: date
) -> PortfolioOut:
    positions = run_ledger(txns)
    with localcontext() as ctx:
        ctx.prec = PRECISION
        held = [p for p in positions.values() if p.units > 0]
        priced = {p.key: prices[p.key] for p in held if p.key in prices}
        total_mv = sum((p.units * priced[p.key].close for p in held if p.key in priced), Decimal(0))
        holdings: list[Holding] = []
        for pos in sorted(held, key=lambda p: p.key):
            price = priced.get(pos.key)
            mv = pos.units * price.close if price else None
            holdings.append(
                Holding(
                    key=pos.key,
                    asset_type=pos.asset_type,
                    label=pos.label,
                    units=pos.units,
                    avg_cost=round_money(pos.cost / pos.units),
                    cost=round_money(pos.cost),
                    last_price=price.close if price else None,
                    price_as_of=price.as_of if price else None,
                    price_source=price.source if price else None,
                    market_value=round_money(mv) if mv is not None else None,
                    unrealised=round_money(mv - pos.cost) if mv is not None else None,
                    weight_percent=_q(mv / total_mv * 100) if mv is not None and total_mv else None,
                )
            )
        unpriced = [p.key for p in held if p.key not in priced]
        priced_cost = sum((p.cost for p in held if p.key in priced), Decimal(0))
        totals = PortfolioTotals(
            cost=round_money(sum((p.cost for p in held), Decimal(0))),
            priced_cost=round_money(priced_cost),
            market_value=round_money(total_mv),
            unrealised=round_money(total_mv - priced_cost),
            realised=round_money(
                sum((r.gain for p in positions.values() for r in p.realised), Decimal(0))
            ),
            dividends=round_money(
                sum((a for p in positions.values() for _, a in p.dividends), Decimal(0))
            ),
            charges=round_money(sum((p.charges for p in positions.values()), Decimal(0))),
        )
        flows = [f for p in positions.values() if p.key not in unpriced for f in p.flows]
        if total_mv > 0:
            flows.append((today, total_mv))
    xirr_value: Decimal | None = None
    note = "Money-weighted return over all your flows, with today's value as the last one."
    if unpriced:
        note += " Holdings without a price are left out."
    if not flows:
        note = "Add transactions (and refresh prices) to see your XIRR."
    else:
        try:
            xirr_value = xirr_percent(flows)
        except XirrError as error:
            note = str(error) + "."
    as_of_dates = [p.as_of for p in priced.values()]
    oldest = min(as_of_dates) if as_of_dates else None
    return PortfolioOut(
        holdings=holdings,
        totals=totals,
        xirr_percent=xirr_value,
        xirr_note=note,
        prices_as_of=oldest,
        stale_days=(today - oldest).days if oldest else None,
        unpriced=unpriced,
        formulas={
            "avg_cost": "Σ(remaining units × lot cost incl. charges) / remaining units (FIFO)",
            "market_value": "units × last close",
            "unrealised": "market value − cost",
            "weight": "market value / total market value × 100",
            "xirr": XIRR_FORMULA,
        },
        disclaimer=DISCLAIMER,
    )


def financial_year(fy: str) -> tuple[date, date]:
    """'2026-27' -> (2026-04-01, 2027-03-31). Raises ValueError."""
    parts = fy.split("-")
    if len(parts) != 2 or len(parts[0]) != 4 or len(parts[1]) != 2:
        raise ValueError("fy must look like 2026-27")
    first = int(parts[0])
    if int(parts[1]) != (first + 1) % 100 or not 1990 <= first <= 2100:
        raise ValueError("fy must be two consecutive years, like 2026-27")
    return date(first, 4, 1), date(first + 1, 3, 31)


def realised(txns: Iterable[tuple[int, Txn]], fy: str) -> RealisedOut:
    start, end = financial_year(fy)
    positions = run_ledger(txns)
    lots = sorted(
        (r for p in positions.values() for r in p.realised if start <= r.sell_date <= end),
        key=lambda r: (r.sell_date, r.key, r.buy_date),
    )
    shown = [
        r.model_copy(
            update={
                "cost": round_money(r.cost),
                "proceeds": round_money(r.proceeds),
                "gain": round_money(r.gain),
            }
        )
        for r in lots
    ]

    def total(term: str | None) -> Decimal:
        return round_money(sum((r.gain for r in lots if r.term == term), Decimal(0)))

    dividends = sum(
        (a for p in positions.values() for d, a in p.dividends if start <= d <= end), Decimal(0)
    )
    return RealisedOut(
        fy=fy,
        start=start,
        end=end,
        lots=shown,
        short_term_gain=total("short"),
        long_term_gain=total("long"),
        other_gain=total(None),
        dividends=round_money(dividends),
        note=(
            "FIFO lots. Term uses the listed-equity rule (long term if held more than 12 "
            "months); debt funds and other assets differ. Estimate only: verify with your AIS "
            "and a CA. " + DISCLAIMER
        ),
    )


# Decision calibration

BANDS = ((50, 59), (60, 69), (70, 79), (80, 89), (90, 99))


def calibration(decisions: Iterable[Decision]) -> CalibrationOut:
    reviewed = [d for d in decisions if d.outcome_true is not None]
    with localcontext() as ctx:
        ctx.prec = PRECISION
        brier: Decimal | None = None
        if reviewed:
            squares = [
                (Decimal(d.confidence_pct) / 100 - (1 if d.outcome_true else 0)) ** 2
                for d in reviewed
            ]
            brier = _q(sum(squares, Decimal(0)) / len(squares), "0.0001")
        buckets = []
        for low, high in BANDS:
            band = [d for d in reviewed if low <= d.confidence_pct <= high]
            hits = sum(1 for d in band if d.outcome_true)
            buckets.append(
                CalibrationBucket(
                    band=f"{low}-{high}",
                    n=len(band),
                    hit_rate_percent=_q(Decimal(hits) / len(band) * 100) if band else None,
                    mean_confidence_percent=(
                        _q(Decimal(sum(d.confidence_pct for d in band)) / len(band))
                        if band
                        else None
                    ),
                )
            )
    grid = {"earned": 0, "lucky": 0, "unlucky": 0, "deserved": 0}
    for d in reviewed:
        if d.process_score is None or d.outcome_score is None:
            continue
        good_process, good_outcome = d.process_score >= 4, d.outcome_score >= 4
        cell = {
            (True, True): "earned",
            (False, True): "lucky",
            (True, False): "unlucky",
            (False, False): "deserved",
        }[(good_process, good_outcome)]
        grid[cell] += 1
    return CalibrationOut(
        n=len(reviewed), brier=brier, buckets=buckets, grid=grid, formula=BRIER_FORMULA
    )


# Market context

MARKET_CAPTION = "Context, not a signal: valuation says little about the next year's returns."


def market(index: str, price: Price | None, gsec_yield: Decimal | None) -> MarketOut:
    formulas = {
        "earnings_yield": "100 / PE",
        "yield_gap": "earnings yield − 10-year G-Sec yield (entered by you)",
        "pe_percentile": "stored P/E readings ≤ today's / number of readings × 100",
    }
    if price is None:
        return MarketOut(
            index=index,
            available=False,
            close=None,
            as_of=None,
            pe=None,
            pb=None,
            div_yield=None,
            earnings_yield_percent=None,
            gsec_yield_percent=gsec_yield,
            yield_gap=None,
            pe_percentile=None,
            history_n=0,
            caption="No index data yet: refresh prices. " + MARKET_CAPTION,
            formulas=formulas,
        )
    with localcontext() as ctx:
        ctx.prec = PRECISION
        ey = _q(100 / price.pe) if price.pe else None
        gap = _q(ey - gsec_yield) if ey is not None and gsec_yield is not None else None
        history = [p.pe for p in price.pe_history]
        percentile = None
        if price.pe and len(history) >= 2:
            rank = sum(1 for pe in history if pe <= price.pe)
            percentile = _q(Decimal(rank) / len(history) * 100)
    return MarketOut(
        index=index,
        available=True,
        close=price.close,
        as_of=price.as_of,
        pe=price.pe,
        pb=price.pb,
        div_yield=price.div_yield,
        earnings_yield_percent=ey,
        gsec_yield_percent=gsec_yield,
        yield_gap=gap,
        pe_percentile=percentile,
        history_n=len(history),
        caption=MARKET_CAPTION,
        formulas=formulas,
    )
