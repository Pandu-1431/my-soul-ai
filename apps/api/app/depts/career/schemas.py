"""Record kinds and request/response shapes for the career department."""

from datetime import date
from typing import Annotated, Literal, Self
from urllib.parse import urlparse

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)
from pydantic_core import PydanticCustomError

Stage = Literal["wishlist", "applied", "interview", "offer", "rejected"]
Section = Literal["summary", "experience", "education", "skills", "projects", "achievements"]

STAGES: tuple[Stage, ...] = ("wishlist", "applied", "interview", "offer", "rejected")
SECTIONS: tuple[Section, ...] = (
    "summary",
    "experience",
    "education",
    "skills",
    "projects",
    "achievements",
)

Short = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Question = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


class Application(BaseModel):
    model_config = ConfigDict(extra="forbid")

    company: Short
    role: Short
    stage: Stage = "wishlist"
    applied_on: date | None = None
    link: str | None = Field(default=None, max_length=500)

    @field_validator("link")
    @classmethod
    def https_only(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        value = value.strip()
        parsed = urlparse(value)
        if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
            # A custom error carries no exception object, so the kit can return it as JSON.
            raise PydanticCustomError("https_url", "link must be an https:// URL")
        return value


class ResumeSection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    section: Section
    order: int = Field(default=0, ge=0, le=1000)


class InterviewNote(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Short
    question: Question
    answer_notes: str = Field(default="", max_length=10_000)


class Pipeline(BaseModel):
    counts: dict[str, int]
    total: int
    applied_or_later: int
    responses: int
    response_rate: float | None  # None until something has been applied for


class Resume(BaseModel):
    markdown: str
    section_count: int


class PracticeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Short
    question: str | None = Field(default=None, max_length=1000)
    answer: str | None = Field(default=None, max_length=5000)

    @model_validator(mode="after")
    def answer_needs_question(self) -> Self:
        self.question = (self.question or "").strip() or None
        self.answer = (self.answer or "").strip() or None
        if self.answer and not self.question:
            raise ValueError("Give the question you are answering")
        return self


class PracticeReply(BaseModel):
    mode: Literal["question", "feedback"]
    question: str
    feedback: str | None
    ai_connected: bool
    notice: str | None
