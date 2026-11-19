"""The database itself enforces the blueprint's rules, not just the app code."""

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    Approval,
    AuditLog,
    Conversation,
    Department,
    Memory,
    Message,
    UpscPractice,
    UpscTopic,
    User,
)


@pytest.fixture
def user(db: Session) -> User:
    u = User(email="owner@example.com")
    db.add(u)
    db.flush()
    return u


def assert_rejected(db: Session, obj: Any) -> None:
    db.add(obj)
    with pytest.raises(IntegrityError):
        db.flush()
    db.rollback()


def test_fourteen_departments_are_seeded(db: Session) -> None:
    ids = db.scalars(select(Department.id).order_by(Department.sort_order)).all()
    assert len(ids) == 14
    assert ids[0] == "central_brain"
    assert ids[-1] == "security"


def test_message_role_must_be_known(db: Session, user: User) -> None:
    conv = Conversation(user_id=user.id, title="t")
    db.add(conv)
    db.flush()
    assert_rejected(db, Message(conversation_id=conv.id, role="robot", content="x"))


def test_deleting_conversation_deletes_its_messages(db: Session, user: User) -> None:
    conv = Conversation(user_id=user.id, title="t")
    db.add(conv)
    db.flush()
    db.add(Message(conversation_id=conv.id, role="user", content="hi"))
    db.flush()
    db.execute(delete(Conversation).where(Conversation.id == conv.id))
    assert db.scalar(select(func.count()).select_from(Message)) == 0


@pytest.mark.parametrize(
    "fields",
    [{"type": "gossip"}, {"importance": 6}, {"importance": 0}, {"confidence": 1.5}],
)
def test_memory_rules(db: Session, user: User, fields: dict[str, Any]) -> None:
    base: dict[str, Any] = {"user_id": user.id, "type": "goal", "title": "t"}
    assert_rejected(db, Memory(**{**base, **fields}))


@pytest.mark.parametrize(
    ("score", "max_score", "exam_type"),
    [(11, 10, "Prelims"), (-1, 10, "Prelims"), (1, 0, "Prelims"), (5, 10, "Interview")],
)
def test_upsc_practice_rules(
    db: Session, user: User, score: float, max_score: float, exam_type: str
) -> None:
    assert_rejected(
        db,
        UpscPractice(
            user_id=user.id,
            subject="Polity",
            topic="Preamble",
            exam_type=exam_type,
            score=score,
            max_score=max_score,
        ),
    )


def test_upsc_topic_is_unique_per_user(db: Session, user: User) -> None:
    db.add(UpscTopic(user_id=user.id, subject="Polity", topic="Preamble"))
    db.flush()
    assert_rejected(db, UpscTopic(user_id=user.id, subject="Polity", topic="Preamble"))


def test_approval_needs_sha256_fingerprint(db: Session, user: User) -> None:
    assert_rejected(
        db,
        Approval(
            user_id=user.id,
            action_type="email.send",
            payload={},
            payload_fingerprint="not-a-hash",
            expires_at=datetime.now(UTC) + timedelta(minutes=10),
        ),
    )


def test_audit_log_is_append_only(db: Session, user: User) -> None:
    db.add(AuditLog(user_id=user.id, actor="test", event="created"))
    db.flush()
    for stmt in (update(AuditLog).values(event="edited"), delete(AuditLog)):
        with pytest.raises(DBAPIError, match="append-only"), db.begin_nested():
            db.execute(stmt)
