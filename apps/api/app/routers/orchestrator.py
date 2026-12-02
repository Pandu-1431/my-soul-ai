from datetime import date, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from app.deps import CurrentUser, DbSession
from app.models import Department, OrchestrationRun
from app.orchestrator import brief, planner, runner, templates
from app.orchestrator.links import link_label, partners
from app.orchestrator.runner import RunError

router = APIRouter(prefix="/api/orchestrator", tags=["orchestrator"])

Priority = Literal["low", "normal", "high"]


class LinkOut(BaseModel):
    department_id: str
    label: str  # what the two departments exchange
    because: str | None = None  # for suggestions: the plan department it is linked to


class StepOut(BaseModel):
    id: int
    position: int
    department_id: str
    title: str
    instruction: str
    needs_research: bool
    status: str
    output: str | None
    sources: int
    started_at: datetime | None
    finished_at: datetime | None
    receives_from: list[LinkOut] = []  # earlier steps' departments linked to this one


class RunOut(BaseModel):
    id: int
    goal: str
    options: dict[str, object]
    plan_method: str
    status: str
    result: str | None
    ai_connected: bool
    created_at: datetime
    finished_at: datetime | None
    steps: list[StepOut]
    suggested: list[LinkOut] = []  # linked departments not in the plan yet


class TemplateOut(BaseModel):
    id: str
    name: str
    description: str
    departments: list[str]


class RunSummary(BaseModel):
    id: int
    goal: str
    status: str
    created_at: datetime


class PlanIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    goal: str = Field(min_length=1, max_length=planner.MAX_GOAL_CHARS)
    departments: list[str] = Field(default_factory=list, max_length=planner.MAX_STEPS)
    research: bool = False
    priority: Priority = "normal"
    deadline: date | None = None
    template: str | None = Field(default=None, max_length=40)
    pause_between_steps: bool = False


class StepAdd(BaseModel):
    model_config = ConfigDict(extra="forbid")

    department_id: str = Field(max_length=40)
    instruction: str | None = Field(default=None, min_length=1, max_length=2000)


class ContinueIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    stop: bool = False  # true: skip the remaining steps and answer with what is done


class RememberOut(BaseModel):
    approval_id: int


class StepPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    instruction: str | None = Field(default=None, min_length=1, max_length=2000)
    skip: bool | None = None


def _refused(error: RunError) -> HTTPException:
    return HTTPException(error.status_code, str(error))


def _out(session: DbSession, run: OrchestrationRun) -> RunOut:
    steps = runner.steps_of(session, run.id)
    outs: list[StepOut] = []
    for step in steps:
        out = StepOut.model_validate(step, from_attributes=True)
        earlier = [e.department_id for e in steps if e.position < step.position]
        out.receives_from = [
            LinkOut(department_id=d, label=label)
            for d in dict.fromkeys(earlier)
            if (label := link_label(step.department_id, d))
        ]
        outs.append(out)
    in_plan = {s.department_id for s in steps if s.status != "skipped"}
    suggested: dict[str, LinkOut] = {}
    for department in sorted(in_plan):
        for partner, label in partners(department).items():
            if partner not in in_plan and partner not in suggested:
                suggested[partner] = LinkOut(department_id=partner, label=label, because=department)
    return RunOut(
        id=run.id,
        goal=run.goal,
        options=run.options,
        plan_method=run.plan_method,
        status=run.status,
        result=run.result,
        ai_connected=run.ai_connected,
        created_at=run.created_at,
        finished_at=run.finished_at,
        steps=outs,
        suggested=list(suggested.values()) if run.status == "planned" else [],
    )


@router.get("/templates")
def list_templates() -> list[TemplateOut]:
    return [
        TemplateOut(
            id=t.id, name=t.name, description=t.description, departments=[s[0] for s in t.steps]
        )
        for t in templates.TEMPLATES
    ]


@router.post("/runs", status_code=status.HTTP_201_CREATED)
def plan_run(body: PlanIn, session: DbSession, user: CurrentUser) -> RunOut:
    """Plan a goal into department steps. Nothing runs until the owner executes the run."""
    goal = body.goal.strip()
    if not goal:
        raise HTTPException(422, "Goal cannot be empty")
    template = templates.BY_ID.get(body.template) if body.template else None
    if body.template and template is None:
        raise HTTPException(422, "Unknown template")
    if template and body.departments:
        raise HTTPException(422, "Choose a template or departments, not both")
    departments = list(session.scalars(select(Department).order_by(Department.sort_order)))
    unknown = set(body.departments) - {d.id for d in departments}
    if unknown:
        raise HTTPException(422, f"Unknown departments: {', '.join(sorted(unknown))}")
    session.commit()  # no transaction held open during the AI planning call
    if template:
        steps, method = templates.steps_for(template, goal, body.research), "template"
    else:
        steps, method = planner.plan(goal, departments, body.departments, body.research)
    options: dict[str, object] = {
        "departments": body.departments,
        "template": body.template,
        "pause_between_steps": body.pause_between_steps,
        "research": body.research,
        "priority": body.priority,
        "deadline": body.deadline.isoformat() if body.deadline else None,
    }
    run = runner.create_run(session, user, goal, steps, method, options)
    return _out(session, run)


@router.get("/runs")
def list_runs(
    session: DbSession, user: CurrentUser, limit: Annotated[int, Query(ge=1, le=100)] = 30
) -> list[RunSummary]:
    rows = session.scalars(
        select(OrchestrationRun)
        .where(OrchestrationRun.user_id == user.id)
        .order_by(OrchestrationRun.id.desc())
        .limit(limit)
    )
    return [
        RunSummary(id=r.id, goal=r.goal, status=r.status, created_at=r.created_at) for r in rows
    ]


@router.get("/runs/{run_id}")
def get_run(run_id: int, session: DbSession, user: CurrentUser) -> RunOut:
    try:
        return _out(session, runner.get_run(session, user, run_id))
    except RunError as error:
        raise _refused(error) from error


@router.patch("/runs/{run_id}/steps/{step_id}")
def patch_step(
    run_id: int, step_id: int, body: StepPatch, session: DbSession, user: CurrentUser
) -> StepOut:
    try:
        step = runner.edit_step(session, user, run_id, step_id, body.instruction, body.skip)
    except RunError as error:
        raise _refused(error) from error
    return StepOut.model_validate(step, from_attributes=True)


@router.post("/runs/{run_id}/execute")
def execute_run(run_id: int, session: DbSession, user: CurrentUser) -> RunOut:
    try:
        return _out(session, runner.execute(session, user, run_id))
    except RunError as error:
        raise _refused(error) from error


@router.post("/runs/{run_id}/cancel")
def cancel_run(run_id: int, session: DbSession, user: CurrentUser) -> RunOut:
    try:
        return _out(session, runner.cancel(session, user, run_id))
    except RunError as error:
        raise _refused(error) from error


@router.post("/runs/{run_id}/steps", status_code=status.HTTP_201_CREATED)
def add_step(run_id: int, body: StepAdd, session: DbSession, user: CurrentUser) -> StepOut:
    try:
        step = runner.add_step(session, user, run_id, body.department_id, body.instruction)
    except RunError as error:
        raise _refused(error) from error
    return StepOut.model_validate(step, from_attributes=True)


@router.post("/runs/{run_id}/remember", status_code=status.HTTP_201_CREATED)
def remember_run(run_id: int, session: DbSession, user: CurrentUser) -> RememberOut:
    """Propose saving the outcome as a memory. It appears in Approvals; nothing is saved yet."""
    try:
        return RememberOut(approval_id=runner.propose_memory(session, user, run_id).id)
    except RunError as error:
        raise _refused(error) from error


@router.post("/runs/{run_id}/continue")
def continue_run(run_id: int, body: ContinueIn, session: DbSession, user: CurrentUser) -> RunOut:
    """Decide for a paused run: carry on with the next step, or stop here."""
    try:
        return _out(session, runner.resume(session, user, run_id, body.stop))
    except RunError as error:
        raise _refused(error) from error


@router.post("/brief")
def daily_brief(session: DbSession, user: CurrentUser) -> RunOut:
    """Today's brief as a planned run (the same run is returned if it already exists)."""
    return _out(session, brief.get_or_create(session, user, date.today()))
