from datetime import date, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from app.deps import CurrentUser, DbSession
from app.models import Department, OrchestrationRun
from app.orchestrator import planner, runner
from app.orchestrator.runner import RunError

router = APIRouter(prefix="/api/orchestrator", tags=["orchestrator"])

Priority = Literal["low", "normal", "high"]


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


class StepPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    instruction: str | None = Field(default=None, min_length=1, max_length=2000)
    skip: bool | None = None


def _refused(error: RunError) -> HTTPException:
    return HTTPException(error.status_code, str(error))


def _out(session: DbSession, run: OrchestrationRun) -> RunOut:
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
        steps=[
            StepOut.model_validate(s, from_attributes=True)
            for s in runner.steps_of(session, run.id)
        ],
    )


@router.post("/runs", status_code=status.HTTP_201_CREATED)
def plan_run(body: PlanIn, session: DbSession, user: CurrentUser) -> RunOut:
    """Plan a goal into department steps. Nothing runs until the owner executes the run."""
    goal = body.goal.strip()
    if not goal:
        raise HTTPException(422, "Goal cannot be empty")
    departments = list(session.scalars(select(Department).order_by(Department.sort_order)))
    unknown = set(body.departments) - {d.id for d in departments}
    if unknown:
        raise HTTPException(422, f"Unknown departments: {', '.join(sorted(unknown))}")
    session.commit()  # no transaction held open during the AI planning call
    steps, method = planner.plan(goal, departments, body.departments, body.research)
    options: dict[str, object] = {
        "departments": body.departments,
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
