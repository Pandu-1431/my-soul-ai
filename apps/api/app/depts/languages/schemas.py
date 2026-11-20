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


class Flashcard(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language: Language
    front: CardText
    back: CardText
    ease: float = Field(default=2.5, ge=logic.MIN_EASE, le=100.0)
    interval_days: int = Field(default=0, ge=0, le=logic.MAX_INTERVAL_DAYS)
    repetitions: int = Field(default=0, ge=0)
    due: date = Field(default_factory=_today)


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
