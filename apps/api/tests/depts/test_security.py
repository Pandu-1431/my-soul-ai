"""Security department: sessions, full data export, delete everything, overview."""

import hashlib
import json
from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import Base
from app.deps import SESSION_COOKIE
from app.depts import kit
from app.depts.security.router import EXPORTED_TABLES
from app.models import (
    Approval,
    AuditLog,
    ClaimSource,
    Conversation,
    DepartmentItem,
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

BASE = "/api/d/security"
NOW = datetime.now(UTC)
PASSWORD_HASH = "$argon2id$v=19$m=65536,t=3,p=4$c2VjcmV0c2FsdA$doNotLeakThisHashValue"  # noqa: S105 - fake value that must not leak


def _hash(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def add_session(
    db: Session, user: User, raw: str, expires_in: timedelta = timedelta(days=7)
) -> UserSession:
    row = UserSession(user_id=user.id, token_hash=_hash(raw), expires_at=NOW + expires_in)
    db.add(row)
    db.flush()
    return row


def seed(db: Session, user: User, tag: str) -> dict[str, int]:
    """One row in every table that holds user data. Returns some ids."""
    user.password_hash = PASSWORD_HASH
    add_session(db, user, f"{tag}-session-value")
    conv = Conversation(user_id=user.id, title=f"{tag} chat")
    memory = Memory(user_id=user.id, type="goal", title=f"{tag} memory", content="clear prelims")
    report = ResearchReport(
        user_id=user.id, question=f"{tag} question?", answer="answer [S1]", method="research"
    )
    source = ResearchSource(user_id=user.id, url=f"https://{tag}.example.org/a", title="Src")
    db.add_all([conv, memory, report, source])
    db.flush()
    db.add_all(
        [
            Message(conversation_id=conv.id, role="user", content=f"{tag} hello"),
            Message(conversation_id=conv.id, role="assistant", content=f"{tag} hi there"),
            ReportSource(report_id=report.id, ref="S1", source_id=source.id),
        ]
    )
    claim = ResearchClaim(
        user_id=user.id, report_id=report.id, topic="t", text=f"{tag} claim", status="developing"
    )
    loose_claim = ResearchClaim(user_id=user.id, topic="t", text=f"{tag} loose claim")
    db.add_all([claim, loose_claim])
    db.flush()
    db.add(ClaimSource(claim_id=claim.id, source_id=source.id))
    run = OrchestrationRun(user_id=user.id, goal=f"{tag} goal", plan_method="user")
    db.add(run)
    db.flush()
    db.add(
        OrchestrationStep(
            run_id=run.id, position=1, department_id="upsc", title=f"{tag} step", instruction="x"
        )
    )
    db.add_all(
        [
            UpscTopic(user_id=user.id, subject="Polity", topic=f"{tag} topic"),
            UpscPractice(
                user_id=user.id,
                subject="Polity",
                topic=f"{tag} practice",
                exam_type="Prelims",
                score=8,
                max_score=10,
            ),
            UpscRevision(
                user_id=user.id,
                subject="Polity",
                topic=f"{tag} revision",
                due_date=date(2026, 12, 1),
            ),
            DepartmentItem(
                user_id=user.id, department_id="voice", kind="preference", title=f"{tag} item"
            ),
        ]
    )
    db.flush()
    approval = kit.propose_action(
        db, user, "security", "memory.create", {"title": f"{tag} proposal"}
    )
    return {"conversation": conv.id, "report": report.id, "approval": approval.id}


@pytest.fixture
def stranger(db: Session) -> User:
    user = User(email="security-stranger@example.com")
    db.add(user)
    db.flush()
    return user


# Sessions


def test_sessions_list_marks_current_and_hides_hashes(
    client: TestClient, db: Session, owner: User, stranger: User
) -> None:
    current = add_session(db, owner, "phone-cookie")
    other = add_session(db, owner, "laptop-cookie")
    add_session(db, owner, "old-cookie", expires_in=timedelta(days=-1))  # expired: not listed
    add_session(db, stranger, "stranger-cookie")
    client.cookies.set(SESSION_COOKIE, "phone-cookie")

    listed = client.get(f"{BASE}/sessions").json()
    assert sorted(s["id"] for s in listed) == sorted([current.id, other.id])
    assert {s["id"]: s["current"] for s in listed} == {current.id: True, other.id: False}
    assert set(listed[0]) == {"id", "created_at", "last_seen_at", "expires_at", "current"}
    assert _hash("phone-cookie") not in json.dumps(listed)


def test_without_cookie_no_session_is_current(client: TestClient, db: Session, owner: User) -> None:
    add_session(db, owner, "a")
    assert [s["current"] for s in client.get(f"{BASE}/sessions").json()] == [False]


def test_revoke_one_session_own_only(
    client: TestClient, db: Session, owner: User, stranger: User
) -> None:
    mine = add_session(db, owner, "mine")
    theirs = add_session(db, stranger, "theirs")
    assert client.delete(f"{BASE}/sessions/{theirs.id}").status_code == 404
    assert client.delete(f"{BASE}/sessions/999999999").status_code == 404
    assert client.delete(f"{BASE}/sessions/{mine.id}").status_code == 204
    assert client.delete(f"{BASE}/sessions/{mine.id}").status_code == 404
    assert db.get(UserSession, theirs.id) is not None
    assert client.get(f"{BASE}/sessions").json() == []


def test_revoke_others_keeps_current_and_other_users(
    client: TestClient, db: Session, owner: User, stranger: User
) -> None:
    current = add_session(db, owner, "here")
    add_session(db, owner, "there-1")
    add_session(db, owner, "there-2")
    theirs = add_session(db, stranger, "theirs")
    client.cookies.set(SESSION_COOKIE, "here")

    assert client.post(f"{BASE}/sessions/revoke-others").json() == {"revoked": 2}
    assert [s["id"] for s in client.get(f"{BASE}/sessions").json()] == [current.id]
    assert db.get(UserSession, theirs.id) is not None
    assert client.post(f"{BASE}/sessions/revoke-others").json() == {"revoked": 0}


# Export


def _user_tables() -> set[str]:
    """Tables linked to a user directly (user_id) or through a parent row."""
    found = {"users"}
    changed = True
    while changed:
        changed = False
        for table in Base.metadata.sorted_tables:
            if table.name in found:
                continue
            parents = {fk.column.table.name for fk in table.foreign_keys}
            if parents & found:
                found.add(table.name)
                changed = True
    return found


def test_every_user_data_table_is_exported() -> None:
    tables = _user_tables()
    assert len(tables) == 19  # every table except departments and login_attempts
    assert tables <= set(EXPORTED_TABLES), tables - set(EXPORTED_TABLES)


def test_export_contains_everything_and_no_secrets(
    client: TestClient, db: Session, owner: User, stranger: User
) -> None:
    owner.share_memories_with_ai = True
    ids = seed(db, owner, "mine")
    seed(db, stranger, "theirs")
    client.cookies.set(SESSION_COOKIE, "mine-session-value")

    response = client.get(f"{BASE}/export")
    assert response.status_code == 200
    disposition = response.headers["content-disposition"]
    assert disposition.startswith("attachment;") and ".json" in disposition
    data = response.json()
    raw = response.text

    assert data["account"]["email"] == "owner@example.com"
    assert data["account"]["settings"] == {"share_memories_with_ai": True, "ai_routing": True}
    assert len(data["sessions"]) == 1
    assert [m["title"] for m in data["memories"]] == ["mine memory"]
    [conv] = data["conversations"]
    assert conv["id"] == ids["conversation"]
    assert [m["content"] for m in conv["messages"]] == ["mine hello", "mine hi there"]
    assert [t["topic"] for t in data["upsc"]["topics"]] == ["mine topic"]
    assert data["upsc"]["practice"][0]["score"] == 8
    assert data["upsc"]["revisions"][0]["due_date"] == "2026-12-01"
    [report] = data["research"]["reports"]
    assert report["id"] == ids["report"] and report["sources"][0]["ref"] == "S1"
    assert data["research"]["sources"][0]["url"] == "https://mine.example.org/a"
    assert sorted(c["text"] for c in data["research"]["claims"]) == [
        "mine claim",
        "mine loose claim",
    ]
    linked = next(c for c in data["research"]["claims"] if c["text"] == "mine claim")
    assert linked["sources"][0]["stance"] == "supports"
    assert [i["title"] for i in data["department_items"]] == ["mine item"]
    [run] = data["orchestration"]
    assert run["goal"] == "mine goal" and [s["title"] for s in run["steps"]] == ["mine step"]
    assert [a["id"] for a in data["approvals"]] == [ids["approval"]]
    assert [e["event"] for e in data["audit_log"]] == ["approval.created"]
    assert set(data["tables"]) == set(EXPORTED_TABLES)

    # Nothing from the other user, and no secrets anywhere.
    assert "theirs" not in raw and "security-stranger" not in raw
    assert "password_hash" not in raw and "token_hash" not in raw
    assert PASSWORD_HASH not in raw and _hash("mine-session-value") not in raw


def test_export_of_empty_account(client: TestClient) -> None:
    data = client.get(f"{BASE}/export").json()
    assert data["memories"] == [] and data["conversations"] == []
    assert data["research"] == {"reports": [], "sources": [], "claims": []}


# Delete everything


def _count(db: Session, model: Any, user: User) -> int:
    return db.scalar(select(func.count()).select_from(model).where(model.user_id == user.id)) or 0


@pytest.mark.parametrize("confirm", ["delete my data", "DELETE", "", "DELETE MY DATA "])
def test_wrong_confirmation_rejected(
    client: TestClient, db: Session, owner: User, confirm: str
) -> None:
    seed(db, owner, "mine")
    response = client.post(f"{BASE}/delete-everything", json={"confirm": confirm})
    assert response.status_code == 422
    assert _count(db, Memory, owner) == 1
    assert client.post(f"{BASE}/delete-everything", json={}).status_code == 422


def test_delete_everything(client: TestClient, db: Session, owner: User, stranger: User) -> None:
    ids = seed(db, owner, "mine")
    seed(db, stranger, "theirs")
    finished = kit.propose_action(db, owner, "security", "memory.create", {"title": "done one"})
    finished.status = "executed"
    db.flush()

    response = client.post(f"{BASE}/delete-everything", json={"confirm": "DELETE MY DATA"})
    assert response.status_code == 200, response.text
    expected = {
        "memories": 1,
        "conversations": 1,
        "messages": 2,
        "upsc_topics": 1,
        "upsc_practice": 1,
        "upsc_revisions": 1,
        "research_claims": 2,
        "research_reports": 1,
        "research_sources": 1,
        "department_items": 1,
        "orchestration_runs": 1,
        "knowledge_chunks": 0,
        "pending_approvals": 1,
        "past_approvals_erased": 2,  # the finished one and the just-cancelled one
    }
    assert response.json()["deleted"] == expected

    for model in (
        Memory,
        Conversation,
        UpscTopic,
        UpscPractice,
        UpscRevision,
        ResearchClaim,
        ResearchReport,
        ResearchSource,
        DepartmentItem,
    ):
        assert _count(db, model, owner) == 0, model
        assert _count(db, model, stranger) >= 1, model  # other user untouched
    assert db.get(Conversation, ids["conversation"]) is None
    assert (
        db.scalar(
            select(func.count())
            .select_from(Message)
            .join(Conversation)
            .where(Conversation.user_id == stranger.id)
        )
        == 2
    )

    # Account, sessions and finished approvals stay; the pending one is cancelled and erased.
    assert db.get(User, owner.id) is not None
    assert _count(db, UserSession, owner) == 1
    cancelled = db.get(Approval, ids["approval"])
    assert cancelled is not None
    assert (cancelled.status, cancelled.payload) == ("rejected", {})
    db.refresh(finished)
    # Finished approvals stay (audit entries reference them) but their contents are erased.
    assert (finished.status, finished.payload, finished.result) == ("executed", {}, None)
    theirs_pending = db.scalars(select(Approval).where(Approval.user_id == stranger.id)).one()
    assert theirs_pending.status == "pending" and theirs_pending.payload != {}

    # The audit log is kept and records the deletion with its counts.
    events = list(
        db.scalars(select(AuditLog).where(AuditLog.user_id == owner.id).order_by(AuditLog.id))
    )
    assert [e.event for e in events] == ["approval.created", "approval.created", "data.deleted"]
    assert events[-1].details == {"counts": expected}

    overview = client.get(f"{BASE}/overview").json()
    assert overview["counts"]["memories"] == 0 and overview["pending_approvals"] == 0


def test_delete_everything_on_empty_account(client: TestClient) -> None:
    response = client.post(f"{BASE}/delete-everything", json={"confirm": "DELETE MY DATA"})
    assert set(response.json()["deleted"].values()) == {0}


# Overview


def test_overview_counts(client: TestClient, db: Session, owner: User, stranger: User) -> None:
    seed(db, owner, "mine")
    seed(db, stranger, "theirs")
    db.add(Memory(user_id=owner.id, type="general", title="second"))
    add_session(db, owner, "expired", expires_in=timedelta(minutes=-1))
    owner.ai_routing = False
    db.flush()

    body = client.get(f"{BASE}/overview").json()
    assert body["counts"] == {
        "memories": 2,
        "conversations": 1,
        "messages": 2,
        "upsc_topics": 1,
        "upsc_practice": 1,
        "upsc_revisions": 1,
        "research_reports": 1,
        "research_sources": 1,
        "research_claims": 2,
        "department_items": 1,
        "orchestration_runs": 1,
        "approvals": 1,
        "audit_entries": 1,
    }
    assert body["share_memories_with_ai"] is False and body["ai_routing"] is False
    assert body["pending_approvals"] == 1
    assert body["active_sessions"] == 1  # the expired one is not counted


def test_security_routes_need_login(anon_client: TestClient) -> None:
    for method, path in [
        ("get", "/sessions"),
        ("post", "/sessions/revoke-others"),
        ("delete", "/sessions/1"),
        ("get", "/export"),
        ("get", "/overview"),
    ]:
        assert getattr(anon_client, method)(BASE + path).status_code == 401
    response = anon_client.post(f"{BASE}/delete-everything", json={"confirm": "DELETE MY DATA"})
    assert response.status_code == 401
