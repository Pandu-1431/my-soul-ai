from datetime import datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from app.approvals import engine
from app.approvals.engine import ApprovalError
from app.deps import CurrentUser, DbSession
from app.models import Approval, AuditLog

router = APIRouter(tags=["approvals"])


class ApprovalOut(BaseModel):
    id: int
    action_type: str
    preview: str
    payload: dict[str, Any]
    fingerprint: str
    status: str
    department_id: str | None
    created_at: datetime
    expires_at: datetime
    decided_at: datetime | None
    executed_at: datetime | None
    result: dict[str, Any] | None


def _out(approval: Approval) -> ApprovalOut:
    return ApprovalOut(
        id=approval.id,
        action_type=approval.action_type,
        preview=engine.preview(approval),
        payload=approval.payload,
        fingerprint=approval.payload_fingerprint,
        status=approval.status,
        department_id=approval.department_id,
        created_at=approval.created_at,
        expires_at=approval.expires_at,
        decided_at=approval.decided_at,
        executed_at=approval.executed_at,
        result=approval.result,
    )


class ProposeIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action_type: str = Field(max_length=50)
    payload: dict[str, Any]
    department_id: str | None = Field(default=None, max_length=40)


class ApproveIn(BaseModel):
    fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")


def _refused(error: ApprovalError) -> HTTPException:
    return HTTPException(error.status_code, {"code": error.code, "message": str(error)})


@router.get("/api/approvals")
def list_approvals(
    session: DbSession,
    user: CurrentUser,
    status_filter: Annotated[Literal["pending", "all"], Query(alias="status")] = "pending",
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[ApprovalOut]:
    engine.expire_stale(session, user)
    stmt = select(Approval).where(Approval.user_id == user.id)
    if status_filter == "pending":
        stmt = stmt.where(Approval.status == "pending")
    stmt = stmt.order_by(Approval.id.desc()).limit(limit)
    return [_out(a) for a in session.scalars(stmt)]


@router.post("/api/approvals", status_code=status.HTTP_201_CREATED)
def propose(body: ProposeIn, session: DbSession, user: CurrentUser) -> ApprovalOut:
    try:
        approval = engine.propose(session, user, body.action_type, body.payload, body.department_id)
    except ValueError as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error)) from error
    return _out(approval)


@router.post("/api/approvals/{approval_id}/approve")
def approve(
    approval_id: int, body: ApproveIn, session: DbSession, user: CurrentUser
) -> ApprovalOut:
    try:
        return _out(engine.approve_and_execute(session, user, approval_id, body.fingerprint))
    except ApprovalError as error:
        raise _refused(error) from error


@router.post("/api/approvals/{approval_id}/reject")
def reject(approval_id: int, session: DbSession, user: CurrentUser) -> ApprovalOut:
    try:
        return _out(engine.reject(session, user, approval_id))
    except ApprovalError as error:
        raise _refused(error) from error


class AuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    actor: str
    event: str
    approval_id: int | None
    details: dict[str, Any]
    created_at: datetime


@router.get("/api/audit")
def audit_log(
    session: DbSession, user: CurrentUser, limit: Annotated[int, Query(ge=1, le=200)] = 100
) -> list[AuditOut]:
    stmt = (
        select(AuditLog)
        .where(AuditLog.user_id == user.id)
        .order_by(AuditLog.id.desc())
        .limit(limit)
    )
    return [AuditOut.model_validate(a) for a in session.scalars(stmt)]
