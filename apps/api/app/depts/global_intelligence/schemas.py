"""Record kinds and API shapes for the Global Intelligence & Technology Radar."""

import datetime as dt
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from app.depts.kit import ItemOut
from app.depts.newspaper import logic as news_logic

RadarFeed = Literal[
    "bbc_world", "arxiv_ai", "pib", "the_hindu_intl", "techcrunch", "mit_tr", "arxiv_cy"
]
JsonSource = Literal["hn", "gh", "hf_papers"]
MAX_KEYWORDS = 10
# 1-60 characters with at least one letter or digit. Constraints (not raising validators)
# so a bad keyword is a clean 422.
Keyword = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60, pattern=r"[^\W_]")
]


class Topic(BaseModel):
    """A watched subject: keywords matched (whole word, any case) against chosen feeds."""

    model_config = ConfigDict(extra="forbid")

    keywords: list[Keyword] = Field(min_length=1, max_length=MAX_KEYWORDS)
    feeds: list[RadarFeed] = Field(min_length=1, max_length=7)
    json_sources: list[JsonSource] = Field(default_factory=list, max_length=3)
    last_scanned_at: dt.datetime | None = None

    @field_validator("keywords")
    @classmethod
    def clean_keywords(cls, keywords: list[str]) -> list[str]:
        cleaned: list[str] = []
        seen: set[str] = set()
        for raw in keywords:
            word = " ".join(raw.split())
            if word.lower() not in seen:
                seen.add(word.lower())
                cleaned.append(word)
        return cleaned

    @field_validator("feeds")
    @classmethod
    def unique_feeds(cls, chosen: list[RadarFeed]) -> list[RadarFeed]:
        return list(dict.fromkeys(chosen))

    @field_validator("json_sources")
    @classmethod
    def unique_sources(cls, chosen: list[JsonSource]) -> list[JsonSource]:
        return list(dict.fromkeys(chosen))


class BriefSource(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=300)
    url: str = Field(default="", max_length=2000)
    origin: str = Field(default="", max_length=60)  # feed key or research provider


class Brief(BaseModel):
    """A scan result. Sources are numbered [S1], [S2]... in list order."""

    model_config = ConfigDict(extra="forbid")

    topic_id: int | None = Field(default=None, ge=1)  # None for the weekly brief
    weekly: bool = False
    sources: list[BriefSource] = Field(default_factory=list, max_length=30)
    ai_generated: bool = False
    matched_headlines: int = Field(default=0, ge=0)


class RadarScanResult(BaseModel):
    brief: ItemOut | None
    matched_headlines: int
    research_sources: int
    ai_connected: bool
    errors: list[str]
    message: str


# Tech radar, signals and forecasts (M9b P1-4)

Quadrant = Literal["techniques", "tools", "platforms", "languages", "region", "theme"]
QUADRANTS: tuple[Quadrant, ...] = (
    "techniques", "tools", "platforms", "languages", "region", "theme",
)  # fmt: skip
Ring = Literal["adopt", "trial", "assess", "hold"]
Horizon = Literal["H1", "H2", "H3"]
WebUrl = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=2000, pattern=r"^https?://\S+$")
]


def _today() -> dt.date:
    return news_logic.today()


class Blip(BaseModel):
    """A radar entry. The ring is the owner's judgement, not a fact."""

    model_config = ConfigDict(extra="forbid")

    quadrant: Quadrant
    ring: Ring = "assess"
    horizon: Horizon = "H1"
    rationale: str = Field(default="", max_length=4000)
    evidence: list[WebUrl] = Field(default_factory=list, max_length=50)
    last_reviewed: dt.date = Field(default_factory=_today)
    moved: Literal["in", "out", "none"] = "none"


class Signal(BaseModel):
    """A scored item from a pull; status open = inbox, done = promoted, archived = dismissed."""

    model_config = ConfigDict(extra="forbid")

    topic_id: int | None = Field(default=None, ge=1)
    url: WebUrl
    source: str = Field(max_length=60)
    captured_at: dt.datetime
    score: float = Field(ge=0, le=1000)
    so_what: str = Field(default="", max_length=2000)
    blip_id: int | None = Field(default=None, ge=1)


class Forecast(BaseModel):
    """The question is the item's title. Probability 0.01-0.99 (never certain)."""

    model_config = ConfigDict(extra="forbid")

    probability: float = Field(ge=0.01, le=0.99)
    resolve_by: dt.date
    outcome: Literal[0, 1] | None = None
    resolved_at: dt.datetime | None = None
    rationale: str = Field(default="", max_length=4000)


class SignalPull(BaseModel):
    added: list[ItemOut]
    fetched: int
    errors: list[str]
    message: str


class NewBlip(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    quadrant: Quadrant
    ring: Ring = "assess"
    horizon: Horizon = "H1"


class PromoteIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    blip_id: int | None = Field(default=None, ge=1)
    new_blip: NewBlip | None = None
    so_what: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def exactly_one(self) -> "PromoteIn":
        if (self.blip_id is None) == (self.new_blip is None):
            raise ValueError("give exactly one of blip_id or new_blip")
        return self


class PromoteOut(BaseModel):
    signal: ItemOut
    blip: ItemOut


class RadarBlip(BaseModel):
    id: int
    title: str
    quadrant: Quadrant
    ring: Ring
    horizon: Horizon
    rationale: str
    evidence: list[str]
    last_reviewed: dt.date
    days_since_review: int
    stale: bool
    moved: str


class RadarQuadrant(BaseModel):
    quadrant: Quadrant
    blips: list[RadarBlip]


class RadarOut(BaseModel):
    today: dt.date
    quadrants: list[RadarQuadrant]
    total: int
    stale_count: int


class WeeklyBriefOut(BaseModel):
    brief: ItemOut | None
    signals: int
    ai_connected: bool
    message: str


class ResolveIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    outcome: Literal[0, 1]


class CalibrationBin(BaseModel):
    lower: float
    upper: float
    count: int
    mean_probability: float | None
    observed_rate: float | None


class Calibration(BaseModel):
    resolved: int
    open: int
    brier: float | None
    bins: list[CalibrationBin]


class RememberSignalIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note: str = Field(default="", max_length=2000)


class ReviseIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    due_date: dt.date


class ProposedAction(BaseModel):
    approval_id: int
    status: str
    action_type: str
