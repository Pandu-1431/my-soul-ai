"""Approval engine (blueprint diagram 06).

propose  -> validate payload, fingerprint it, store as pending, audit
approve  -> owner sends the fingerprint they were shown; the server re-checks
            ownership, status, expiry and that the stored payload still has that
            fingerprint, claims the approval (single use), executes once,
            verifies the outcome, and audits every step
reject   -> mark rejected, audit

Nothing that acts on the owner's behalf may bypass `approve_and_execute`.
"""

import hashlib
import json
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.approvals.actions import canonical_payload, parse
from app.models import Approval, AuditLog, User

DEFAULT_TTL = timedelta(minutes=30)
MAX_TTL = timedelta(hours=24)


class ApprovalError(Exception):
    """The request was refused; `code` says why (also written to the audit log)."""

    def __init__(self, code: str, message: str, status_code: int = 409) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = status_code


def fingerprint(action_type: str, payload: dict[str, Any]) -> str:
    """SHA-256 of the exact action: same content always gives the same code."""
    canonical = json.dumps(
        {"action_type": action_type, "payload": payload},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode()).hexdigest()


def preview(approval: Approval) -> str:
    """Plain-language description shown to the owner, built from the stored payload."""
    try:
        action, model = parse(approval.action_type, approval.payload)
    except ValueError:
        return f"Unrecognised action ({approval.action_type})"
    return action.describe(model)


def _now() -> datetime:
    return datetime.now(UTC)


def _audit(
    session: Session,
    user: User,
    event: str,
    approval: Approval | None,
    actor: str = "owner",
    **details: Any,
) -> None:
    session.add(
        AuditLog(
            user_id=user.id,
            actor=actor,
            event=event,
            approval_id=approval.id if approval else None,
            details=details,
        )
    )


def propose(
    session: Session,
    user: User,
    action_type: str,
    payload: dict[str, Any],
    department_id: str | None = None,
    ttl: timedelta = DEFAULT_TTL,
    actor: str = "owner",
) -> Approval:
    action, model = parse(action_type, payload)  # ValueError for unknown types or bad payloads
    action.ready()  # ValueError if the connector behind it is not set up
    stored = canonical_payload(model)
    approval = Approval(
        user_id=user.id,
        department_id=department_id,
        action_type=action_type,
        payload=stored,
        payload_fingerprint=fingerprint(action_type, stored),
        expires_at=_now() + min(ttl, MAX_TTL),
    )
    session.add(approval)
    session.flush()
    _audit(session, user, "approval.created", approval, actor=actor, action_type=action_type)
    session.commit()
    return approval


def _owned(session: Session, user: User, approval_id: int) -> Approval:
    approval = session.scalar(
        select(Approval).where(Approval.id == approval_id, Approval.user_id == user.id)
    )
    if approval is None:
        raise ApprovalError("not_found", "Approval not found", status_code=404)
    return approval


def _block(session: Session, user: User, approval: Approval, code: str, message: str) -> None:
    _audit(session, user, "approval.blocked", approval, reason=code)
    session.commit()
    raise ApprovalError(code, message)


def expire_stale(session: Session, user: User) -> None:
    """Mark pending approvals past their expiry as expired (audited)."""
    stale = session.scalars(
        select(Approval).where(
            Approval.user_id == user.id, Approval.status == "pending", Approval.expires_at <= _now()
        )
    ).all()
    for approval in stale:
        approval.status = "expired"
        _audit(session, user, "approval.expired", approval, actor="system")
    if stale:
        session.commit()


def reject(session: Session, user: User, approval_id: int) -> Approval:
    approval = _owned(session, user, approval_id)
    if approval.status != "pending":
        _block(session, user, approval, "not_pending", f"Approval is already {approval.status}")
    approval.status = "rejected"
    approval.decided_at = _now()
    _audit(session, user, "approval.rejected", approval)
    session.commit()
    return approval


def approve_and_execute(
    session: Session, user: User, approval_id: int, shown_fingerprint: str
) -> Approval:
    approval = _owned(session, user, approval_id)
    if approval.status != "pending":
        _block(session, user, approval, "not_pending", f"Approval is already {approval.status}")
    if approval.expires_at <= _now():
        approval.status = "expired"
        _block(session, user, approval, "expired", "Approval has expired; ask for a new one")
    if shown_fingerprint != approval.payload_fingerprint:
        _block(session, user, approval, "fingerprint_mismatch", "This is not the action you saw")
    if fingerprint(approval.action_type, approval.payload) != approval.payload_fingerprint:
        # The stored action changed after it was proposed: never run it.
        _block(session, user, approval, "payload_tampered", "Action content changed; blocked")

    # Claim it: only one request can move it from pending, so it runs at most once.
    claimed = session.execute(
        update(Approval)
        .where(Approval.id == approval.id, Approval.status == "pending")
        .values(status="approved", decided_at=_now())
        .returning(Approval.id)
    ).first()
    if claimed is None:
        _block(session, user, approval, "not_pending", "Approval was already used")
    _audit(session, user, "approval.approved", approval)
    session.commit()

    action, model = parse(approval.action_type, approval.payload)
    try:
        result = action.execute(session, user, model)
        verified = action.verify(session, user, result)
    except Exception as error:  # noqa: BLE001 - any failure is recorded, then reported
        session.rollback()
        approval = _owned(session, user, approval_id)
        approval.status = "failed"
        approval.executed_at = _now()
        approval.result = {"error": type(error).__name__}
        _audit(
            session, user, "approval.failed", approval, actor="system", error=type(error).__name__
        )
        session.commit()
        return approval

    approval.status = "executed" if verified else "failed"
    approval.executed_at = _now()
    approval.result = {**result, "verified": verified}
    _audit(
        session, user, f"approval.{approval.status}", approval, actor="system", verified=verified
    )
    session.commit()
    session.refresh(approval)
    return approval
