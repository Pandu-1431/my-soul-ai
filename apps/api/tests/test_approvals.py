"""Approval engine (M7, blueprint diagram 06). These tests try to break the lock."""

import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.approvals import actions, engine
from app.models import Approval, AuditLog, Memory, User

MEMORY = {
    "action_type": "memory.create",
    "payload": {"title": "Mock test on Sunday", "type": "goal", "importance": 4},
}


def propose(client: TestClient, body: dict[str, Any] = MEMORY) -> dict[str, Any]:
    response = client.post("/api/approvals", json=body)
    assert response.status_code == 201, response.text
    result: dict[str, Any] = response.json()
    return result


def approve(client: TestClient, approval: dict[str, Any], fp: str | None = None) -> Any:
    return client.post(
        f"/api/approvals/{approval['id']}/approve",
        json={"fingerprint": fp or approval["fingerprint"]},
    )


def events(db: Session, approval_id: int) -> list[str]:
    stmt = select(AuditLog.event).where(AuditLog.approval_id == approval_id).order_by(AuditLog.id)
    return list(db.scalars(stmt))


def memory_count(db: Session, owner: User) -> int:
    return (
        db.scalar(select(func.count()).select_from(Memory).where(Memory.user_id == owner.id)) or 0
    )


# Happy path


def test_propose_shows_a_plain_preview_and_fingerprint(client: TestClient) -> None:
    approval = propose(client)
    assert approval["status"] == "pending"
    assert approval["preview"] == 'Save a goal memory "Mock test on Sunday"'
    assert len(approval["fingerprint"]) == 64
    assert [a["id"] for a in client.get("/api/approvals").json()] == [approval["id"]]


def test_approving_runs_the_action_once_and_audits_every_step(
    client: TestClient, db: Session, owner: User
) -> None:
    approval = propose(client)
    done = approve(client, approval).json()

    assert done["status"] == "executed"
    assert done["result"]["verified"] is True
    memory = db.get(Memory, done["result"]["memory_id"])
    assert memory is not None and memory.title == "Mock test on Sunday"
    assert events(db, approval["id"]) == [
        "approval.created",
        "approval.approved",
        "approval.executed",
    ]
    assert client.get("/api/approvals").json() == []  # no longer pending


def test_approved_memories_follow_the_retention_rule(client: TestClient, db: Session) -> None:
    body = {
        "action_type": "memory.create",
        "payload": {"title": "Library shut", "type": "temporary"},
    }
    done = approve(client, propose(client, body)).json()
    memory = db.get(Memory, done["result"]["memory_id"])
    assert memory is not None and memory.expires_at is not None


def test_dates_survive_the_round_trip(client: TestClient) -> None:
    body = {
        "action_type": "upsc.revision.schedule",
        "payload": {"subject": "Polity", "topic": "Preamble", "due_date": "2026-12-01"},
    }
    approval = propose(client, body)
    assert approval["preview"] == "Schedule a UPSC revision of Polity · Preamble on 2026-12-01"
    assert approve(client, approval).json()["status"] == "executed"


# Attempts to break it


def test_cannot_run_twice(client: TestClient, db: Session, owner: User) -> None:
    approval = propose(client)
    assert approve(client, approval).status_code == 200
    second = approve(client, approval)
    assert second.status_code == 409
    assert second.json()["detail"]["code"] == "not_pending"
    assert memory_count(db, owner) == 1


def test_wrong_fingerprint_is_blocked(client: TestClient, db: Session, owner: User) -> None:
    approval = propose(client)
    response = approve(client, approval, fp="0" * 64)
    assert response.json()["detail"]["code"] == "fingerprint_mismatch"
    assert memory_count(db, owner) == 0
    assert events(db, approval["id"])[-1] == "approval.blocked"


def test_content_changed_after_proposal_is_blocked(
    client: TestClient, db: Session, owner: User
) -> None:
    approval = propose(client)
    # Simulate tampering: the stored action is altered but its fingerprint is not.
    tampered = {**MEMORY["payload"], "title": "Something else entirely"}  # type: ignore[dict-item]
    db.execute(update(Approval).where(Approval.id == approval["id"]).values(payload=tampered))
    response = approve(client, approval)
    assert response.json()["detail"]["code"] == "payload_tampered"
    assert memory_count(db, owner) == 0


def test_expired_approval_is_blocked(client: TestClient, db: Session, owner: User) -> None:
    approval = propose(client)
    past = datetime.now(UTC) - timedelta(seconds=1)
    db.execute(update(Approval).where(Approval.id == approval["id"]).values(expires_at=past))
    response = approve(client, approval)
    assert response.json()["detail"]["code"] == "expired"
    assert db.get(Approval, approval["id"]).status == "expired"  # type: ignore[union-attr]
    assert memory_count(db, owner) == 0


def test_listing_expires_stale_requests(client: TestClient, db: Session) -> None:
    approval = propose(client)
    past = datetime.now(UTC) - timedelta(seconds=1)
    db.execute(update(Approval).where(Approval.id == approval["id"]).values(expires_at=past))
    assert client.get("/api/approvals").json() == []
    assert events(db, approval["id"])[-1] == "approval.expired"


def test_rejected_cannot_be_approved(client: TestClient, db: Session, owner: User) -> None:
    approval = propose(client)
    assert client.post(f"/api/approvals/{approval['id']}/reject").json()["status"] == "rejected"
    assert approve(client, approval).json()["detail"]["code"] == "not_pending"
    assert memory_count(db, owner) == 0


def test_someone_elses_approval_is_invisible(client: TestClient, db: Session) -> None:
    stranger = User(email="stranger-approvals@example.com")
    db.add(stranger)
    db.flush()
    theirs = engine.propose(db, stranger, "memory.create", {"title": "theirs"})
    response = client.post(
        f"/api/approvals/{theirs.id}/approve", json={"fingerprint": theirs.payload_fingerprint}
    )
    assert response.status_code == 404
    assert client.get("/api/approvals", params={"status": "all"}).json() == []


@pytest.mark.parametrize(
    "body",
    [
        {"action_type": "email.send", "payload": {"to": "x@example.com"}},  # not available yet
        {"action_type": "memory.create", "payload": {"title": ""}},
        {"action_type": "memory.create", "payload": {"title": "x", "owner_id": 1}},
    ],
)
def test_unknown_actions_and_bad_payloads_cannot_be_proposed(
    client: TestClient, body: dict[str, Any]
) -> None:
    assert client.post("/api/approvals", json=body).status_code == 422


def test_a_failing_action_is_recorded_not_retried(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    def explode(*_: Any) -> dict[str, Any]:
        raise RuntimeError("connector down")

    broken = actions.ACTIONS["memory.create"]
    monkeypatch.setitem(actions.ACTIONS, "memory.create", broken.__class__(
        broken.name, broken.payload_model, broken.describe, explode, broken.verify
    ))  # fmt: skip
    approval = propose(client)
    done = approve(client, approval).json()
    assert (done["status"], done["result"]) == ("failed", {"error": "RuntimeError"})
    assert events(db, approval["id"])[-1] == "approval.failed"
    assert approve(client, approval).status_code == 409


def test_fingerprint_is_stable_and_content_sensitive() -> None:
    a = engine.fingerprint("memory.create", {"title": "x", "type": "goal"})
    assert a == engine.fingerprint("memory.create", {"type": "goal", "title": "x"})
    assert a != engine.fingerprint("memory.create", {"title": "y", "type": "goal"})
    assert a != engine.fingerprint("upsc.revision.schedule", {"title": "x", "type": "goal"})


def test_parallel_approvals_run_the_action_only_once(
    owner: User, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Simultaneous approvals of one request: exactly one may execute.

    A barrier holds every attempt just after its checks and right before the claim,
    so they truly collide (without it they finish one after another and the test
    would pass even with the single-use guard removed).
    """
    from app.db import SessionLocal

    attempts = 4
    barrier = threading.Barrier(attempts, timeout=10)
    real_fingerprint = engine.fingerprint

    def colliding_fingerprint(action_type: str, payload: dict[str, Any]) -> str:
        result = real_fingerprint(action_type, payload)
        if threading.current_thread() is not threading.main_thread():
            barrier.wait()  # the tamper check is the last step before claiming
        return result

    # Uses real committed transactions (not the rolled-back test session).
    with SessionLocal() as setup:
        user = User(email=f"parallel-{datetime.now(UTC).timestamp()}@example.com")
        setup.add(user)
        setup.commit()
        approval = engine.propose(setup, user, "memory.create", {"title": "Only once"})
        user_id, approval_id, fp = user.id, approval.id, approval.payload_fingerprint
    monkeypatch.setattr(engine, "fingerprint", colliding_fingerprint)

    def attempt(_: int) -> str:
        with SessionLocal() as s:
            me = s.get(User, user_id)
            assert me is not None
            try:
                return engine.approve_and_execute(s, me, approval_id, fp).status
            except engine.ApprovalError as error:
                return error.code

    with ThreadPoolExecutor(max_workers=attempts) as pool:
        outcomes = list(pool.map(attempt, range(attempts)))

    with SessionLocal() as check:
        made = check.scalar(
            select(func.count()).select_from(Memory).where(Memory.user_id == user_id)
        )
        # This test commits for real; remove what it created so other tests stay isolated.
        # (Its audit rows are append-only by design and cannot be removed.)
        check.execute(delete(Memory).where(Memory.user_id == user_id))
        check.commit()
    assert sorted(outcomes) == ["executed"] + ["not_pending"] * (attempts - 1)
    assert made == 1
