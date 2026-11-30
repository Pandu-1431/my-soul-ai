"""Record kinds and API shapes for the Global Intelligence & Technology Radar."""

import datetime as dt
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.depts.kit import ItemOut

RadarFeed = Literal["bbc_world", "arxiv_ai"]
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
    feeds: list[RadarFeed] = Field(min_length=1, max_length=2)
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


class BriefSource(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=300)
    url: str = Field(default="", max_length=2000)
    origin: str = Field(default="", max_length=60)  # feed key or research provider


class Brief(BaseModel):
    """A scan result. Sources are numbered [S1], [S2]... in list order."""

    model_config = ConfigDict(extra="forbid")

    topic_id: int = Field(ge=1)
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
