"""Record kinds and request/response shapes for the UPSC workspace (/api/d/upsc)."""

from datetime import date
from typing import Annotated, Any, Literal, Self
from urllib.parse import urlparse

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)
from pydantic_core import PydanticCustomError

from app.depts.upsc import logic
from app.depts.upsc.syllabus import bundled_codes, by_code
from app.depts.upsc.tagger import keyword_hits

Paper = Literal["Prelims_GS", "CSAT", "Essay", "GS1", "GS2", "GS3", "GS4", "SOC1", "SOC2"]
MainsPaper = Literal["Essay", "GS1", "GS2", "GS3", "GS4", "SOC1", "SOC2"]
Coverage = Literal["not_started", "read", "notes", "revised", "tested"]
MockPaper = Literal["GS", "CSAT"]
MistakeType = Literal["concept", "recall", "misread", "elimination", "silly", "time"]
EventKey = Literal["notification", "application_deadline", "prelims", "mains", "other"]
PYQ_MARKS = (2, 2.5, 10, 15, 20, 125)
AiStatus = Literal["not_evaluated", "rule_based", "ai"]

Short = Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)]
Keyword = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
CodePattern = Annotated[
    str, StringConstraints(strip_whitespace=True, pattern=r"^[A-Za-z_]+\d?(\.\d+){1,3}$")
]


def _https(value: str | None) -> str | None:
    if value is None or not value.strip():
        return None
    value = value.strip()
    parsed = urlparse(value)
    if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
        raise PydanticCustomError("https_url", "URL must be an https:// URL")
    return value


def _known_code(value: str) -> str:
    if value not in bundled_codes():
        raise PydanticCustomError(
            "unknown_node", "Unknown syllabus node code: {code}", {"code": value}
        )
    return value


HttpsUrl = Annotated[str | None, Field(default=None, max_length=500), AfterValidator(_https)]
NodeCode = Annotated[str, AfterValidator(_known_code)]
NodeCodes = Annotated[list[NodeCode], Field(default_factory=list, max_length=20)]


def _unique(codes: list[str]) -> list[str]:
    return list(dict.fromkeys(codes))


# P1-1


class SyllabusNode(BaseModel):
    model_config = ConfigDict(extra="forbid")

    paper: Paper
    section: Short = ""
    unit: Short = ""
    code: CodePattern
    official_text: str = Field(min_length=1, max_length=2000)
    keywords: list[Keyword] = Field(default_factory=list, max_length=40)
    coverage: Coverage = "not_started"
    confidence: int = Field(default=0, ge=0, le=5)
    source_url: HttpsUrl = None
    syllabus_year: int = Field(default=2027, ge=2000, le=2100)
    # Spaced revision state (P1-4)
    rev_step: int | None = Field(default=None, ge=0, le=logic.MAX_STEP)
    last_revised: date | None = None
    next_due: date | None = None
    last_recall: int | None = Field(default=None, ge=1, le=5)
    revision_id: int | None = None  # mirrored row in upsc_revisions


class Pyq(BaseModel):
    """Question text goes in the item's title (short) and body (full)."""

    model_config = ConfigDict(extra="forbid")

    year: int = Field(ge=1979, le=2100)
    paper: Paper
    q_no: int | None = Field(default=None, ge=1, le=200)
    marks: float
    word_limit: int | None = Field(default=None, ge=10, le=2000)
    node_codes: NodeCodes
    theme: Short = ""
    official_pdf_url: HttpsUrl = None
    attempted: bool = False
    answer_item_id: int | None = None

    @model_validator(mode="after")
    def dedupe(self) -> Self:
        if self.marks not in PYQ_MARKS:
            raise PydanticCustomError("pyq_marks", "marks must be one of 2, 2.5, 10, 15, 20, 125")
        self.node_codes = _unique(self.node_codes)
        return self


# P1-2


class Rubric(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: float = Field(ge=0, le=10)
    structure: float = Field(ge=0, le=10)
    relevance: float = Field(ge=0, le=10)
    presentation: float = Field(ge=0, le=10)


class Answer(BaseModel):
    """A timed Mains answer. The checks, ratios and rule-based estimate are recomputed
    from the text on every save; client-sent values for them are ignored."""

    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=1, max_length=2000)
    pyq_id: int | None = None
    paper: MainsPaper
    marks: Literal[10, 15, 20, 125]
    word_limit: int = Field(ge=50, le=1500)
    time_taken_min: float | None = Field(default=None, ge=0, le=300)
    answer_text: str = Field(max_length=20_000)
    node_codes: NodeCodes
    rewrite_due: date | None = None
    # Computed (rule-based)
    word_count: int = 0
    checks: dict[str, Any] = Field(default_factory=dict)
    structure_score: int = 0
    score_est: float = 0
    time_budget: float = 0
    pace_ratio: float | None = None
    length_ratio: float = 0
    flags: list[str] = Field(default_factory=list)
    # From evaluation
    rubric: Rubric | None = None
    ai_score: float | None = None
    feedback: str = Field(default="", max_length=10_000)
    ai_status: AiStatus = "not_evaluated"

    @model_validator(mode="after")
    def compute(self) -> Self:
        self.question = self.question.strip()
        if not self.question:
            raise PydanticCustomError("empty", "The question cannot be empty")
        if not self.answer_text.strip():
            raise PydanticCustomError("empty", "The answer cannot be empty")
        self.node_codes = _unique(self.node_codes)
        nodes = by_code()
        keywords = list(dict.fromkeys(k for c in self.node_codes for k in nodes[c].keywords))
        hits = len(keyword_hits(self.answer_text, keywords))
        checks = logic.check_answer(self.answer_text, self.word_limit, hits, len(keywords))
        self.word_count = checks.word_count
        self.checks = {
            "paragraphs": checks.paragraphs,
            "intro": checks.intro,
            "conclusion": checks.conclusion,
            "subheadings": checks.subheadings,
            "data_points": checks.data_points,
            "examples": checks.examples,
            "diagram_noted": checks.diagram_noted,
            "keywords_hit": checks.keywords_hit,
            "keywords_total": checks.keywords_total,
            "keyword_rate": checks.keyword_rate,
        }
        self.structure_score = checks.structure_score
        self.score_est = logic.score_estimate(self.marks, checks.structure_score)
        self.time_budget = logic.time_budget(self.marks)
        self.pace_ratio = (
            logic.pace_ratio(self.time_taken_min, self.marks)
            if self.time_taken_min is not None
            else None
        )
        self.length_ratio = checks.length_ratio
        self.flags = logic.answer_flags(self.pace_ratio, self.length_ratio)
        return self


class Evaluation(BaseModel):
    answer_id: int
    ai_status: AiStatus
    notice: str
    score_est: float
    structure_score: int
    ai_score: float | None
    rubric: Rubric | None
    feedback: str
    flags: list[str]
    pace_ratio: float | None
    length_ratio: float
    rewrite_due: date | None


class AiEvaluation(BaseModel):
    """What the examiner AI must return."""

    rubric: Rubric
    strengths: list[Annotated[str, StringConstraints(max_length=400)]] = Field(max_length=5)
    fixes: list[Annotated[str, StringConstraints(max_length=400)]] = Field(max_length=5)
    missing_dimensions: list[Annotated[str, StringConstraints(max_length=100)]] = Field(
        default_factory=list, max_length=12
    )
    model_intro: str = Field(default="", max_length=1500)


class PaperTrend(BaseModel):
    paper: str
    count: int
    avg_percent: float | None  # estimate / marks over the last 10 answers


class TrendPoint(BaseModel):
    id: int
    created_on: date
    paper: str
    marks: int
    score_est: float
    percent: float


class RewriteEntry(BaseModel):
    id: int
    question: str
    paper: str
    rewrite_due: date
    overdue: bool


class AnswerStats(BaseModel):
    total: int
    avg_pace: float | None
    avg_length_ratio: float | None
    papers: list[PaperTrend]
    trend: list[TrendPoint]
    rewrite_queue: list[RewriteEntry]


# P1-3


class MistakeCounts(BaseModel):
    model_config = ConfigDict(extra="forbid")

    concept: int = Field(default=0, ge=0, le=200)
    recall: int = Field(default=0, ge=0, le=200)
    misread: int = Field(default=0, ge=0, le=200)
    elimination: int = Field(default=0, ge=0, le=200)
    silly: int = Field(default=0, ge=0, le=200)
    time: int = Field(default=0, ge=0, le=200)


class Mock(BaseModel):
    """A Prelims mock. net/accuracy/percent are recomputed on every save."""

    model_config = ConfigDict(extra="forbid")

    paper: MockPaper
    source: Short = ""
    date: date
    total_q: int = Field(ge=1, le=200)
    attempted: int = Field(ge=0, le=200)
    correct: int = Field(ge=0, le=200)
    wrong: int = Field(ge=0, le=200)
    time_min: int | None = Field(default=None, ge=1, le=300)
    cutoff_ref: float | None = Field(default=None, ge=0, le=500)
    mistakes: MistakeCounts = Field(default_factory=MistakeCounts)
    net: float = 0
    accuracy: float | None = None
    percent: float = 0

    @model_validator(mode="after")
    def compute(self) -> Self:
        if self.correct + self.wrong != self.attempted:
            raise PydanticCustomError("mock_counts", "correct + wrong must equal attempted")
        if self.attempted > self.total_q:
            raise PydanticCustomError("mock_counts", "attempted cannot exceed total questions")
        self.net = logic.mock_net(self.paper, self.correct, self.wrong)
        self.accuracy = logic.mock_accuracy(self.correct, self.attempted)
        self.percent = logic.mock_percent(self.paper, self.net, self.total_q)
        return self


class Mistake(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mock_id: int | None = None
    node_code: NodeCode | None = None
    type: MistakeType
    note: str = Field(default="", max_length=2000)
    revisit_on: date | None = None


class MockPoint(BaseModel):
    id: int
    date: date
    source: str
    net: float
    accuracy: float | None
    percent: float
    cutoff_ref: float | None
    rolling5: float | None


class MistakeTypeCount(BaseModel):
    type: str
    count: int


class MockTrend(BaseModel):
    paper: str
    points: list[MockPoint]
    rolling5: float | None
    cutoff_ref: float | None
    margin: float | None
    margin_note: str
    latest_accuracy: float | None
    risk_note: str | None
    qualifies: bool | None  # CSAT only: latest percent >= 33
    mistake_types: list[MistakeTypeCount]
    top_mistake: str | None
    tip: str | None


class MistakeInsight(BaseModel):
    ai: bool
    summary: str
    notice: str | None


# P1-4


class ExamEvent(BaseModel):
    """Title is the event name; dates are editable because UPSC may change them."""

    model_config = ConfigDict(extra="forbid")

    key: EventKey = "other"
    date: date
    source_url: HttpsUrl = None


class Revised(BaseModel):
    model_config = ConfigDict(extra="forbid")

    recall: int = Field(ge=1, le=5)


class CountdownEvent(BaseModel):
    id: int | None
    key: str
    name: str
    date: date
    days_left: int
    status: str
    source_url: str | None


class PhaseOut(BaseModel):
    key: str
    name: str
    mix: dict[str, int] | None
    note: str


class DueNode(BaseModel):
    id: int
    code: str
    paper: str
    text: str
    next_due: date
    rev_step: int
    overdue: bool


class Countdown(BaseModel):
    today: date
    events: list[CountdownEvent]
    saved: bool  # False: showing the built-in default dates (not yet saved for editing)
    phase: PhaseOut
    revise_today: list[DueNode]


class RevisionResult(BaseModel):
    id: int
    code: str
    rev_step: int
    interval_days: int
    next_due: date
    coverage: str
    revision_id: int


# P1-1 responses


class SeedResult(BaseModel):
    created: int
    updated: int
    total: int


class NodeOut(BaseModel):
    id: int
    code: str
    paper: str
    section: str
    unit: str
    text: str
    coverage: str
    confidence: int
    pyq_n: int
    priority: float
    next_due: date | None


class UnitOut(BaseModel):
    section: str
    unit: str
    coverage_pct: float | None
    pyq_n: int
    nodes: list[NodeOut]


class PaperCoverage(BaseModel):
    paper: str
    node_count: int
    coverage_pct: float | None
    by_status: dict[str, int]
    units: list[UnitOut]


class CoverageOut(BaseModel):
    years: int
    papers: list[PaperCoverage]
    top_priority: list[NodeOut]


class HeatRow(BaseModel):
    code: str
    unit: str
    text: str
    total: int
    by_year: dict[str, int]


class Heatmap(BaseModel):
    paper: str | None
    years: list[int]
    rows: list[HeatRow]
    untagged: int


class SuggestedNodes(BaseModel):
    pyq_id: int
    codes: list[str]
    method: Literal["ai", "keywords", "none"]
    notice: str | None


class AiNodeCodes(BaseModel):
    node_codes: list[str] = Field(max_length=10)
