import datetime as dt
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from pydantic_core import PydanticCustomError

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


# OKRs and the weekly scorecard (M9b P1-1)

Area = Literal["upsc", "f9", "ngo", "health", "language", "money", "creative"]
QUARTER_PATTERN = r"^\d{4}-Q[1-4]$"
Quarter = Annotated[str, StringConstraints(strip_whitespace=True, pattern=QUARTER_PATTERN)]
Line = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
Direction = Literal["up", "down"]
KrStatus = Literal["on_track", "at_risk", "off_track"]
MAX_KR_LOG = 500


class Objective(BaseModel):
    """A qualitative quarterly outcome; its key results are `key_result` items."""

    model_config = ConfigDict(extra="forbid")

    quarter: Quarter
    area: Area = "upsc"
    why: str = Field(default="", max_length=2000)


class KrLogEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    date: dt.date
    value: float = Field(ge=-1_000_000_000, le=1_000_000_000)
    note: str = Field(default="", max_length=1000)


class KeyResult(BaseModel):
    """A measurable result. Score = clamp((current - baseline) / (target - baseline), 0, 1);
    for a "down" KR the target is below the baseline."""

    model_config = ConfigDict(extra="forbid")

    objective_id: int = Field(ge=1)
    metric: str = Field(default="", max_length=100)
    baseline: float = Field(ge=-1_000_000_000, le=1_000_000_000)
    target: float = Field(ge=-1_000_000_000, le=1_000_000_000)
    current: float = Field(ge=-1_000_000_000, le=1_000_000_000)
    direction: Direction = "up"
    weight: int = Field(default=1, ge=1, le=5)
    confidence: int = Field(default=5, ge=1, le=10)
    log: list[KrLogEntry] = Field(default_factory=list, max_length=MAX_KR_LOG)

    @model_validator(mode="after")
    def target_differs_and_matches_direction(self) -> "KeyResult":
        if self.target == self.baseline:
            raise PydanticCustomError("target_equals_baseline", "target must differ from baseline")
        if (self.direction == "up") != (self.target > self.baseline):
            raise PydanticCustomError(
                "direction_mismatch",
                "direction 'up' needs target above baseline; 'down' needs it below",
            )
        return self


class WeeklyReview(BaseModel):
    """A Sunday review. `numbers` is the snapshot from the draft (study minutes etc.)."""

    model_config = ConfigDict(extra="forbid")

    week_start: dt.date
    wins: list[Line] = Field(default_factory=list, max_length=20)
    misses: list[Line] = Field(default_factory=list, max_length=20)
    lessons: list[Line] = Field(default_factory=list, max_length=20)
    big3_next: list[Line] = Field(default_factory=list, max_length=3)
    energy_avg: float | None = Field(default=None, ge=1, le=5)
    mood: str = Field(default="", max_length=100)
    numbers: dict[str, float | None] = Field(default_factory=dict, max_length=30)
    execution_pct: float | None = Field(default=None, ge=0, le=100)


class KrUpdateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current: float = Field(ge=-1_000_000_000, le=1_000_000_000)
    note: str = Field(default="", max_length=1000)
    date: dt.date | None = None  # default: today (India time)


class KrSummary(BaseModel):
    id: int
    title: str
    metric: str
    baseline: float
    target: float
    current: float
    direction: Direction
    weight: int
    confidence: int
    score: float  # 0..1
    status: KrStatus


class ObjectiveSummary(BaseModel):
    id: int
    title: str
    area: str
    why: str
    status_label: str  # the item's status (open/done/archived)
    score: float | None  # weighted mean of KR scores; None without key results
    status: KrStatus | None
    key_results: list[KrSummary]


class OkrSummary(BaseModel):
    quarter: str
    start: dt.date
    end: dt.date
    days_total: int
    days_left: int  # including today; 0 once the quarter has ended
    elapsed: float  # e = (today - start + 1) / (end - start + 1), clamped to 0..1
    score: float | None  # mean of objective scores
    objectives: list[ObjectiveSummary]


class WeeklyNumbers(BaseModel):
    tasks_planned: int
    tasks_done: int
    execution_pct: float | None  # done / planned * 100; None when nothing was planned
    habit_rate: float | None  # sum(min(this_week, target)) / sum(target) * 100
    study_minutes: int
    deep_work_hours: float  # actual minutes of deep + study time blocks / 60
    card_reviews: int
    card_retention: float | None  # reviews with q >= 3 / all reviews this week * 100


class WeeklyDraft(BaseModel):
    week_start: dt.date
    week_end: dt.date
    numbers: WeeklyNumbers
    questions: list[str]
    big3: list[str]
    ai: bool
    notice: str | None


class AiReviewPrompts(BaseModel):
    """What the AI must return for the weekly draft."""

    questions: list[Annotated[str, StringConstraints(max_length=300)]] = Field(max_length=5)
    big3: list[Annotated[str, StringConstraints(max_length=300)]] = Field(max_length=3)


class WeeklyReviewIn(WeeklyReview):
    title: str = Field(default="", max_length=300)


class RememberIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class ProposedAction(BaseModel):
    approval_id: int
    status: str
    action_type: str
