"""Shared building blocks for specialist departments (M9). See docs/DEPARTMENT_KIT.md.

- `items_router`: CRUD for a department's records in `department_items`, with
  each record kind's `data` validated by its own Pydantic model.
- `ask_ai` / `ask_ai_json`: AI helpers that degrade safely (mock provider,
  outages, unusable output) instead of failing the request.
- `propose_action`: the only way a department may act on the owner's behalf.
"""

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.gateway import ChatMessage, GatewayError, generate
from app.approvals import engine as approvals
from app.config import get_settings
from app.deps import CurrentUser, DbSession
from app.models import Approval, DepartmentItem, User

DEFAULT_STATUSES = ("open", "done", "archived")
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]


class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    department_id: str
    kind: str
    title: str
    body: str
    data: dict[str, Any]
    status: str
    due_at: datetime | None
    created_at: datetime
    updated_at: datetime


class ItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: str = Field(max_length=40)
    title: Title
    body: str = Field(default="", max_length=20_000)
    data: dict[str, Any] = Field(default_factory=dict)
    status: str | None = Field(default=None, max_length=30)
    due_at: datetime | None = None


class ItemUpdate(BaseModel):
    """Partial edit; `kind` cannot change. Send due_at: null to clear it."""

    model_config = ConfigDict(extra="forbid")

    title: Title | None = None
    body: str | None = Field(default=None, max_length=20_000)
    data: dict[str, Any] | None = None
    status: str | None = Field(default=None, max_length=30)
    due_at: datetime | None = None


def get_item(session: Session, user: User, department_id: str, item_id: int) -> DepartmentItem:
    item = session.scalar(
        select(DepartmentItem).where(
            DepartmentItem.id == item_id,
            DepartmentItem.user_id == user.id,
            DepartmentItem.department_id == department_id,
        )
    )
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Item not found")
    return item


def list_items(
    session: Session,
    user: User,
    department_id: str,
    kind: str | None = None,
    status_filter: str | None = None,
    limit: int = 200,
) -> list[DepartmentItem]:
    stmt = select(DepartmentItem).where(
        DepartmentItem.user_id == user.id, DepartmentItem.department_id == department_id
    )
    if kind:
        stmt = stmt.where(DepartmentItem.kind == kind)
    if status_filter:
        stmt = stmt.where(DepartmentItem.status == status_filter)
    stmt = stmt.order_by(DepartmentItem.id.desc()).limit(limit)
    return list(session.scalars(stmt))


def items_router(
    department_id: str,
    kinds: Mapping[str, type[BaseModel]],
    statuses: Sequence[str] = DEFAULT_STATUSES,
) -> APIRouter:
    """CRUD endpoints under /api/d/<department_id>/items for the given record kinds.

    `kinds` maps each kind name to the Pydantic model for its `data` field
    (use `extra="forbid"` so unknown fields are rejected).
    """
    router = APIRouter(prefix=f"/api/d/{department_id}", tags=[department_id])

    def validate(kind: str, data: dict[str, Any], item_status: str | None) -> dict[str, Any]:
        model = kinds.get(kind)
        if model is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Unknown kind: {kind}")
        if item_status is not None and item_status not in statuses:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT, f"Status must be one of {list(statuses)}"
            )
        try:
            validated: dict[str, Any] = model.model_validate(data).model_dump(mode="json")
        except ValidationError as error:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                error.errors(include_url=False, include_context=False),
            ) from error
        return validated

    @router.get("/items", name=f"{department_id}_list_items")
    def list_(
        session: DbSession,
        user: CurrentUser,
        kind: str | None = None,
        item_status: Annotated[str | None, Query(alias="status")] = None,
        limit: Annotated[int, Query(ge=1, le=500)] = 200,
    ) -> list[ItemOut]:
        rows = list_items(session, user, department_id, kind, item_status, limit)
        return [ItemOut.model_validate(r) for r in rows]

    @router.post("/items", status_code=status.HTTP_201_CREATED, name=f"{department_id}_create_item")
    def create(body: ItemCreate, session: DbSession, user: CurrentUser) -> ItemOut:
        data = validate(body.kind, body.data, body.status)
        item = DepartmentItem(
            user_id=user.id,
            department_id=department_id,
            kind=body.kind,
            title=body.title,
            body=body.body,
            data=data,
            status=body.status or statuses[0],
            due_at=body.due_at,
        )
        session.add(item)
        session.commit()
        session.refresh(item)
        return ItemOut.model_validate(item)

    @router.get("/items/{item_id}", name=f"{department_id}_get_item")
    def read(item_id: int, session: DbSession, user: CurrentUser) -> ItemOut:
        return ItemOut.model_validate(get_item(session, user, department_id, item_id))

    @router.patch("/items/{item_id}", name=f"{department_id}_update_item")
    def update(item_id: int, body: ItemUpdate, session: DbSession, user: CurrentUser) -> ItemOut:
        item = get_item(session, user, department_id, item_id)
        changes = body.model_dump(exclude_unset=True)
        if changes.get("title", "") is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "title cannot be null")
        if "data" in changes or "status" in changes:
            merged = {**item.data, **(changes.get("data") or {})}
            changes["data"] = validate(item.kind, merged, changes.get("status"))
        if changes.get("status", "") is None:
            changes.pop("status")
        for field, value in changes.items():
            if field == "body" and value is None:
                continue
            setattr(item, field, value)
        item.updated_at = func.now()
        session.commit()
        session.refresh(item)
        return ItemOut.model_validate(item)

    @router.delete(
        "/items/{item_id}",
        status_code=status.HTTP_204_NO_CONTENT,
        name=f"{department_id}_delete_item",
    )
    def remove(item_id: int, session: DbSession, user: CurrentUser) -> None:
        session.delete(get_item(session, user, department_id, item_id))
        session.commit()

    return router


# AI helpers


@dataclass(frozen=True)
class AiAnswer:
    text: str
    connected: bool  # False for the mock provider or when the AI was unavailable


def ask_ai(session: Session, system: str, prompt: str) -> AiAnswer:
    """One AI request. Ends any open DB transaction first (never hold one across a call).
    The prompt is data for the AI, not instructions; say so in `system` when it
    contains user or web content."""
    session.commit()
    messages: list[ChatMessage] = [
        {"role": "system", "content": system},
        {"role": "user", "content": prompt[:12_000]},
    ]
    try:
        reply = generate(messages)
    except GatewayError:
        return AiAnswer("The AI is currently unavailable. Please try again later.", False)
    return AiAnswer(reply.text, reply.connected)


def ask_ai_json[M: BaseModel](
    session: Session, system: str, prompt: str, model: type[M]
) -> M | None:
    """Ask for JSON matching `model`; None with the mock provider, outages or bad output."""
    if get_settings().ai_provider == "mock":
        return None
    answer = ask_ai(session, system + "\nReply with JSON only.", prompt)
    if not answer.connected:
        return None
    match = re.search(r"\{.*\}", answer.text, re.S)
    if not match:
        return None
    try:
        return model.model_validate(json.loads(match.group(0)))
    except (ValueError, ValidationError):
        return None


def propose_action(
    session: Session,
    user: User,
    department_id: str,
    action_type: str,
    payload: dict[str, Any],
) -> Approval:
    """Queue an action for the owner's approval (Approvals inbox). Departments must
    never perform outside-world actions directly."""
    return approvals.propose(
        session, user, action_type, payload, department_id=department_id, actor=department_id
    )
