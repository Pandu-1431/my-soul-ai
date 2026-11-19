"""Request validation matching legacy/core/upsc_records.py rules."""

import math
from datetime import date
from typing import Annotated, Literal, Self

from pydantic import BaseModel, Field, StrictFloat, StrictInt, StringConstraints, model_validator

from app.models import UPSC_EXAM_TYPES, UPSC_TOPIC_STATUSES

# Prototype clean_text(): text, stripped, 1-200 characters.
CleanText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Score = StrictInt | StrictFloat  # no strings or booleans, like the prototype
ExamType = Literal[UPSC_EXAM_TYPES]  # type: ignore[valid-type]
TopicStatus = Literal[UPSC_TOPIC_STATUSES]  # type: ignore[valid-type]


class PracticeIn(BaseModel):
    subject: CleanText
    topic: CleanText
    exam_type: ExamType
    score: Score
    max_score: Score
    feedback: str = Field(default="", max_length=2000)

    @model_validator(mode="after")
    def scores_in_range(self) -> Self:
        try:
            finite = math.isfinite(self.score) and math.isfinite(self.max_score)
        except OverflowError:  # integers too large to compare as numbers
            finite = False
        if not finite:
            raise ValueError("Scores must be finite numbers")
        if self.max_score <= 0 or self.score < 0 or self.score > self.max_score:
            raise ValueError("Scores must satisfy 0 <= score <= max_score and max_score > 0")
        return self


class TopicIn(BaseModel):
    subject: CleanText
    topic: CleanText
    status: TopicStatus
    confidence: StrictInt = Field(default=0, ge=0, le=5)


class RevisionIn(BaseModel):
    subject: CleanText
    topic: CleanText
    due_date: date

    @model_validator(mode="before")
    @classmethod
    def strict_iso_date(cls, data: object) -> object:
        # The prototype accepted only an exact YYYY-MM-DD string.
        if isinstance(data, dict):
            due = data.get("due_date")
            if not isinstance(due, str):
                raise ValueError("due_date must be YYYY-MM-DD")
            try:
                if date.fromisoformat(due).isoformat() != due:
                    raise ValueError
            except ValueError:
                raise ValueError("due_date must be YYYY-MM-DD") from None
        return data
