import datetime as dt
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)
from pydantic_core import PydanticCustomError

from app.depts.daily_life import logic

Tag = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
Priority = Literal["low", "medium", "high"]


# Record kinds (the `data` of each department item)


class Task(BaseModel):
    """`due_at` on the item is the deadline; status open -> done."""

    model_config = ConfigDict(extra="forbid")

    priority: Priority = "medium"
    tags: list[Tag] = Field(default_factory=list, max_length=20)


class Habit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_per_week: int = Field(ge=1, le=7)
    checkins: list[dt.date] = Field(default_factory=list, max_length=4000)

    @field_validator("checkins")
    @classmethod
    def unique_sorted_not_future(cls, value: list[dt.date]) -> list[dt.date]:
        today = logic.today()
        future = sorted(d for d in set(value) if d > today)
        if future:
            # A custom error keeps the 422 detail JSON-serialisable (no exception in ctx).
            raise PydanticCustomError(
                "future_checkin",
                "Check-ins cannot be after today ({today}): {days}",
                {"today": today.isoformat(), "days": ", ".join(d.isoformat() for d in future)},
            )
        return sorted(set(value))


class Reminder(BaseModel):
    """`due_at` on the item is when to be reminded."""

    model_config = ConfigDict(extra="forbid")


# Responses


class DailyHabitStreak(BaseModel):
    id: int
    title: str
    target_per_week: int
    current_streak: int
    checked_in_today: bool
    last_checkin: dt.date | None
    week_start: dt.date
    week_end: dt.date
    this_week: int
    target_met: bool


class DailyTodayTask(BaseModel):
    id: int
    title: str
    priority: Priority
    tags: list[str]
    due_at: dt.datetime
    overdue: bool


class DailyTodayReminder(BaseModel):
    id: int
    title: str
    body: str
    due_at: dt.datetime


class DailyTodayOut(BaseModel):
    day: dt.date
    tasks: list[DailyTodayTask]
    reminders: list[DailyTodayReminder]
    habits: list[DailyHabitStreak]


class DailyPlanStep(BaseModel):
    task_id: int
    title: str
    priority: Priority
    due_at: dt.datetime | None


class DailyPlanOut(BaseModel):
    day: dt.date
    steps: list[DailyPlanStep]
    summary: str
    ai: bool  # False: deterministic order (mock AI, outage or unusable AI answer)


class AiPlan(BaseModel):
    """What the AI must return: every task id exactly once, in the suggested order."""

    order: list[int]
    summary: str = Field(default="", max_length=1000)


# Time-blocking, time audit and energy (M9b P1-2)

Category = Literal["deep", "study", "shallow", "health", "admin", "break", "creative"]
CATEGORIES: tuple[Category, ...] = (
    "deep", "study", "shallow", "health", "admin", "break", "creative",
)  # fmt: skip
HHMM = Annotated[str, StringConstraints(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")]


class TimeBlock(BaseModel):
    """A planned block on one day. Blocks never cross midnight and never overlap on the
    same date (touching edges such as 10:00-11:00 and 11:00-12:00 are fine)."""

    model_config = ConfigDict(extra="forbid")

    date: dt.date
    start: HHMM
    end: HHMM
    category: Category
    task_id: int | None = Field(default=None, ge=1)
    actual_min: int | None = Field(default=None, ge=0, le=1440)
    done: bool = False

    @model_validator(mode="after")
    def end_after_start(self) -> "TimeBlock":
        if self.end <= self.start:  # zero-padded HH:MM compares like times
            raise PydanticCustomError(
                "end_before_start", "end must be after start on the same day (no midnight)"
            )
        return self


class EnergyLog(BaseModel):
    """Sleep, energy and activity for one day. Reference bands only, not medical advice."""

    model_config = ConfigDict(extra="forbid")

    date: dt.date
    sleep_h: float = Field(ge=0, le=24)
    sleep_quality: int = Field(ge=1, le=5)
    energy_am: int = Field(ge=1, le=5)
    energy_pm: int = Field(ge=1, le=5)
    moderate_min: int = Field(default=0, ge=0, le=1440)
    vigorous_min: int = Field(default=0, ge=0, le=1440)
    steps: int | None = Field(default=None, ge=0, le=200_000)


class BlockOut(BaseModel):
    id: int
    title: str
    date: dt.date
    start: str
    end: str
    category: Category
    task_id: int | None
    planned_min: int
    actual_min: int | None
    done: bool


class SuggestIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    date: dt.date | None = None  # default: today (India time)
    day_start: HHMM = "06:00"
    day_end: HHMM = "22:00"

    @model_validator(mode="after")
    def end_after_start(self) -> "SuggestIn":
        if self.day_end <= self.day_start:
            raise PydanticCustomError("end_before_start", "day_end must be after day_start")
        return self


class SuggestedBlock(BaseModel):
    start: str
    end: str
    category: Category
    task_id: int | None
    title: str


class SuggestOut(BaseModel):
    date: dt.date
    blocks: list[SuggestedBlock]  # a draft: nothing is saved
    unscheduled: list[int]  # task ids that did not fit
    summary: str
    ai: bool


class AiBlockOrder(BaseModel):
    """What the AI must return: every scheduled task id exactly once."""

    order: list[int]


class CategoryMinutes(BaseModel):
    category: Category
    planned_min: int
    actual_min: int


class AuditDay(BaseModel):
    date: dt.date
    planned_min: int
    actual_min: int


class TimeAudit(BaseModel):
    week_start: dt.date
    week_end: dt.date
    categories: list[CategoryMinutes]
    days: list[AuditDay]
    total_planned: int
    total_actual: int
    recorded_blocks: int  # blocks with an actual time entered
    adherence: float | None  # sum(min(actual, planned)) / sum(planned), recorded blocks only
    deep_ratio: float | None  # (deep + study) / total planned


class EnergyDay(BaseModel):
    date: dt.date
    sleep_h: float
    sleep_quality: int
    energy_am: int
    energy_pm: int
    activity_min: int


class EnergyWeekly(BaseModel):
    week_start: dt.date
    week_end: dt.date
    days: list[EnergyDay]
    logged_days: int
    sleep_total: float
    sleep_avg: float | None
    sleep_debt: float  # max(0, 7.5 * n - sum(sleep_h))
    moderate_min: int
    vigorous_min: int
    activity_min: int  # moderate + 2 * vigorous
    who_target_met: bool  # activity_min >= 150
    energy_am_avg: float | None
    energy_pm_avg: float | None
    disclaimer: str
