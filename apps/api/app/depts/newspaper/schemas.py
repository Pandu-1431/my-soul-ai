"""Record kinds and API shapes for the Newspaper & Current Affairs department."""

import datetime as dt
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.depts.kit import ItemOut

NewsFeed = Literal[
    "pib",
    "the_hindu_national",
    "pib_hindi",
    "pib_features",
    "the_hindu_editorial",
    "the_hindu_lead",
    "the_hindu_ap",
    "ie_explained",
    "rbi",
]
GsPaper = Literal["GS1", "GS2", "GS3", "GS4", "Essay", "Prelims"]
Relevance = Literal["high", "medium", "low"]
AnalysisStatus = Literal["none", "done", "needs_ai"]
NoteStatus = Literal["ai", "rule_based"]
# A UPSC syllabus node code such as "GS2.3.1" (the syllabus tree lives in the upsc
# department; here codes are only checked for format).
NODE_CODE_PATTERN = r"^[A-Z0-9]+(\.[0-9]+)*$"
NodeCode = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=40, pattern=NODE_CODE_PATTERN)
]
NotePoint = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
MAX_NOTE_POINTS = 5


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


class CaNote(BaseModel):
    """A short, syllabus-tagged current-affairs note made from an article.

    The headline is the item's title and the owner's own notes are its body. The
    source fields are copied from the article so the note still renders after the
    article is deleted.
    """

    model_config = ConfigDict(extra="forbid")

    article_id: int | None = Field(default=None, ge=1)
    date: dt.date
    source: str = Field(default="", max_length=40)
    source_url: str | None = Field(
        default=None, min_length=8, max_length=2000, pattern=r"^https?://\S+$"
    )
    node_codes: list[NodeCode] = Field(default_factory=list, max_length=10)
    gs_papers: list[GsPaper] = Field(default_factory=list, max_length=6)
    points: list[NotePoint] = Field(default_factory=list, max_length=MAX_NOTE_POINTS)
    data_point: str = Field(default="", max_length=500)
    probable_question: str = Field(default="", max_length=1000)
    include_in_monthly: bool = True
    made_by: NoteStatus = "rule_based"

    @field_validator("gs_papers")
    @classmethod
    def unique_papers(cls, papers: list[GsPaper]) -> list[GsPaper]:
        return list(dict.fromkeys(papers))

    @field_validator("node_codes")
    @classmethod
    def unique_codes(cls, codes: list[str]) -> list[str]:
        return list(dict.fromkeys(codes))


class NewsFetchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    feeds: list[NewsFeed] | None = Field(default=None, min_length=1, max_length=8)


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


class AiNote(BaseModel):
    """What the AI is asked for when turning an article into a note."""

    points: list[str] = Field(default_factory=list)
    data_point: str = ""
    probable_question: str = ""
    gs_papers: list[str] = Field(default_factory=list)
    node_codes: list[str] = Field(default_factory=list)


class NewsNoteResult(BaseModel):
    note: ItemOut
    created: bool
    ai_connected: bool
    message: str


class MonthlyNode(BaseModel):
    node_code: str  # "" for notes not tagged to a syllabus node
    notes: list[ItemOut]


class MonthlyPaper(BaseModel):
    paper: str  # a GS paper, or "Unmapped"
    count: int
    share: float  # notes for this paper / all notes in the month
    nodes: list[MonthlyNode]


class NewsMonthlyOut(BaseModel):
    month: str
    total_notes: int
    days_fetched: int
    ca_coverage: float | None  # notes per day with fetched news; None when nothing was fetched
    papers: list[MonthlyPaper]
    warnings: list[str]
