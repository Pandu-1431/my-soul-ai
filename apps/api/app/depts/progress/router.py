"""Progress endpoints under /api/d/progress (items CRUD comes from the kit)."""

from collections import defaultdict
from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.routing import APIRoute
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.deps import CurrentUser, DbSession
from app.depts import kit
from app.depts.progress import logic
from app.depts.progress.schemas import (
    Checkin,
    Goal,
    ProgressGoalCheckinIn,
    ProgressGoalSummary,
    ProgressStudyDay,
    ProgressSubjectMinutes,
    ProgressUpscSubject,
    ProgressUpscWindow,
    ProgressWeeklyStudy,
    StudyLog,
)
from app.models import DepartmentItem, UpscPractice, User

DEPARTMENT = "progress"
PREFIX = f"/api/d/{DEPARTMENT}"
SCAN_LIMIT = 5000

items = kit.items_router(DEPARTMENT, {"goal": Goal, "checkin": Checkin, "study_log": StudyLog})

# Replace the kit's generic delete with one that also removes a goal's check-ins, so
# deleting a goal never leaves orphaned check-ins behind (same path, name and status).
DELETE_NAME = f"{DEPARTMENT}_delete_item"
items.routes[:] = [
    r for r in items.routes if not (isinstance(r, APIRoute) and r.name == DELETE_NAME)
]


def _own_goal(session: Session, user: User, goal_id: int) -> bool:
    goal = session.scalar(
        select(DepartmentItem.id).where(
            DepartmentItem.id == goal_id,
            DepartmentItem.user_id == user.id,
            DepartmentItem.department_id == DEPARTMENT,
            DepartmentItem.kind == "goal",
        )
    )
    return goal is not None


def _check_checkin(session: Session, user: User, data: Any, previous: Any) -> None:
    """A check-in's goal_id must be one of this user's goals. Invalid data is left for
    the kit's own 422; an unchanged goal_id on an edit is not checked again."""
    if not isinstance(data, dict):
        return
    try:
        parsed = Checkin.model_validate(data)
    except ValidationError:
        return
    if isinstance(previous, dict) and parsed.goal_id == previous.get("goal_id"):
        return
    if not _own_goal(session, user, parsed.goal_id):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "goal_id: no such goal")


async def _json_body(request: Request) -> Any:
    if request.method not in {"POST", "PATCH"}:
        return None
    try:
        return await request.json()  # cached by Starlette; the endpoint parses it again
    except ValueError:
        return None


def _guard(
    request: Request,
    body: Annotated[Any, Depends(_json_body)],
    session: DbSession,
    user: CurrentUser,
) -> None:
    """Runs before the kit's item endpoints: check-ins may only point at own goals."""
    if not isinstance(body, dict):
        return
    path = getattr(request.scope.get("route"), "path", "")
    if path == f"{PREFIX}/items" and request.method == "POST":
        if body.get("kind") == "checkin":
            _check_checkin(session, user, body.get("data"), None)
    elif path == f"{PREFIX}/items/{{item_id}}" and request.method == "PATCH":
        if not isinstance(body.get("data"), dict):
            return
        try:
            item_id = int(request.path_params["item_id"])
        except (KeyError, ValueError):
            return
        item = kit.get_item(session, user, DEPARTMENT, item_id)
        if item.kind == "checkin":
            _check_checkin(session, user, {**item.data, **body["data"]}, item.data)


@items.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT, name=DELETE_NAME)
def delete_item(item_id: int, session: DbSession, user: CurrentUser) -> None:
    """Delete one record; deleting a goal also deletes the owner's check-ins for it."""
    item = kit.get_item(session, user, DEPARTMENT, item_id)
    if item.kind == "goal":
        checkins = session.scalars(
            select(DepartmentItem).where(
                DepartmentItem.user_id == user.id,
                DepartmentItem.department_id == DEPARTMENT,
                DepartmentItem.kind == "checkin",
            )
        )
        for c in checkins:
            if c.data.get("goal_id") == item.id:
                session.delete(c)
    session.delete(item)
    session.commit()


def _day(value: object) -> date | None:
    if isinstance(value, str):
        try:
            return date.fromisoformat(value)
        except ValueError:
            return None
    return None


@items.post("/goals/{goal_id}/check-in", status_code=status.HTTP_201_CREATED)
def goal_check_in(
    goal_id: int, body: ProgressGoalCheckinIn, session: DbSession, user: CurrentUser
) -> kit.ItemOut:
    """Record progress on one of the owner's goals (date defaults to today, India time)."""
    goal = kit.get_item(session, user, DEPARTMENT, goal_id)
    if goal.kind != "goal":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Goal not found")
    if goal.status == "archived":
        raise HTTPException(status.HTTP_409_CONFLICT, "This goal is archived")
    day = body.date or logic.today()
    data = Checkin(goal_id=goal.id, value=body.value, date=day).model_dump(mode="json")
    item = DepartmentItem(
        user_id=user.id,
        department_id=DEPARTMENT,
        kind="checkin",
        title=f"{goal.title[:250]}: {body.value:g}",
        body=body.note,
        data=data,
        status="open",
    )
    session.add(item)
    session.commit()
    session.refresh(item)
    return kit.ItemOut.model_validate(item)


@items.get("/goals/summary")
def goals_summary(session: DbSession, user: CurrentUser) -> list[ProgressGoalSummary]:
    """Every goal that is not archived, with progress and the pace needed to finish."""
    on = logic.today()
    goals = kit.list_items(session, user, DEPARTMENT, "goal", limit=SCAN_LIMIT)
    goals = sorted((g for g in goals if g.status != "archived"), key=lambda g: g.id)
    totals: dict[int, float] = defaultdict(float)
    counts: dict[int, int] = defaultdict(int)
    for c in kit.list_items(session, user, DEPARTMENT, "checkin", limit=SCAN_LIMIT):
        goal_id = c.data.get("goal_id")
        if c.status == "archived" or not isinstance(goal_id, int):
            continue
        totals[goal_id] += float(c.data.get("value", 0))
        counts[goal_id] += 1

    summaries: list[ProgressGoalSummary] = []
    for g in goals:
        target = float(g.data.get("target", 1)) or 1.0
        deadline = _day(g.data.get("deadline"))
        start = logic.local_date(g.created_at)
        p = logic.goal_progress(target, totals[g.id], start, deadline, on)
        summaries.append(
            ProgressGoalSummary(
                id=g.id,
                title=g.title,
                unit=str(g.data.get("unit", "")),
                target=target,
                total=p.total,
                percent=p.percent,
                display_percent=p.display_percent,
                remaining=p.remaining,
                complete=p.complete,
                checkins=counts[g.id],
                start=start,
                deadline=deadline,
                days_left=p.days_left,
                required_per_day=p.required_per_day,
                expected_by_today=p.expected_by_today,
                on_track=p.on_track,
            )
        )
    return summaries


@items.get("/study/weekly")
def study_weekly(session: DbSession, user: CurrentUser) -> ProgressWeeklyStudy:
    """Study minutes for the last 7 days (India time), plus the owner's UPSC practice
    attempts in the same window (read-only)."""
    on = logic.today()
    days = logic.window(on)
    logs: list[tuple[date, int, str]] = []
    for item in kit.list_items(session, user, DEPARTMENT, "study_log", limit=SCAN_LIMIT):
        day = _day(item.data.get("date"))
        if item.status == "archived" or day is None:
            continue
        logs.append((day, int(item.data.get("minutes", 0)), str(item.data.get("subject", ""))))
    per_day, subjects = logic.minutes_by_day_and_subject(logs, days)

    start, end = logic.window_utc_bounds(days[0], days[-1])
    practice = session.scalars(
        select(UpscPractice).where(
            UpscPractice.user_id == user.id,
            UpscPractice.created_at >= start,
            UpscPractice.created_at < end,
        )
    ).all()
    attempts_per_day: dict[date, int] = defaultdict(int)
    attempts_per_subject: dict[str, int] = defaultdict(int)
    for attempt in practice:
        attempts_per_day[logic.local_date(attempt.created_at)] += 1
        attempts_per_subject[attempt.subject] += 1
    score = round(sum(a.score for a in practice), 4)
    max_score = round(sum(a.max_score for a in practice), 4)
    upsc_subjects = sorted(attempts_per_subject.items(), key=lambda s: (-s[1], s[0]))
    upsc = ProgressUpscWindow(
        attempts=len(practice),
        total_score=score,
        total_max_score=max_score,
        accuracy_percent=round(100 * score / max_score, 1) if max_score else None,
        subjects=[ProgressUpscSubject(subject=s, attempts=n) for s, n in upsc_subjects],
    )
    study_days = [
        ProgressStudyDay(day=d, minutes=per_day[d], upsc_attempts=attempts_per_day[d]) for d in days
    ]
    return ProgressWeeklyStudy(
        start=days[0],
        end=days[-1],
        days=study_days,
        total_minutes=sum(per_day.values()),
        subjects=[ProgressSubjectMinutes(subject=s, minutes=m) for s, m in subjects],
        upsc=upsc,
    )


router = APIRouter(dependencies=[Depends(_guard)])
router.include_router(items)
