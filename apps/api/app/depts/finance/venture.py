"""Venture unit economics, runway and break-even (education and record keeping only).

Formulas (Decimal at 100 digits, results rounded half-up to 2 places):

- CM = price − variable cost; CM% = CM / price × 100.
- Break-even units a month = ceil(fixed cost a month / CM); undefined when CM ≤ 0.
- LTV = CM / (monthly churn / 100); undefined when churn is 0.
- LTV:CAC = LTV / CAC; CAC payback months = CAC / CM.
- Net burn = monthly cost − monthly revenue; runway months = cash / net burn.
  Net burn ≤ 0 means "default alive" (no runway limit at these numbers).
"""

import math
from decimal import Decimal, localcontext

from app.depts.finance.logic import PRECISION, round_money
from app.depts.finance.schemas import VentureCalcOut, VentureModelIn, VentureType

FORMULAS = {
    "contribution_margin": "CM = price − variable cost",
    "contribution_margin_percent": "CM% = CM / price × 100",
    "break_even_units": "ceil(fixed cost a month / CM)",
    "ltv": "LTV = CM / (monthly churn % / 100)",
    "ltv_to_cac": "LTV / CAC (3 or more is the usual rule of thumb)",
    "cac_payback_months": "CAC / CM (under 12 months is the usual rule of thumb)",
    "net_burn": "monthly cost − monthly revenue",
    "runway_months": "cash / net burn (net burn ≤ 0 = default alive)",
}


def calc(inp: VentureModelIn) -> VentureCalcOut:
    notes: list[str] = []
    with localcontext() as ctx:
        ctx.prec = PRECISION
        cm = inp.price - inp.variable_cost
        cm_pct = round_money(cm / inp.price * 100)
        break_even: int | None = None
        payback: Decimal | None = None
        if cm > 0:
            break_even = math.ceil(inp.fixed_cost_month / cm)
            payback = round_money(inp.cac / cm)
        else:
            notes.append(
                "Contribution margin is zero or negative: every sale loses money, so there is "
                "no break-even volume and no CAC payback."
            )
        ltv_exact: Decimal | None = None
        if inp.monthly_churn_pct > 0:
            ltv_exact = cm / (inp.monthly_churn_pct / 100)
        else:
            notes.append("LTV is ∞ at 0% churn: set a realistic monthly churn.")
        ltv_cac: Decimal | None = None
        if ltv_exact is not None and inp.cac > 0:
            ltv_cac = round_money(ltv_exact / inp.cac)
        elif inp.cac == 0:
            notes.append("CAC is 0, so LTV:CAC is undefined.")
        net_burn = inp.cost_month - inp.revenue_month
        runway: Decimal | None = None
        alive = net_burn <= 0
        if alive:
            notes.append("Default alive: revenue covers costs at these numbers.")
        else:
            runway = round_money(inp.cash / net_burn)
    return VentureCalcOut(
        inputs=inp,
        contribution_margin=round_money(cm),
        contribution_margin_percent=cm_pct,
        break_even_units=break_even,
        ltv=round_money(ltv_exact) if ltv_exact is not None else None,
        ltv_to_cac=ltv_cac,
        cac_payback_months=payback,
        net_burn=round_money(net_burn),
        runway_months=runway,
        default_alive=alive,
        notes=notes,
        formulas=FORMULAS,
    )


# Mock-mode critique: a fixed riskiest-assumption checklist per venture type.
CHECKLISTS: dict[VentureType, list[tuple[str, str]]] = {
    "ai_agent": [
        (
            "People have this task often enough to want it automated",
            "Ask 5 people how they did the task last week and what it cost them",
        ),
        (
            "The agent is accurate enough to trust without checking",
            "Run it by hand on 20 real cases and count the errors",
        ),
        (
            "Someone will pay more than the AI running cost",
            "Offer a paid pilot to 3 users before building more",
        ),
    ],
    "app": [
        (
            "The problem is painful enough to install an app for",
            "Mom Test interviews: ask about the last time it happened, not about your idea",
        ),
        (
            "You can reach users cheaply",
            "Spend a small fixed budget on one channel and measure CAC",
        ),
        (
            "Users come back after the first week",
            "Ship a bare version and measure week-1 retention",
        ),
    ],
    "startup": [
        (
            "Customers already spend money or time on this problem",
            "Find 5 who pay for a workaround today",
        ),
        ("Unit economics can turn positive", "Fill the model below with conservative numbers"),
        ("You can reach the first 10 customers yourself", "Try to pre-sell to 10 before building"),
    ],
    "ngo": [
        (
            "Beneficiaries need this, in their own words",
            "Talk to 10 beneficiaries about their last month, not your plan",
        ),
        (
            "Funders fund this kind of work (funder fit)",
            "List 5 CSR or grant funders whose past grants match it",
        ),
        (
            "Registration (trust/society/Section 8, 12A/80G, CSR-1) fits your timeline",
            "Check the official portals and a CA's quote for the time and cost",
        ),
    ],
    "school": [
        (
            "Parents in the area want and can afford this school",
            "Survey 20 nearby families about their current school spend and complaints",
        ),
        (
            "You can get state recognition and land/building approvals",
            "Read the state rules (RTE Act 2009, AP education department) and list each approval",
        ),
        (
            "Good teachers will join at the salary you can pay",
            "Advertise one role and see who applies",
        ),
    ],
}
