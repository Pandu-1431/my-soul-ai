"""Record kinds and request/response shapes for the languages department."""

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.depts.kit import ItemOut
from app.depts.languages import logic

Language = Literal["en", "hi"]
CardText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
MAX_TEXT = 2000
InputText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_TEXT)
]


def _today() -> date:
    return logic.today_india()


MAX_HISTORY = 400


class ReviewEntry(BaseModel):
    """One graded review: the India day and the SM-2 quality (0-5)."""

    model_config = ConfigDict(extra="forbid")

    d: date
    q: int = Field(ge=0, le=5)


class Flashcard(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language: Language
    front: CardText
    back: CardText
    ease: float = Field(default=2.5, ge=logic.MIN_EASE, le=100.0)
    interval_days: int = Field(default=0, ge=0, le=logic.MAX_INTERVAL_DAYS)
    repetitions: int = Field(default=0, ge=0)
    due: date = Field(default_factory=_today)
    history: list[ReviewEntry] = Field(default_factory=list, max_length=MAX_HISTORY)


class Practice(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language: Language
    text: str = Field(min_length=1, max_length=MAX_TEXT)
    corrected: str = Field(default="", max_length=10_000)
    notes: str = Field(default="", max_length=10_000)


class GradeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    quality: int = Field(ge=0, le=5)


class ReviewQueue(BaseModel):
    today: date
    due_count: int
    total_cards: int
    cards: list[ItemOut]


class CorrectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: InputText
    language: Language


class Correction(BaseModel):
    """What the AI must return."""

    corrected: str = Field(min_length=1, max_length=10_000)
    explanations: list[Annotated[str, StringConstraints(max_length=500)]] = Field(
        default_factory=list, max_length=20
    )


class CorrectReply(BaseModel):
    corrected: str
    explanations: list[str]
    changed: bool
    ai_connected: bool
    notice: str | None
    item: ItemOut


# Vocabulary capture, retention and drills (M9b P1-3)

Word = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60, pattern=r"[^\W\d_]")
]
VocabSource = Literal["dictionaryapi", "wiktionary", "manual"]
WritingKind = Literal["essay", "gs", "sociology", "paper_a", "paper_b"]
DrillKind = Literal["essay", "gs", "sociology", "paper_a", "paper_b", "interview"]
Rating = Annotated[int, Field(ge=1, le=5)]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]


class Vocab(BaseModel):
    model_config = ConfigDict(extra="forbid")

    word: Word
    language: Language
    meaning: str = Field(default="", max_length=500)
    example: str = Field(default="", max_length=500)
    pos: str = Field(default="", max_length=40)
    source: VocabSource = "manual"
    source_url: str = Field(default="", max_length=2000)
    card_id: int | None = Field(default=None, ge=1)


class SpeakingDrill(BaseModel):
    """A timed talk measured by hand (no audio is stored)."""

    model_config = ConfigDict(extra="forbid")

    language: Language
    prompt: str = Field(default="", max_length=2000)
    seconds: int = Field(ge=1, le=3600)
    words: int = Field(ge=0, le=20_000)
    fillers: int = Field(default=0, ge=0, le=20_000)
    self_clarity: Rating = 3
    self_structure: Rating = 3


class WritingDrill(BaseModel):
    """A timed answer. time_limit_min defaults to UPSC's 7 minutes for 150 words and 11
    for 250 words; with neither, the pace is not judged."""

    model_config = ConfigDict(extra="forbid")

    language: Language
    kind: WritingKind
    prompt: str = Field(default="", max_length=2000)
    limit_words: int = Field(ge=1, le=5000)
    words: int = Field(ge=0, le=20_000)
    minutes: float = Field(gt=0, le=600)
    time_limit_min: float | None = Field(default=None, gt=0, le=600)
    errors: list[ShortText] = Field(default_factory=list, max_length=50)


class LookupResult(BaseModel):
    word: str
    language: Language
    found: bool
    meaning: str
    pos: str
    example: str
    phonetic: str
    synonyms: list[str]
    source: VocabSource
    source_url: str
    attribution: str
    errors: list[str]


class VocabIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    word: Word
    language: Language
    meaning: CardText
    example: str = Field(default="", max_length=500)
    pos: str = Field(default="", max_length=40)
    source: VocabSource = "manual"
    source_url: str = Field(default="", max_length=2000)


class VocabOut(BaseModel):
    vocab: ItemOut
    card: ItemOut


class DueDay(BaseModel):
    date: date
    count: int


class SpeakingStat(BaseModel):
    id: int
    title: str
    language: Language
    wpm: float
    fillers_per_100: float | None


class WritingStat(BaseModel):
    id: int
    title: str
    language: Language
    kind: WritingKind
    pace: float  # words per minute
    required_pace: float | None
    slow: bool | None


class LanguageStats(BaseModel):
    today: date
    total_cards: int
    due_today: int  # includes overdue cards
    due_next_7: list[DueDay]  # today (with overdue) and the six days after
    reviews_30d: int
    correct_30d: int
    retention_30d: float | None  # percent of reviews with q >= 3; None without reviews
    review_streak: int  # consecutive review days ending today (or yesterday)
    speaking: list[SpeakingStat]  # newest first, at most 10
    writing: list[WritingStat]


class DrillPromptIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: DrillKind
    language: Language = "en"


class DrillPromptOut(BaseModel):
    kind: DrillKind
    language: Language
    prompt: str
    ai: bool
    notice: str | None


class WritingFeedbackIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: WritingKind
    language: Language = "en"
    prompt: str = Field(default="", max_length=2000)
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=12_000)]
    minutes: float = Field(gt=0, le=600)
    limit_words: int = Field(ge=1, le=5000)
    time_limit_min: float | None = Field(default=None, gt=0, le=600)


class WritingFeedbackOut(BaseModel):
    words: int
    pace: float
    required_pace: float | None
    slow: bool | None
    over_limit: bool
    checklist: list[str]
    feedback: str  # Markdown; the fixed checklist summary when the AI is not used
    ai: bool
    notice: str | None
