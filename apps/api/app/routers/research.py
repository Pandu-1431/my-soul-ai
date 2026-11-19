"""Research endpoints, same inputs and limits as the prototype's /research/* routes."""

from collections.abc import Callable
from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field, StringConstraints

from app.ai.gateway import GatewayError
from app.brain.routing import route
from app.deps import CurrentUser, DbSession
from app.models import Department
from app.research import engine
from app.research.sources import Source, SourceProviderError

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


def _run(task: Callable[[], dict[str, Any]]) -> dict[str, Any]:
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


def _sources(items: list[SourceIn]) -> list[Source]:
    return [Source(title=s.title, content=s.content, url=s.url.strip()) for s in items]


@router.post("")
def research(body: WithSources, session: DbSession, _: CurrentUser) -> dict[str, Any]:
    department = _department(session, body.question, body.department_id)
    return _run(lambda: engine.research(body.question, _sources(body.sources), department))


@router.post("/verify")
def verify(body: WithSources, session: DbSession, _: CurrentUser) -> dict[str, Any]:
    department = _department(session, body.question, body.department_id)
    return _run(lambda: engine.compare_evidence(body.question, _sources(body.sources), department))


@router.post("/discover")
def discover(body: Discovery, session: DbSession, _: CurrentUser) -> dict[str, Any]:
    department = _department(session, body.question, body.department_id)
    return _run(lambda: engine.discover_and_research(body.question, department, body.limit))


@router.post("/auto-verify")
def auto_verify(body: Discovery, session: DbSession, _: CurrentUser) -> dict[str, Any]:
    department = _department(session, body.question, body.department_id)
    return _run(lambda: engine.auto_verify(body.question, department, body.limit))


@router.post("/multi-verify")
def multi_verify(body: Discovery, session: DbSession, _: CurrentUser) -> dict[str, Any]:
    department = _department(session, body.question, body.department_id)
    return _run(lambda: engine.multi_source_verify(body.question, department, body.limit))
