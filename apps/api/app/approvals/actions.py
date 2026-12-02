"""Action types the approval engine can run.

Each action validates its payload, describes it in plain words for the owner
(the preview), executes it, and verifies the outcome. External connectors
(email, calendar, posting) are added here in M8 and can only run through the
engine in app/approvals/engine.py.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.approvals import external as ext
from app.models import Memory, UpscRevision, User
from app.schemas import MemoryCreate
from app.services.memories import apply_retention
from app.upsc.schemas import RevisionIn


@dataclass(frozen=True)
class Action:
    name: str
    payload_model: type[BaseModel]
    describe: Callable[[Any], str]
    execute: Callable[[Session, User, Any], dict[str, Any]]
    verify: Callable[[Session, User, dict[str, Any]], bool]
    # Raises ValueError at proposal time if the action cannot run (e.g. connector not set up).
    ready: Callable[[], None] = lambda: None


# memory.create


class _MemoryPayload(MemoryCreate):
    model_config = ConfigDict(extra="forbid")


def _describe_memory(p: _MemoryPayload) -> str:
    details = f": {p.content[:200]}" if p.content else ""
    return f'Save a {p.type} memory "{p.title}"{details}'


def _create_memory(session: Session, user: User, p: _MemoryPayload) -> dict[str, Any]:
    memory = Memory(user_id=user.id, **p.model_dump())
    apply_retention(memory)  # same rules as memories saved directly
    session.add(memory)
    session.flush()
    return {"memory_id": memory.id}


def _memory_exists(session: Session, user: User, result: dict[str, Any]) -> bool:
    memory = session.get(Memory, result.get("memory_id"))
    return memory is not None and memory.user_id == user.id


# upsc.revision.schedule


class _RevisionPayload(RevisionIn):
    model_config = ConfigDict(extra="forbid")


def _describe_revision(p: _RevisionPayload) -> str:
    return f"Schedule a UPSC revision of {p.subject} · {p.topic} on {p.due_date.isoformat()}"


def _schedule_revision(session: Session, user: User, p: _RevisionPayload) -> dict[str, Any]:
    revision = UpscRevision(user_id=user.id, subject=p.subject, topic=p.topic, due_date=p.due_date)
    session.add(revision)
    session.flush()
    return {"revision_id": revision.id}


def _revision_exists(session: Session, user: User, result: dict[str, Any]) -> bool:
    revision = session.get(UpscRevision, result.get("revision_id"))
    return revision is not None and revision.user_id == user.id


ACTIONS: dict[str, Action] = {
    a.name: a
    for a in (
        Action("memory.create", _MemoryPayload, _describe_memory, _create_memory, _memory_exists),
        Action(
            "upsc.revision.schedule",
            _RevisionPayload,
            _describe_revision,
            _schedule_revision,
            _revision_exists,
        ),
        Action(
            "email.send",
            ext.EmailPayload,
            ext.describe_email,
            ext.send_email,
            ext.email_accepted,
            ext.email_ready,
        ),
        Action(
            "calendar.event.create",
            ext.EventPayload,
            ext.describe_event,
            ext.create_event,
            ext.event_saved,
            ext.files_ready,
        ),
        Action(
            "document.save",
            ext.DocumentPayload,
            ext.describe_document,
            ext.save_document,
            ext.document_saved,
            ext.files_ready,
        ),
    )
}


def parse(action_type: str, payload: dict[str, Any]) -> tuple[Action, BaseModel]:
    """Look up the action and validate its payload; ValueError if either is unknown/invalid."""
    action = ACTIONS.get(action_type)
    if action is None:
        raise ValueError(f"Unknown action type: {action_type}")
    return action, action.payload_model.model_validate(payload)


def canonical_payload(model: BaseModel) -> dict[str, Any]:
    """JSON-safe payload as stored and fingerprinted (dates become ISO strings)."""
    data: dict[str, Any] = model.model_dump(mode="json")
    return data
