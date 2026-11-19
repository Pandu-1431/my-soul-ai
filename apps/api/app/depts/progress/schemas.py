import datetime as dt
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Subject = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


# Record kinds (the `data` of each department item)


class Goal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target: float = Field(gt=0, le=1_000_000_000)
    unit: str = Field(default="", max_length=30)
    deadline: dt.date | None = None


class Checkin(BaseModel):
    """Progress towards one goal on one day."""

    model_config = ConfigDict(extra="forbid")

    goal_id: int = Field(ge=1)
    value: float = Field(ge=0, le=1_000_000_000)
    date: dt.date


class StudyLog(BaseModel):
    model_config = ConfigDict(extra="forbid")

    minutes: int = Field(ge=1, le=720)
    subject: Subject
    date: dt.date


# Requests and responses


class ProgressGoalCheckinIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    value: float = Field(ge=0, le=1_000_000_000)
    date: dt.date | None = None  # default: today (India time)
    note: str = Field(default="", max_length=2000)


class ProgressGoalSummary(BaseModel):
    id: int
    title: str
    unit: str
    target: float
    total: float
    percent: float  # real percent of target, may exceed 100
    display_percent: float  # capped at 100 for progress bars
    remaining: float
    complete: bool
    checkins: int
    start: dt.date
    deadline: dt.date | None
    days_left: int | None  # including today; 0 once the deadline has passed
    required_per_day: float | None  # None without a deadline or once it has passed
    expected_by_today: float | None  # straight-line pace from start to deadline
    on_track: bool


class ProgressStudyDay(BaseModel):
    day: dt.date
    minutes: int
    upsc_attempts: int


class ProgressSubjectMinutes(BaseModel):
    subject: str
    minutes: int


class ProgressUpscSubject(BaseModel):
    subject: str
    attempts: int


class ProgressUpscWindow(BaseModel):
    """The owner's UPSC practice attempts in the window, read-only from upsc_practice."""

    attempts: int
    total_score: float
    total_max_score: float
    accuracy_percent: float | None
    subjects: list[ProgressUpscSubject]


class ProgressWeeklyStudy(BaseModel):
    start: dt.date
    end: dt.date
    days: list[ProgressStudyDay]
    total_minutes: int
    subjects: list[ProgressSubjectMinutes]
    upsc: ProgressUpscWindow
