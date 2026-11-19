"""UPSC endpoints, matching the prototype's /upsc/* routes."""

import re
from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, Query, status

from app.deps import CurrentUser, DbSession
from app.upsc import records
from app.upsc.analytics import analytics_summary, progress_summary
from app.upsc.planner import build_daily_schedule, build_study_plan
from app.upsc.schemas import PracticeIn, RevisionIn, TopicIn

router = APIRouter(prefix="/api/upsc", tags=["upsc"])

HHMM = re.compile(r"(?:[01]\d|2[0-3]):[0-5]\d")


@router.post("/practice", status_code=status.HTTP_201_CREATED)
def record_practice(body: PracticeIn, session: DbSession, user: CurrentUser) -> dict[str, Any]:
    practice_id = records.record_practice(session, user.id, **body.model_dump())
    return {"saved": True, "id": practice_id}


@router.post("/topics")
def update_topic(body: TopicIn, session: DbSession, user: CurrentUser) -> dict[str, Any]:
    records.update_topic(session, user.id, **body.model_dump())
    return {"saved": True}


@router.post("/revisions", status_code=status.HTTP_201_CREATED)
def schedule_revision(body: RevisionIn, session: DbSession, user: CurrentUser) -> dict[str, Any]:
    revision_id = records.schedule_revision(session, user.id, **body.model_dump())
    return {"saved": True, "id": revision_id}


@router.post("/revisions/{revision_id}/complete")
def complete_revision(revision_id: int, session: DbSession, user: CurrentUser) -> dict[str, Any]:
    if not records.complete_revision(session, user.id, revision_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pending revision not found")
    return {"completed": True}


@router.get("/progress")
def progress(session: DbSession, user: CurrentUser) -> dict[str, Any]:
    return progress_summary(session, user.id)


@router.get("/analytics")
def analytics(session: DbSession, user: CurrentUser) -> dict[str, Any]:
    return analytics_summary(session, user.id)


@router.get("/study-plan")
def study_plan(
    session: DbSession, user: CurrentUser, limit: Annotated[int, Query(ge=1, le=50)] = 10
) -> dict[str, Any]:
    return build_study_plan(session, user.id, limit=limit)


@router.get("/daily-schedule")
def daily_schedule(
    session: DbSession,
    user: CurrentUser,
    start_time: Annotated[str, Query(pattern=HHMM.pattern)] = "06:00",
    study_minutes: Annotated[int, Query(ge=30, le=720)] = 180,
    break_minutes: Annotated[int, Query(ge=0, le=60)] = 10,
) -> dict[str, Any]:
    return build_daily_schedule(
        session,
        user.id,
        start_time=start_time,
        study_minutes=study_minutes,
        break_minutes=break_minutes,
    )
