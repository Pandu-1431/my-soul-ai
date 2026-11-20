"""Record kinds and API shapes for the Newspaper & Current Affairs department."""

import datetime as dt
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.depts.kit import ItemOut

NewsFeed = Literal["pib", "the_hindu_national", "pib_hindi"]
GsPaper = Literal["GS1", "GS2", "GS3", "GS4", "Essay", "Prelims"]
Relevance = Literal["high", "medium", "low"]
AnalysisStatus = Literal["none", "done", "needs_ai"]


class Article(BaseModel):
    """One news item. `url` is unique per user (fetch skips duplicates)."""

    model_config = ConfigDict(extra="forbid")

    source: NewsFeed
    url: str = Field(min_length=8, max_length=2000, pattern=r"^https?://\S+$")
    published_at: dt.datetime | None = None
    summary: str = Field(default="", max_length=4000)
    gs_papers: list[GsPaper] = Field(default_factory=list, max_length=6)
    upsc_relevance: Relevance | None = None
    upsc_question: str = Field(default="", max_length=1000)
    key_terms: list[str] = Field(default_factory=list, max_length=15)
    analysis_status: AnalysisStatus = "none"
    analysed_at: dt.datetime | None = None

    @field_validator("gs_papers")
    @classmethod
    def unique_papers(cls, papers: list[GsPaper]) -> list[GsPaper]:
        return list(dict.fromkeys(papers))


class Digest(BaseModel):
    """A day's digest; the item's body holds the owner's notes for that day."""

    model_config = ConfigDict(extra="forbid")

    date: dt.date


class NewsFetchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    feeds: list[NewsFeed] | None = Field(default=None, min_length=1, max_length=2)


class NewsFeedResult(BaseModel):
    feed: str
    label: str
    found: int
    saved: int
    skipped: int
    error: str | None


class NewsFetchResult(BaseModel):
    date: dt.date
    saved: int
    skipped: int
    feeds: list[NewsFeedResult]


class NewsDigestGroup(BaseModel):
    source: str
    label: str
    articles: list[ItemOut]


class NewsDigestOut(BaseModel):
    date: dt.date
    total: int
    groups: list[NewsDigestGroup]
    digest: ItemOut | None


class AiAnalysis(BaseModel):
    """What the AI is asked for; normalised before it is stored."""

    summary: str = ""
    gs_papers: list[str] = Field(default_factory=list)
    upsc_question: str = ""
    key_terms: list[str] = Field(default_factory=list)
    upsc_relevance: str | None = None


class NewsAnalyseResult(BaseModel):
    article: ItemOut
    ai_connected: bool
    message: str
