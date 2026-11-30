import datetime as dt
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator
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
