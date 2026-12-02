"""Security & privacy workspace: login sessions, a full data export and "delete everything".

Secrets never leave the server: password hashes and session token hashes are not
part of any response, including the export.
"""

import hashlib
from datetime import UTC, datetime
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from sqlalchemy import Select, delete, func, select, update
from sqlalchemy.orm import Session

from app.deps import SESSION_COOKIE, CurrentUser, DbSession
from app.models import (
    Approval,
    AuditLog,
    ClaimSource,
    Conversation,
    DepartmentItem,
    KnowledgeChunk,
    Memory,
    Message,
    OrchestrationRun,
    OrchestrationStep,
    ReportSource,
    ResearchClaim,
    ResearchReport,
    ResearchSource,
    UpscPractice,
    UpscRevision,
    UpscTopic,
    User,
    UserSession,
)

DEPARTMENT = "security"
CONFIRM_PHRASE = "DELETE MY DATA"
EXPORT_FORMAT = "mysoul-export/1"

router = APIRouter(prefix=f"/api/d/{DEPARTMENT}", tags=[DEPARTMENT])

# Every table holding the owner's data -> where it appears in the export. Tests check
# that each table with user data is listed, so a new table cannot be forgotten silently.
EXPORTED_TABLES: dict[str, str] = {
    "users": "account",
    "user_sessions": "sessions",
    "memories": "memories",
    "conversations": "conversations",
    "messages": "conversations[].messages",
    "upsc_topics": "upsc.topics",
    "upsc_practice": "upsc.practice",
    "upsc_revisions": "upsc.revisions",
    "research_reports": "research.reports",
    "report_sources": "research.reports[].sources",
    "research_sources": "research.sources",
    "research_claims": "research.claims",
    "claim_sources": "research.claims[].sources",
    "department_items": "department_items",
    "knowledge_chunks": "knowledge_chunks",
    "orchestration_runs": "orchestration",
    "orchestration_steps": "orchestration[].steps",
    "approvals": "approvals",
    "audit_log": "audit_log",
}
# Columns that must never leave the server.
SECRET_COLUMNS = frozenset({"password_hash", "token_hash"})


def _now() -> datetime:
    return datetime.now(UTC)


def _token_hash(token: str) -> str:
    """Same SHA-256 as app/auth/service.py uses to store session tokens."""
    return hashlib.sha256(token.encode()).hexdigest()


def _current_hash(request: Request) -> str | None:
    token = request.cookies.get(SESSION_COOKIE)
    return _token_hash(token) if token else None


def _row(obj: Any, exclude: frozenset[str] = frozenset()) -> dict[str, Any]:
    """All columns of a row except secrets (and any extra exclusions)."""
    skip = SECRET_COLUMNS | exclude
    return {c.key: getattr(obj, c.key) for c in obj.__table__.columns if c.key not in skip}


def _count(session: Session, stmt: Select[int]) -> int:
    return session.scalar(stmt) or 0


# Sessions


class LoginSessionOut(BaseModel):
    id: int
    created_at: datetime
    last_seen_at: datetime
    expires_at: datetime
    current: bool


def _active_sessions(session: Session, user: User) -> list[UserSession]:
    stmt = (
        select(UserSession)
        .where(UserSession.user_id == user.id, UserSession.expires_at > _now())
        .order_by(UserSession.last_seen_at.desc(), UserSession.id.desc())
    )
    return list(session.scalars(stmt))


@router.get("/sessions")
def list_sessions(request: Request, session: DbSession, user: CurrentUser) -> list[LoginSessionOut]:
    """Signed-in devices. `current` marks the one making this request."""
    mine = _current_hash(request)
    return [
        LoginSessionOut(
            id=s.id,
            created_at=s.created_at,
            last_seen_at=s.last_seen_at,
            expires_at=s.expires_at,
            current=mine is not None and s.token_hash == mine,
        )
        for s in _active_sessions(session, user)
    ]


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_session(session_id: int, session: DbSession, user: CurrentUser) -> None:
    """Sign one device out (only the owner's own sessions)."""
    result = session.execute(
        delete(UserSession)
        .where(UserSession.id == session_id, UserSession.user_id == user.id)
        .returning(UserSession.id)
    ).first()
    if result is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Session not found")
    session.commit()


class SessionsRevokedOut(BaseModel):
    revoked: int


@router.post("/sessions/revoke-others")
def revoke_other_sessions(
    request: Request, session: DbSession, user: CurrentUser
) -> SessionsRevokedOut:
    """Sign out every device except this one."""
    stmt = delete(UserSession).where(UserSession.user_id == user.id)
    mine = _current_hash(request)
    if mine is not None:
        stmt = stmt.where(UserSession.token_hash != mine)
    revoked = len(session.execute(stmt.returning(UserSession.id)).all())
    session.commit()
    return SessionsRevokedOut(revoked=revoked)


# Export


def build_export(session: Session, user: User) -> dict[str, Any]:
    """Everything stored for this user, as plain JSON-ready data (no secrets)."""
    uid = user.id

    def rows[T](model: type[T], *where: Any, order: Any = None) -> list[T]:
        stmt = select(model).where(*where).order_by(order)
        return list(session.scalars(stmt))

    conversations = []
    for conv in rows(Conversation, Conversation.user_id == uid, order=Conversation.id):
        messages = rows(Message, Message.conversation_id == conv.id, order=Message.id)
        conversations.append({**_row(conv), "messages": [_row(m) for m in messages]})

    orchestration = []
    for run in rows(OrchestrationRun, OrchestrationRun.user_id == uid, order=OrchestrationRun.id):
        steps = rows(
            OrchestrationStep, OrchestrationStep.run_id == run.id, order=OrchestrationStep.id
        )
        orchestration.append({**_row(run), "steps": [_row(st) for st in steps]})

    reports = []
    for report in rows(ResearchReport, ResearchReport.user_id == uid, order=ResearchReport.id):
        refs = rows(ReportSource, ReportSource.report_id == report.id, order=ReportSource.ref)
        reports.append({**_row(report), "sources": [_row(r) for r in refs]})

    claims = []
    for claim in rows(ResearchClaim, ResearchClaim.user_id == uid, order=ResearchClaim.id):
        links = rows(ClaimSource, ClaimSource.claim_id == claim.id, order=ClaimSource.source_id)
        claims.append({**_row(claim), "sources": [_row(link) for link in links]})

    return {
        "format": EXPORT_FORMAT,
        "exported_at": _now(),
        "account": {
            **_row(user),
            "settings": {
                "share_memories_with_ai": user.share_memories_with_ai,
                "ai_routing": user.ai_routing,
            },
        },
        "sessions": [
            _row(s) for s in rows(UserSession, UserSession.user_id == uid, order=UserSession.id)
        ],
        "memories": [_row(m) for m in rows(Memory, Memory.user_id == uid, order=Memory.id)],
        "conversations": conversations,
        "upsc": {
            "topics": [
                _row(t) for t in rows(UpscTopic, UpscTopic.user_id == uid, order=UpscTopic.id)
            ],
            "practice": [
                _row(p)
                for p in rows(UpscPractice, UpscPractice.user_id == uid, order=UpscPractice.id)
            ],
            "revisions": [
                _row(r)
                for r in rows(UpscRevision, UpscRevision.user_id == uid, order=UpscRevision.id)
            ],
        },
        "research": {
            "reports": reports,
            "sources": [
                _row(s)
                for s in rows(
                    ResearchSource, ResearchSource.user_id == uid, order=ResearchSource.id
                )
            ],
            "claims": claims,
        },
        "department_items": [
            _row(i)
            for i in rows(DepartmentItem, DepartmentItem.user_id == uid, order=DepartmentItem.id)
        ],
        # The knowledge base is rebuilt from the records above; vectors are left out.
        "knowledge_chunks": [
            _row(k, frozenset({"embedding"}))
            for k in rows(KnowledgeChunk, KnowledgeChunk.user_id == uid, order=KnowledgeChunk.id)
        ],
        "orchestration": orchestration,
        "approvals": [_row(a) for a in rows(Approval, Approval.user_id == uid, order=Approval.id)],
        "audit_log": [_row(e) for e in rows(AuditLog, AuditLog.user_id == uid, order=AuditLog.id)],
        "tables": EXPORTED_TABLES,
    }


@router.get(
    "/export",
    response_class=JSONResponse,
    responses={200: {"description": "All of the owner's data as a JSON file download"}},
)
def export_data(session: DbSession, user: CurrentUser) -> JSONResponse:
    stamp = _now().strftime("%Y-%m-%d")
    return JSONResponse(
        jsonable_encoder(build_export(session, user)),
        headers={
            "Content-Disposition": f'attachment; filename="mysoul-export-{stamp}.json"',
            "Cache-Control": "no-store",
        },
    )


# Delete everything


class DeleteEverythingIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    confirm: Literal["DELETE MY DATA"]


class DeleteEverythingOut(BaseModel):
    deleted: dict[str, int]
    kept: list[str]


def _delete(session: Session, model: Any, *where: Any) -> int:
    return len(session.execute(delete(model).where(*where).returning(model.id)).all())


def delete_everything(session: Session, user: User) -> dict[str, int]:
    """Remove the user's content. Keeps the account, login sessions, finished approvals
    and the append-only audit log (which may reference approvals, so those stay)."""
    uid = user.id
    messages = _count(
        session,
        select(func.count())
        .select_from(Message)
        .join(Conversation, Message.conversation_id == Conversation.id)
        .where(Conversation.user_id == uid),
    )
    counts = {
        "memories": _delete(session, Memory, Memory.user_id == uid),
        # Messages, report-source and claim-source links go with their parents (ON DELETE CASCADE).
        "conversations": _delete(session, Conversation, Conversation.user_id == uid),
        "messages": messages,
        "upsc_topics": _delete(session, UpscTopic, UpscTopic.user_id == uid),
        "upsc_practice": _delete(session, UpscPractice, UpscPractice.user_id == uid),
        "upsc_revisions": _delete(session, UpscRevision, UpscRevision.user_id == uid),
        "research_claims": _delete(session, ResearchClaim, ResearchClaim.user_id == uid),
        "research_reports": _delete(session, ResearchReport, ResearchReport.user_id == uid),
        "research_sources": _delete(session, ResearchSource, ResearchSource.user_id == uid),
        "department_items": _delete(session, DepartmentItem, DepartmentItem.user_id == uid),
        "knowledge_chunks": _delete(session, KnowledgeChunk, KnowledgeChunk.user_id == uid),
        # Steps go with their run (ON DELETE CASCADE).
        "orchestration_runs": _delete(session, OrchestrationRun, OrchestrationRun.user_id == uid),
    }
    # Pending approvals are referenced by audit entries that can never be deleted, so they
    # are cancelled instead: marked rejected and their payload (the personal part) erased.
    pending = list(
        session.scalars(
            select(Approval).where(Approval.user_id == uid, Approval.status == "pending")
        )
    )
    for approval in pending:
        approval.status = "rejected"
        approval.decided_at = _now()
        approval.payload = {}
    counts["pending_approvals"] = len(pending)
    # Finished approvals must stay (audit entries reference them), but their contents are
    # personal data: erase payload and result, keeping only type, status and timestamps.
    erased = session.execute(
        update(Approval)
        .where(Approval.user_id == uid, Approval.status != "pending")
        .values(payload={}, result=None)
        .returning(Approval.id)
    ).all()
    counts["past_approvals_erased"] = len(erased)
    session.add(
        AuditLog(
            user_id=uid,
            actor="owner",
            event="data.deleted",
            approval_id=None,
            details={"counts": counts},
        )
    )
    session.commit()
    return counts


@router.post("/delete-everything")
def delete_everything_route(
    body: DeleteEverythingIn, session: DbSession, user: CurrentUser
) -> DeleteEverythingOut:
    counts = delete_everything(session, user)
    return DeleteEverythingOut(
        deleted=counts,
        kept=["account", "settings", "sessions", "approval records (contents erased)", "audit log"],
    )


# Overview


class SecurityOverviewOut(BaseModel):
    counts: dict[str, int]
    share_memories_with_ai: bool
    ai_routing: bool
    pending_approvals: int
    active_sessions: int


@router.get("/overview")
def overview(session: DbSession, user: CurrentUser) -> SecurityOverviewOut:
    uid = user.id

    def count(model: Any, *where: Any) -> int:
        return _count(session, select(func.count()).select_from(model).where(*where))

    messages = _count(
        session,
        select(func.count())
        .select_from(Message)
        .join(Conversation, Message.conversation_id == Conversation.id)
        .where(Conversation.user_id == uid),
    )
    counts = {
        "memories": count(Memory, Memory.user_id == uid),
        "conversations": count(Conversation, Conversation.user_id == uid),
        "messages": messages,
        "upsc_topics": count(UpscTopic, UpscTopic.user_id == uid),
        "upsc_practice": count(UpscPractice, UpscPractice.user_id == uid),
        "upsc_revisions": count(UpscRevision, UpscRevision.user_id == uid),
        "research_reports": count(ResearchReport, ResearchReport.user_id == uid),
        "research_sources": count(ResearchSource, ResearchSource.user_id == uid),
        "research_claims": count(ResearchClaim, ResearchClaim.user_id == uid),
        "department_items": count(DepartmentItem, DepartmentItem.user_id == uid),
        "orchestration_runs": count(OrchestrationRun, OrchestrationRun.user_id == uid),
        "approvals": count(Approval, Approval.user_id == uid),
        "audit_entries": count(AuditLog, AuditLog.user_id == uid),
    }
    return SecurityOverviewOut(
        counts=counts,
        share_memories_with_ai=user.share_memories_with_ai,
        ai_routing=user.ai_routing,
        pending_approvals=count(Approval, Approval.user_id == uid, Approval.status == "pending"),
        active_sessions=count(
            UserSession, UserSession.user_id == uid, UserSession.expires_at > _now()
        ),
    )
