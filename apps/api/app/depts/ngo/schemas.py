"""NGO record kinds and response shapes.

Event times without a timezone are taken as India time (Vizag). Money and hours are
`Decimal` (never float) and stored in `department_items.data` as decimal strings.
Volunteer personal data (dob, guardian, blood group...) is the owner's own record:
it stays in their rows and is never sent to the AI.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from app.depts.kit import ItemOut
from app.depts.ngo.clock import INDIA

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Skill = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
Phone = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=30, pattern=r"^[0-9+()\-\s]*$")
]
ItemId = Annotated[int, Field(ge=1)]
Money = Annotated[Decimal, Field(ge=0, max_digits=14, decimal_places=2)]
Amount = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]
Count = Annotated[int, Field(ge=0, le=10_000_000)]
Hours = Annotated[Decimal, Field(gt=0, le=72, max_digits=4, decimal_places=2)]
LongText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]
Slug = Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9_]{0,59}$")]
Url = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500, pattern=r"^https://")]
Email = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=200, pattern=r"^[^@\s]+@[^@\s]+$")
]

EventType = Literal["beach_cleanup", "blood_camp", "awareness", "other"]
Stage = Literal["applied", "onboarded", "active", "inactive", "exited"]
BloodGroup = Literal["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
Verdict = Literal["go", "caution", "no-go"]
Rag = Literal["green", "amber", "red"]
LegalForm = Literal["trust", "society", "section8"]
Phase = Literal["entity", "tax", "identity", "funding", "banking"]
IdType = Literal["PAN", "TAN", "REG", "12A", "80G", "DARPAN", "CSR1", "FCRA", "GST"]
Frequency = Literal["monthly", "quarterly", "yearly", "once", "relative"]
AppliesTo = Literal["trust", "society", "section8", "tds", "fcra"]
Level = Literal["goal", "outcome", "output"]
OutputField = Literal[
    "waste_kg",
    "plastic_kg",
    "bags",
    "km_cleaned",
    "donors_registered",
    "donors_deferred",
    "units_collected",
    "participants",
]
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
    # Lifecycle, consent and safety (all optional; older records have none of these)
    email: Email | None = None
    dob: date | None = None
    guardian_name: Text | None = None
    guardian_consent_on: date | None = None
    emergency_contact: Text | None = None
    blood_group: BloodGroup | None = None
    last_donation_on: date | None = None
    sex: Literal["f", "m", "x"] | None = None
    stage: Stage = "active"
    consent_version: (
        Annotated[str, StringConstraints(strip_whitespace=True, max_length=30)] | None
    ) = None
    consent_on: date | None = None
    safeguarding_trained_on: date | None = None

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


class EventOutputs(BaseModel):
    """Measured results, logged after the event. Every field is optional."""

    model_config = ConfigDict(extra="forbid")

    waste_kg: Amount | None = None
    plastic_kg: Amount | None = None
    bags: Count | None = None
    km_cleaned: Amount | None = None
    donors_registered: Count | None = None
    donors_deferred: Count | None = None
    units_collected: Count | None = None
    participants: Count | None = None
    pre_avg: Amount | None = None
    post_avg: Amount | None = None
    max_score: Amount | None = None

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if self.plastic_kg is not None and self.waste_kg is not None:
            if self.plastic_kg > self.waste_kg:
                raise ValueError("plastic_kg cannot exceed waste_kg")
        if self.donors_deferred is not None and self.donors_registered is not None:
            if self.donors_deferred > self.donors_registered:
                raise ValueError("donors_deferred cannot exceed donors_registered")
        if self.max_score is not None:
            for name in ("pre_avg", "post_avg"):
                value = getattr(self, name)
                if value is not None and value > self.max_score:
                    raise ValueError(f"{name} cannot exceed max_score")
        return self


class Permission(BaseModel):
    model_config = ConfigDict(extra="forbid")

    authority: Text
    status: Literal["needed", "applied", "granted", "refused"] = "needed"
    ref: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] | None = None


class ChecklistItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item: Text
    done: bool = False


class Event(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: EventType
    location: Text
    starts_at: datetime
    hours: Decimal = Field(gt=0, le=72, max_digits=4, decimal_places=2)
    needed: int = Field(ge=1, le=10_000)
    volunteer_ids: list[ItemId] = Field(default_factory=list, max_length=10_000)
    programme_id: ItemId | None = None
    outputs: EventOutputs | None = None
    permissions: list[Permission] = Field(default_factory=list, max_length=30)
    checklist: list[ChecklistItem] = Field(default_factory=list, max_length=50)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lon: float | None = Field(default=None, ge=-180, le=180)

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


class Attendance(BaseModel):
    """One volunteer at one event. hours overrides the event's hours when set."""

    model_config = ConfigDict(extra="forbid")

    event_id: ItemId
    volunteer_id: ItemId
    checked_in: bool = False
    hours: Hours | None = None


class SetupStep(BaseModel):
    """One step of the registration roadmap; done once filed_on is recorded."""

    model_config = ConfigDict(extra="forbid")

    step_key: Slug
    phase: Phase
    authority: Text
    documents: list[Text] = Field(default_factory=list, max_length=30)
    depends_on: list[Slug] = Field(default_factory=list, max_length=20)
    fee_estimate: Money | None = None
    filed_on: date | None = None
    reference_no: (
        Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] | None
    ) = None
    source_url: Url | None = None
    description: LongText | None = None
    order: int = Field(default=0, ge=0, le=1000)


class StatutoryId(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id_type: IdType
    number: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
    issued_on: date | None = None
    valid_until: date | None = None
    provisional: bool = False

    @model_validator(mode="after")
    def _dates(self) -> Self:
        if self.issued_on and self.valid_until and self.valid_until < self.issued_on:
            raise ValueError("valid_until cannot be before issued_on")
        return self


Weight = Annotated[int, Field(ge=0, le=10)]
Score = Annotated[int, Field(ge=1, le=5)]


class FormWeights(BaseModel):
    """How much each criterion matters to the owner (0 = ignore, 10 = decisive)."""

    model_config = ConfigDict(extra="forbid")

    credibility: Weight = 0
    cost: Weight = 0
    flexibility: Weight = 0
    change: Weight = 0
    compliance: Weight = 0


class LegalFormChoice(BaseModel):
    model_config = ConfigDict(extra="forbid")

    weights: FormWeights
    scores: dict[LegalForm, int]
    chosen: LegalForm
    reasons: LongText | None = None


class DueRule(BaseModel):
    """When an obligation falls due (see compliance.py for how each frequency reads it)."""

    model_config = ConfigDict(extra="forbid")

    month: int | None = Field(default=None, ge=1, le=12)
    day: int | None = Field(default=None, ge=1, le=31)
    dates: list[tuple[Annotated[int, Field(ge=1, le=12)], Annotated[int, Field(ge=1, le=31)]]] = (
        Field(default_factory=list, max_length=12)
    )
    march_due_day: int | None = Field(default=None, ge=1, le=30)
    offset_days: int = Field(default=0, ge=-3660, le=3660)
    offset_months: int = Field(default=0, ge=-120, le=120)
    anchor: Literal["agm", "12A", "80G", "FCRA", "CSR1", "REG"] | None = None
    on: date | None = None


class Filing(BaseModel):
    model_config = ConfigDict(extra="forbid")

    due: date
    filed_on: date
    ack_no: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] | None = None


class Obligation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: Slug
    law_ref: Text
    frequency: Frequency
    due_rule: DueRule
    applies_to: list[AppliesTo] = Field(default_factory=list, max_length=5)
    source_url: Url | None = None
    filings: list[Filing] = Field(default_factory=list, max_length=500)

    @model_validator(mode="after")
    def _rule_fits(self) -> Self:
        rule, freq = self.due_rule, self.frequency
        ok = {
            "monthly": rule.day is not None,
            "quarterly": len(rule.dates) == 4,
            "yearly": rule.month is not None and rule.day is not None,
            "once": rule.on is not None,
            "relative": rule.anchor is not None,
        }[freq]
        if not ok:
            raise ValueError(f"due_rule does not fit frequency {freq}")
        return self


class Programme(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Text
    event_type: EventType | None = None
    schedule_vii_item: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)] | (
        None
    ) = None
    sdgs: list[Annotated[int, Field(ge=1, le=17)]] = Field(default_factory=list, max_length=17)
    problem: LongText | None = None
    long_term_goal: LongText | None = None
    assumptions: list[Text] = Field(default_factory=list, max_length=30)


class Indicator(BaseModel):
    model_config = ConfigDict(extra="forbid")

    programme_id: ItemId
    level: Level
    statement: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)
    ]
    unit: Annotated[str, StringConstraints(strip_whitespace=True, max_length=40)] = ""
    baseline: Decimal = Field(max_digits=14, decimal_places=2)
    target: Decimal = Field(max_digits=14, decimal_places=2)
    baseline_date: date | None = None
    target_date: date
    means_of_verification: LongText | None = None
    source: Literal["manual", "event_outputs"] = "manual"
    source_field: OutputField | None = None

    @model_validator(mode="after")
    def _sane(self) -> Self:
        if self.target == self.baseline:
            raise ValueError("target must differ from baseline")
        if self.baseline_date and self.target_date <= self.baseline_date:
            raise ValueError("target_date must be after baseline_date")
        if self.source == "event_outputs" and self.source_field is None:
            raise ValueError("source_field is required when source is event_outputs")
        return self


class IndicatorReading(BaseModel):
    model_config = ConfigDict(extra="forbid")

    indicator_id: ItemId
    value: Decimal = Field(max_digits=14, decimal_places=2)
    on: date


KINDS: dict[str, type[BaseModel]] = {
    "volunteer": Volunteer,
    "event": Event,
    "csr_proposal": CsrProposal,
    "attendance": Attendance,
    "setup_step": SetupStep,
    "statutory_id": StatutoryId,
    "legal_form_choice": LegalFormChoice,
    "obligation": Obligation,
    "programme": Programme,
    "indicator": Indicator,
    "indicator_reading": IndicatorReading,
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


class NgoResults(BaseModel):
    """Totals of measured outputs over past events (null = nothing logged)."""

    events_with_outputs: int
    waste_kg: Decimal | None
    plastic_kg: Decimal | None
    bags: int | None
    km_cleaned: Decimal | None
    donors_registered: int | None
    donors_deferred: int | None
    units_collected: int | None
    participants: int | None
    kg_per_volunteer_hour: Decimal | None = Field(
        description="waste_kg / attended hours, over events with both"
    )
    plastic_share_pct: Decimal | None
    deferral_rate_pct: Decimal | None
    collection_rate_pct: Decimal | None
    average_gain: Decimal | None = Field(description="Mean normalised gain of awareness sessions")


class NgoImpact(BaseModel):
    events_held: int = Field(description="Events whose start time is in the past")
    volunteer_hours: Decimal = Field(description="Sum of hours x assigned volunteers, past events")
    attended_hours: Decimal = Field(description="Checked-in hours, past events with attendance")
    held_by_type: dict[str, int]
    volunteers: int
    upcoming_events: int
    upcoming_with_shortfall: list[NgoEventGap] = Field(description="Soonest first")
    results: NgoResults


# Attendance and volunteer metrics


class NgoAttendanceEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    volunteer_id: ItemId
    checked_in: bool
    hours: Hours | None = None


class NgoAttendanceIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entries: list[NgoAttendanceEntry] = Field(min_length=1, max_length=1000)

    @field_validator("entries")
    @classmethod
    def _unique(cls, entries: list[NgoAttendanceEntry]) -> list[NgoAttendanceEntry]:
        _unique_ids([e.volunteer_id for e in entries])
        return entries


class NgoAttendanceRow(BaseModel):
    volunteer_id: int
    name: str
    recorded: bool
    checked_in: bool
    hours: Decimal | None = Field(description="Override; null means the event's hours")


class NgoEventResults(BaseModel):
    event_id: int
    assigned: int
    checked_in: int
    attended_hours: Decimal
    show_rate_pct: Decimal | None
    attendance: list[NgoAttendanceRow]
    outputs: EventOutputs | None
    kg_per_volunteer_hour: Decimal | None
    plastic_share_pct: Decimal | None
    deferral_rate_pct: Decimal | None
    collection_rate_pct: Decimal | None
    normalised_gain: Decimal | None


class NgoVolunteerMetrics(BaseModel):
    volunteers: int
    by_stage: dict[str, int]
    minors: int = Field(description="Under 18 today (by date of birth)")
    missing_consent: int
    missing_emergency_contact: int
    attended_hours: Decimal
    show_rate_pct: Decimal | None = Field(
        description="Checked in / assigned over past events with attendance recorded"
    )
    active_current_90d: int
    active_previous_90d: int
    retention_90d_pct: Decimal | None


# Conditions (weather go/no-go)


class NgoConditions(BaseModel):
    event_id: int
    status: Literal["ok", "unavailable", "out_of_range"]
    message: str
    day: date
    verdict: Verdict | None
    reasons: list[str]
    precipitation_probability_max: float | None
    temperature_max: float | None
    uv_index_max: float | None
    wave_height_max: float | None
    lat: float | None
    lon: float | None
    approximate_location: bool
    attribution: str


AiSource = Literal["ai", "mock", "unavailable"]


class NgoText(BaseModel):
    text: str
    source: AiSource = Field(description="ai: connected AI; mock/unavailable: built-in text")


# Setup navigator


class NgoStepState(BaseModel):
    step: ItemOut
    state: Literal["done", "ready", "blocked"]
    blocked_by: list[str]


class NgoStatutoryState(BaseModel):
    item: ItemOut
    days_to_expiry: int | None
    renew_by: date | None = Field(description="12A/80G: valid_until minus 6 months")
    state: Literal["no_expiry", "ok", "renew_soon", "expiring", "expired"]


class NgoRoadmap(BaseModel):
    steps: list[NgoStepState]
    done: int
    total: int
    progress_pct: int
    statutory_ids: list[NgoStatutoryState]
    legal_form: ItemOut | None


class NgoFormScoreIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    weights: FormWeights
    save: bool = False
    chosen: LegalForm | None = Field(default=None, description="Override the top score when saving")
    reasons: LongText | None = None


class NgoFormScoreOut(BaseModel):
    scores: dict[str, int]
    best: list[str] = Field(description="Highest total (more than one on a tie)")
    criteria: dict[str, dict[str, int]] = Field(description="Static 1-5 scores per criterion")
    saved: ItemOut | None


# Compliance calendar

ComplianceState = Literal["overdue", "due_soon", "upcoming", "filed"]


class NgoOccurrence(BaseModel):
    obligation_id: int
    code: str
    title: str
    law_ref: str
    source_url: str | None
    frequency: str
    period: str
    due: date
    days_left: int
    state: ComplianceState
    filed_on: date | None
    ack_no: str | None
    provisional: bool = Field(description="Due date depends on an AGM not yet recorded as held")


class NgoCalendar(BaseModel):
    fy: int
    fy_label: str
    today: date
    occurrences: list[NgoOccurrence]


class NgoFiledIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    due: date
    filed_on: date | None = Field(description="null removes the filing record")
    ack_no: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] | None = None


# Theory of Change and logframe


class NgoIndicatorRow(BaseModel):
    indicator: ItemOut
    actual: Decimal | None
    progress_pct: Decimal | None = Field(description="Raw, may be below 0 or above 100")
    progress_display_pct: Decimal | None = Field(description="Clamped 0-100")
    expected_pct: Decimal
    rag: Rag | None
    readings: int


class NgoLogframe(BaseModel):
    programme: ItemOut
    rows: list[NgoIndicatorRow] = Field(description="Ordered goal, outcome, output")


class TocIndicatorDraft(BaseModel):
    level: Level
    statement: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)
    ]
    unit: Annotated[str, StringConstraints(strip_whitespace=True, max_length=40)] = ""
    means_of_verification: Annotated[str, StringConstraints(max_length=500)] = ""


class TocDraft(BaseModel):
    """What the AI may propose: statements only; baselines and targets come from the owner."""

    outcomes: list[Annotated[str, StringConstraints(min_length=1, max_length=500)]] = Field(
        max_length=10
    )
    indicators: list[TocIndicatorDraft] = Field(max_length=20)
    assumptions: list[Annotated[str, StringConstraints(min_length=1, max_length=300)]] = Field(
        default_factory=list, max_length=10
    )


class NgoTocDraftOut(BaseModel):
    source: Literal["ai", "example"]
    draft: TocDraft
    note: str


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
