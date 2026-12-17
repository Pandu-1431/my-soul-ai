"""Fact and data bank (docs/professional/ias-officer.md, P2): a statistic is stored with its
indicator, period, geography, source and a verified flag, never as a bare number.

Rules: nothing is seeded. A fact is `verified` only when it came from an official API the app
called itself (World Bank), or when the owner ticked it after checking the source. Change maths:
delta = value_t - value_(t-1); pct = 100 * delta / value_(t-1) (None when the earlier value is 0).
"""

from datetime import date
from typing import Annotated, Literal, Self

import httpx
from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator

from app.depts.newspaper.feeds import USER_AGENT

Text = Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)]
Period = Annotated[
    str, StringConstraints(strip_whitespace=True, pattern=r"^\d{4}([-/ ]?[A-Za-z0-9]{1,4})?$")
]
WORLD_BANK_URL = "https://api.worldbank.org/v2/country/{geo}/indicator/{code}"
WORLD_BANK_SOURCE = "World Bank Indicators (CC BY 4.0)"
WORLD_BANK_ROWS = 5
MAX_BYTES = 1_000_000
# (code, label, unit). Values are never hard-coded: they are fetched, or typed by the owner.
WORLD_BANK_INDICATORS: tuple[tuple[str, str, str], ...] = (
    ("NY.GDP.MKTP.KD.ZG", "GDP growth (annual %)", "%"),
    ("FP.CPI.TOTL.ZG", "Inflation, consumer prices (annual %)", "%"),
    ("SL.UEM.TOTL.ZS", "Unemployment, total (% of labour force, modelled ILO)", "%"),
)
GEO_NAMES = {"IND": "India"}


class Fact(BaseModel):
    """Kind `fact`. A statistic must name its source; `verified` needs a source URL."""

    model_config = ConfigDict(extra="forbid")

    indicator: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
    ]
    value: float
    unit: Annotated[str, StringConstraints(strip_whitespace=True, max_length=40)] = ""
    period: Period
    geo: Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)] = "India"
    source: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    source_url: Annotated[str, StringConstraints(strip_whitespace=True, max_length=600)] = ""
    retrieved_on: date | None = None
    verified: bool = False
    origin: Literal["manual", "world_bank"] = "manual"
    note: Text = ""

    @model_validator(mode="after")
    def _verified_needs_source_url(self) -> Self:
        if self.verified and not self.source_url.startswith(("http://", "https://")):
            raise ValueError("A verified fact needs the source URL")
        return self


class Change(BaseModel):
    period: str
    value: float
    delta: float | None
    pct: float | None


class Series(BaseModel):
    indicator: str
    geo: str
    unit: str
    verified: bool  # True only when every point is verified
    points: list[Change]


class RefreshResult(BaseModel):
    created: int
    skipped: int
    already_today: list[str]
    errors: list[str]
    note: str


def change(prev: float, cur: float) -> tuple[float, float | None]:
    """(delta, percent change). The percentage is None when the earlier value is zero."""
    delta = round(cur - prev, 10)
    return delta, (None if prev == 0 else round(100 * delta / prev, 4))


def build_series(points: list[tuple[str, float]]) -> list[Change]:
    """Oldest to newest; the first point has no change."""
    ordered = sorted(points, key=lambda p: p[0])
    out: list[Change] = []
    for i, (period, value) in enumerate(ordered):
        if i == 0:
            out.append(Change(period=period, value=value, delta=None, pct=None))
        else:
            d, p = change(ordered[i - 1][1], value)
            out.append(Change(period=period, value=value, delta=d, pct=p))
    return out


def http_client() -> httpx.Client:
    """Separate function so tests can swap in a simulated network."""
    return httpx.Client(follow_redirects=True, headers={"User-Agent": USER_AGENT}, timeout=20)


def parse_world_bank(payload: object) -> list[tuple[str, float]]:
    """World Bank JSON is [meta, [{date, value, ...}, ...]]; null values are skipped."""
    if not isinstance(payload, list) or len(payload) < 2 or not isinstance(payload[1], list):
        raise ValueError("unexpected World Bank response")
    rows: list[tuple[str, float]] = []
    for row in payload[1]:
        if not isinstance(row, dict):
            continue
        period, value = row.get("date"), row.get("value")
        if (
            isinstance(period, str)
            and isinstance(value, int | float)
            and not isinstance(value, bool)
        ):
            rows.append((period, float(value)))
    return rows


def fetch_world_bank(client: httpx.Client, code: str, geo: str) -> list[tuple[str, float]]:
    url = WORLD_BANK_URL.format(geo=geo, code=code)
    response = client.get(url, params={"format": "json", "per_page": WORLD_BANK_ROWS})
    response.raise_for_status()
    if len(response.content) > MAX_BYTES:
        raise ValueError("response is larger than 1 MB")
    return parse_world_bank(response.json())
