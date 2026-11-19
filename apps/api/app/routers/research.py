"""Research endpoints (same inputs and limits as the prototype's /research/* routes).

Every run that found sources is saved as a report with labelled claims (M6c).
"""

from collections.abc import Callable
from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy import delete, select

from app.ai.gateway import GatewayError
from app.brain.routing import route
from app.deps import CurrentUser, DbSession
from app.models import Department, ResearchReport
from app.research import engine
from app.research.sources import Source, SourceProviderError
from app.research.store import report_detail, save_report

router = APIRouter(prefix="/api/research", tags=["research"])

Text = StringConstraints(strip_whitespace=True, min_length=1)


class SourceIn(BaseModel):
    title: Annotated[str, Text, StringConstraints(max_length=200)]
    content: Annotated[str, Text, StringConstraints(max_length=6000)]
    url: str = Field(default="", max_length=1000)


class WithSources(BaseModel):
    question: Annotated[str, Text, StringConstraints(max_length=4000)]
    sources: list[SourceIn] = Field(min_length=1, max_length=5)
    department_id: str | None = Field(default=None, max_length=100)


class Discovery(BaseModel):
    question: Annotated[str, Text, StringConstraints(max_length=300)]
    department_id: str | None = Field(default=None, max_length=100)
    limit: int = Field(default=3, ge=1, le=5, strict=True)


def _department(session: DbSession, question: str, department_id: str | None) -> Department:
    department = session.get(Department, route(question, department_id).department_id)
    if department is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid department")
    # End the read transaction before slow calls to source providers and the AI.
    session.commit()
    return department


def _run(task: Callable[[], engine.Found]) -> engine.Found:
    try:
        return task()
    except ValueError as error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error)) from error
    except SourceProviderError as error:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Source discovery unavailable") from error
    except GatewayError as error:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "AI provider unavailable"
        ) from error


def _saved(
    session: DbSession, user: CurrentUser, question: str, method: str, found: engine.Found
) -> dict[str, Any]:
    result, sources = found
    if sources:
        result["report_id"] = save_report(session, user.id, question, method, result, sources)
    return result


def _sources(items: list[SourceIn]) -> list[Source]:
    return [Source(title=s.title, content=s.content, url=s.url.strip()) for s in items]


@router.post("")
def research(body: WithSources, session: DbSession, user: CurrentUser) -> dict[str, Any]:
    department = _department(session, body.question, body.department_id)
    sources = _sources(body.sources)
    found = _run(lambda: (engine.research(body.question, sources, department), sources))
    return _saved(session, user, body.question, "research", found)


@router.post("/verify")
def verify(body: WithSources, session: DbSession, user: CurrentUser) -> dict[str, Any]:
    department = _department(session, body.question, body.department_id)
    sources = _sources(body.sources)
    found = _run(lambda: (engine.compare_evidence(body.question, sources, department), sources))
    return _saved(session, user, body.question, "verify", found)


@router.post("/discover")
def discover(body: Discovery, session: DbSession, user: CurrentUser) -> dict[str, Any]:
    department = _department(session, body.question, body.department_id)
    found = _run(lambda: engine.discover_and_research(body.question, department, body.limit))
    return _saved(session, user, body.question, "discover", found)


@router.post("/auto-verify")
def auto_verify(body: Discovery, session: DbSession, user: CurrentUser) -> dict[str, Any]:
    department = _department(session, body.question, body.department_id)
    found = _run(lambda: engine.auto_verify(body.question, department, body.limit))
    return _saved(session, user, body.question, "auto_verify", found)


@router.post("/multi-verify")
def multi_verify(body: Discovery, session: DbSession, user: CurrentUser) -> dict[str, Any]:
    department = _department(session, body.question, body.department_id)
    found = _run(lambda: engine.multi_source_verify(body.question, department, body.limit))
    return _saved(session, user, body.question, "multi_verify", found)


# Saved reports


class ReportSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    question: str
    method: str
    department_id: str | None
    ai_connected: bool
    created_at: datetime


@router.get("/reports")
def list_reports(
    session: DbSession, user: CurrentUser, limit: Annotated[int, Query(ge=1, le=100)] = 50
) -> list[ReportSummary]:
    stmt = (
        select(ResearchReport)
        .where(ResearchReport.user_id == user.id)
        .order_by(ResearchReport.id.desc())
        .limit(limit)
    )
    return [ReportSummary.model_validate(r) for r in session.scalars(stmt)]


@router.get("/reports/{report_id}")
def get_report(report_id: int, session: DbSession, user: CurrentUser) -> dict[str, Any]:
    detail = report_detail(session, user.id, report_id)
    if detail is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found")
    return detail


@router.delete("/reports/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_report(report_id: int, session: DbSession, user: CurrentUser) -> None:
    deleted = session.execute(
        delete(ResearchReport)
        .where(ResearchReport.id == report_id, ResearchReport.user_id == user.id)
        .returning(ResearchReport.id)
    ).first()
    session.commit()
    if deleted is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found")
