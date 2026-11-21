"""Request/response shapes for the UPSC mentor (/api/d/upsc/mentor)."""

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.depts.upsc.schemas import HttpsUrl, NodeCode, NodeCodes, Paper

Level = Literal["beginner", "intermediate", "advanced"]
MadeBy = Literal["ai", "rule_based"]
Retrieval = Literal["vector", "keyword", "hybrid", "none"]
Text300 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]


class StudyNote(BaseModel):
    """The owner's own UPSC note (title + body); indexed into the knowledge base."""

    model_config = ConfigDict(extra="forbid")

    node_codes: NodeCodes
    source_url: HttpsUrl = None


# Knowledge base


class KnowledgeStatus(BaseModel):
    chunks: int
    embedded: int
    by_kind: dict[str, int]
    embedding_model: str | None
    embedding_label: str
    pending_add: int
    pending_remove: int
    memories_included: bool  # the owner's "Share memories with the AI" switch
    notice: str


class ReindexOut(BaseModel):
    added: int
    removed: int
    unchanged: int
    embedded: int
    embed_failed: int
    embedding_error: str | None
    status: KnowledgeStatus


class Citation(BaseModel):
    ref: str  # K1, K2...
    source_kind: str
    source_ref: str
    title: str
    excerpt: str
    score: float
    method: Literal["vector", "keyword"]


# Levels


class NodeMasteryOut(BaseModel):
    code: str
    text: str
    mastery: float | None  # None: not assessed yet
    evidence_n: int


class UnitLevel(BaseModel):
    key: str
    section: str
    unit: str
    level: Level
    mean: float
    assessed: int
    node_count: int
    next_threshold: float | None
    nodes: list[NodeMasteryOut]


class PaperLevel(BaseModel):
    paper: str
    level: Level
    mean: float
    assessed: int
    node_count: int
    units: list[UnitLevel]


class LevelsOut(BaseModel):
    alpha: float
    thresholds: dict[str, float]
    evidence_count: int
    papers: list[PaperLevel]


# Next steps


class NextAction(BaseModel):
    action: Literal["revise", "fix_mistake", "placement", "learn", "practice"]
    code: str
    paper: str
    unit: str
    unit_key: str
    text: str
    score: float
    mastery: float | None
    reasons: list[str]


class NextOut(BaseModel):
    today: date
    phase_key: str
    phase_name: str
    phase_note: str
    days_to_prelims: int | None
    actions: list[NextAction]
    daily_habit: str


# Lesson


class LessonRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    node_code: NodeCode
    refresh: bool = False


class PyqRef(BaseModel):
    id: int
    year: int
    paper: str
    marks: float
    title: str


class LessonOut(BaseModel):
    node_code: str
    paper: str
    unit: str
    text: str
    level: Level
    made_by: MadeBy
    notice: str
    markdown: str
    citations: list[Citation]
    pyqs: list[PyqRef]
    cached: bool


class AiLesson(BaseModel):
    """What the AI must return for a lesson (strict)."""

    what_it_tests: str = Field(min_length=1, max_length=1500)
    pyq_angles: list[Annotated[str, StringConstraints(max_length=400)]] = Field(max_length=6)
    core: str = Field(min_length=1, max_length=6000)
    traps: list[Annotated[str, StringConstraints(max_length=400)]] = Field(max_length=6)
    practice_next: str = Field(default="", max_length=800)


# Practice and placement


class PlacementRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    paper: Paper
    unit: Text300


class PracticeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    node_code: NodeCode
    format: Literal["mcq", "short"] | None = None  # default: MCQ for Prelims papers


class QuestionOut(BaseModel):
    index: int
    node_code: str
    question: str
    options: list[str]  # empty for a short answer
    marks: int | None
    word_limit: int | None


class SessionOut(BaseModel):
    id: int
    purpose: Literal["placement", "practice"]
    paper: str
    unit: str
    format: Literal["mcq", "short"]
    level: Level
    made_by: MadeBy
    notice: str
    questions: list[QuestionOut]


class GradeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    choices: list[int | None] | None = Field(default=None, max_length=10)
    answer_text: str | None = Field(default=None, max_length=20_000)


class QuestionResult(BaseModel):
    index: int
    node_code: str
    correct: bool | None  # None for a short answer
    chosen: int | None
    answer_index: int | None
    explanation: str
    trap: str


class MasteryChange(BaseModel):
    code: str
    before: float | None
    after: float | None


class GradeOut(BaseModel):
    session_id: int
    score: float  # 0..1
    made_by: MadeBy
    notice: str
    feedback: str
    results: list[QuestionResult]
    mastery: list[MasteryChange]
    unit_level_before: Level
    unit_level_after: Level
    unit_mean_before: float
    unit_mean_after: float
    promoted: bool


class AiMcq(BaseModel):
    question: str = Field(min_length=5, max_length=1500)
    options: list[Annotated[str, StringConstraints(min_length=1, max_length=400)]] = Field(
        min_length=4, max_length=4
    )
    answer_index: int = Field(ge=0, le=3)
    explanation: str = Field(min_length=1, max_length=1500)
    trap: str = Field(default="", max_length=600)
    tests: str = Field(default="", max_length=300)


class AiMcqSet(BaseModel):
    questions: list[AiMcq] = Field(min_length=1, max_length=5)


class AiShortQuestion(BaseModel):
    question: str = Field(min_length=10, max_length=1500)
    marks: Literal[10, 15]
    key_points: list[Annotated[str, StringConstraints(max_length=200)]] = Field(max_length=10)
    examiner_note: str = Field(default="", max_length=800)


# Ask


class AskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=3, max_length=2000)
    ]


class AskOut(BaseModel):
    question: str
    answer: str
    made_by: MadeBy
    notice: str
    retrieval: Retrieval
    citations: list[Citation]
