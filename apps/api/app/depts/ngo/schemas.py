"""NGO record kinds and response shapes.

Event times without a timezone are taken as India time (Vizag). Money and hours are
`Decimal` (never float) and stored in `department_items.data` as decimal strings.
"""

from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.depts.kit import ItemOut
from app.depts.ngo.clock import INDIA

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Skill = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
Phone = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=30, pattern=r"^[0-9+()\-\s]*$")
]
ItemId = Annotated[int, Field(ge=1)]
Money = Annotated[Decimal, Field(ge=0, max_digits=14, decimal_places=2)]

EventType = Literal["beach_cleanup", "blood_camp", "awareness", "other"]
ProposalStatus = Literal["draft", "submitted", "approved", "declined"]
DraftSource = Literal["ai", "template_mock", "template_unavailable"]


def _unique_ids(ids: list[int]) -> list[int]:
    if len(set(ids)) != len(ids):
        raise ValueError("volunteer_ids must not contain duplicates")
    return ids


class Volunteer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Text
    phone: Phone | None = None
    skills: list[Skill] = Field(default_factory=list, max_length=30)
    available_weekends: bool = False

    @field_validator("skills")
    @classmethod
    def _dedupe_skills(cls, skills: list[str]) -> list[str]:
        """Case-insensitive de-duplication, keeping the first spelling and the order."""
        seen: set[str] = set()
        unique = []
        for skill in skills:
            if skill.casefold() not in seen:
                seen.add(skill.casefold())
                unique.append(skill)
        return unique


class Event(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: EventType
    location: Text
    starts_at: datetime
    hours: Decimal = Field(gt=0, le=72, max_digits=4, decimal_places=2)
    needed: int = Field(ge=1, le=10_000)
    volunteer_ids: list[ItemId] = Field(default_factory=list, max_length=10_000)

    @field_validator("starts_at")
    @classmethod
    def _india_if_naive(cls, value: datetime) -> datetime:
        return value.replace(tzinfo=INDIA) if value.tzinfo is None else value

    _no_duplicates = field_validator("volunteer_ids")(_unique_ids)


class CsrProposal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    company: Text
    ask_amount: Money
    purpose: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    proposal_status: ProposalStatus = "draft"


KINDS: dict[str, type[BaseModel]] = {
    "volunteer": Volunteer,
    "event": Event,
    "csr_proposal": CsrProposal,
}


class NgoAssignIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    volunteer_ids: list[ItemId] = Field(min_length=1, max_length=500)

    _no_duplicates = field_validator("volunteer_ids")(_unique_ids)


class NgoRoster(BaseModel):
    event: ItemOut
    volunteers: list[ItemOut] = Field(description="Assigned volunteers, in assignment order")
    needed: int
    assigned: int
    shortfall: int = Field(description="needed - assigned, never below 0")
    surplus: int = Field(description="assigned - needed, never below 0")


class NgoEventGap(BaseModel):
    event_id: int
    title: str
    type: EventType
    location: str
    starts_at: datetime
    needed: int
    assigned: int
    shortfall: int


class NgoImpact(BaseModel):
    events_held: int = Field(description="Events whose start time is in the past")
    volunteer_hours: Decimal = Field(description="Sum of hours x assigned volunteers, past events")
    held_by_type: dict[str, int]
    volunteers: int
    upcoming_events: int
    upcoming_with_shortfall: list[NgoEventGap] = Field(description="Soonest first")


class NgoCsrDraftIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    company: Text
    ask_amount: Money
    purpose: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class NgoCsrDraftOut(BaseModel):
    proposal: ItemOut
    source: DraftSource = Field(
        description="ai: written by the connected AI; template_*: fill-in-the-blanks template "
        "because the AI is the mock provider or was unavailable"
    )
