"""Database tables. Shapes follow docs/blueprint (diagrams 01, 04, 05, 06).

Allowed values are CHECK constraints rather than Postgres ENUM types so that
adding a value later is a one-line migration.
"""

from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    cast,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import UserDefinedType

from app.db import Base

MESSAGE_ROLES = ("user", "assistant", "system")
# "general" holds memories not yet classified (e.g. imported prototype notes).
MEMORY_TYPES = ("preference", "goal", "project", "learning", "research", "temporary", "general")
CLAIM_STATUSES = ("confirmed", "developing", "disputed", "unverified")
CLAIM_STANCES = ("supports", "contradicts")
RESEARCH_METHODS = ("research", "verify", "discover", "auto_verify", "multi_verify", "chat")
UPSC_TOPIC_STATUSES = ("not_started", "in_progress", "completed")
UPSC_EXAM_TYPES = ("Prelims", "Mains", "Sociology Optional", "CSAT")
RUN_STATUSES = ("planned", "running", "paused", "completed", "failed", "cancelled")
STEP_STATUSES = ("pending", "running", "done", "skipped", "failed")
APPROVAL_STATUSES = ("pending", "approved", "rejected", "expired", "executed", "failed")


def _in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


def _created() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), server_default=func.now())


def _owner() -> Mapped[int]:
    return mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True)
    display_name: Mapped[str] = mapped_column(String(100), default="")
    # argon2 hash; None means the account cannot log in yet.
    password_hash: Mapped[str | None] = mapped_column(String(255))
    # Privacy (blueprint diagram 05): saved memories reach the AI provider only if True.
    share_memories_with_ai: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false"
    )
    # When no keyword matches, let the AI choose the department (uses one extra AI call).
    ai_routing: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    created_at: Mapped[datetime] = _created()


class UserSession(Base):
    """A login session. Only the SHA-256 of the cookie token is stored."""

    __tablename__ = "user_sessions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = _owner()
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = _created()
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_seen_at: Mapped[datetime] = _created()


class LoginAttempt(Base):
    """Failed logins, for rate limiting that works on serverless hosting."""

    __tablename__ = "login_attempts"
    __table_args__ = (Index("ix_login_attempts_created_at", "created_at"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    email: Mapped[str] = mapped_column(String(320), index=True)
    ip_address: Mapped[str] = mapped_column(String(64), index=True)
    created_at: Mapped[datetime] = _created()


class Department(Base):
    __tablename__ = "departments"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(SmallInteger, unique=True)


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = _owner()
    title: Mapped[str] = mapped_column(String(200), default="New conversation")
    created_at: Mapped[datetime] = _created()
    updated_at: Mapped[datetime] = _created()


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (
        CheckConstraint(_in("role", MESSAGE_ROLES), name="role_valid"),
        Index("ix_messages_conversation_id_id", "conversation_id", "id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"))
    role: Mapped[str] = mapped_column(String(20))
    content: Mapped[str] = mapped_column(Text)
    department_id: Mapped[str | None] = mapped_column(ForeignKey("departments.id"))
    # Set when the reply was researched from sources ("Research this" in chat).
    research_report_id: Mapped[int | None] = mapped_column(
        ForeignKey("research_reports.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = _created()


class Memory(Base):
    __tablename__ = "memories"
    __table_args__ = (
        CheckConstraint(_in("type", MEMORY_TYPES), name="type_valid"),
        CheckConstraint("importance BETWEEN 1 AND 5", name="importance_range"),
        CheckConstraint("confidence BETWEEN 0 AND 1", name="confidence_range"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = _owner()
    type: Mapped[str] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(String(200))
    content: Mapped[str] = mapped_column(Text, default="")
    category: Mapped[str] = mapped_column(String(50), default="general")
    source: Mapped[str] = mapped_column(String(100), default="user")
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    importance: Mapped[int] = mapped_column(SmallInteger, default=3)
    tags: Mapped[list[str]] = mapped_column(ARRAY(String(50)), default=list)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = _created()
    updated_at: Mapped[datetime] = _created()


class ResearchReport(Base):
    """One research run (blueprint diagram 04): question, answer, sources and claims."""

    __tablename__ = "research_reports"
    __table_args__ = (CheckConstraint(_in("method", RESEARCH_METHODS), name="method_valid"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = _owner()
    question: Mapped[str] = mapped_column(Text)
    answer: Mapped[str] = mapped_column(Text)
    method: Mapped[str] = mapped_column(String(20))
    department_id: Mapped[str | None] = mapped_column(ForeignKey("departments.id"))
    ai_connected: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = _created()


class ResearchSource(Base):
    """A source seen in research, de-duplicated per user by URL."""

    __tablename__ = "research_sources"
    __table_args__ = (UniqueConstraint("user_id", "url"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = _owner()
    url: Mapped[str] = mapped_column(Text)
    title: Mapped[str] = mapped_column(Text, default="")
    excerpt: Mapped[str] = mapped_column(Text, default="", server_default="")
    provider: Mapped[str] = mapped_column(String(50), default="", server_default="")
    publisher: Mapped[str] = mapped_column(String(200), default="")
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    fetched_at: Mapped[datetime] = _created()


class ReportSource(Base):
    """Which sources a report used, under the reference shown in its answer ([S1], [S2]...)."""

    __tablename__ = "report_sources"

    report_id: Mapped[int] = mapped_column(
        ForeignKey("research_reports.id", ondelete="CASCADE"), primary_key=True
    )
    ref: Mapped[str] = mapped_column(String(5), primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("research_sources.id", ondelete="CASCADE"))


class ResearchClaim(Base):
    __tablename__ = "research_claims"
    __table_args__ = (CheckConstraint(_in("status", CLAIM_STATUSES), name="status_valid"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = _owner()
    report_id: Mapped[int | None] = mapped_column(
        ForeignKey("research_reports.id", ondelete="CASCADE"), index=True
    )
    topic: Mapped[str] = mapped_column(String(200))
    text: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="unverified")
    department_id: Mapped[str | None] = mapped_column(ForeignKey("departments.id"))
    created_at: Mapped[datetime] = _created()


class ClaimSource(Base):
    __tablename__ = "claim_sources"
    __table_args__ = (CheckConstraint(_in("stance", CLAIM_STANCES), name="stance_valid"),)

    claim_id: Mapped[int] = mapped_column(
        ForeignKey("research_claims.id", ondelete="CASCADE"), primary_key=True
    )
    source_id: Mapped[int] = mapped_column(
        ForeignKey("research_sources.id", ondelete="CASCADE"), primary_key=True
    )
    stance: Mapped[str] = mapped_column(String(12), default="supports", server_default="supports")


class UpscTopic(Base):
    __tablename__ = "upsc_topics"
    __table_args__ = (
        UniqueConstraint("user_id", "subject", "topic"),
        CheckConstraint(_in("status", UPSC_TOPIC_STATUSES), name="status_valid"),
        CheckConstraint("confidence BETWEEN 0 AND 5", name="confidence_range"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = _owner()
    subject: Mapped[str] = mapped_column(String(200))
    topic: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(20), default="not_started")
    confidence: Mapped[int] = mapped_column(SmallInteger, default=0)
    updated_at: Mapped[datetime] = _created()


class UpscPractice(Base):
    __tablename__ = "upsc_practice"
    __table_args__ = (
        CheckConstraint(_in("exam_type", UPSC_EXAM_TYPES), name="exam_type_valid"),
        CheckConstraint("max_score > 0 AND score >= 0 AND score <= max_score", name="score_range"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = _owner()
    subject: Mapped[str] = mapped_column(String(200))
    topic: Mapped[str] = mapped_column(String(200))
    exam_type: Mapped[str] = mapped_column(String(30))
    score: Mapped[float] = mapped_column(Float)
    max_score: Mapped[float] = mapped_column(Float)
    feedback: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = _created()


class UpscRevision(Base):
    __tablename__ = "upsc_revisions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = _owner()
    subject: Mapped[str] = mapped_column(String(200))
    topic: Mapped[str] = mapped_column(String(200))
    due_date: Mapped[date] = mapped_column(Date)
    completed: Mapped[bool] = mapped_column(Boolean, default=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = _created()


class DepartmentItem(Base):
    """Generic record for specialist departments (M9): tasks, habits, goals, flashcards,
    clients, volunteers, watchlist entries, drafts... `kind` names the record type
    within the department; `data` holds kind-specific fields validated by that
    department's own schema (see app/depts/)."""

    __tablename__ = "department_items"
    __table_args__ = (
        Index("ix_department_items_user_dept_kind", "user_id", "department_id", "kind"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = _owner()
    department_id: Mapped[str] = mapped_column(ForeignKey("departments.id"))
    kind: Mapped[str] = mapped_column(String(40))
    title: Mapped[str] = mapped_column(String(300))
    body: Mapped[str] = mapped_column(Text, default="", server_default="")
    data: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, server_default="{}")
    status: Mapped[str] = mapped_column(String(30), default="open", server_default="open")
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = _created()
    updated_at: Mapped[datetime] = _created()


EMBEDDING_DIMS = 768
KNOWLEDGE_SOURCE_KINDS = (
    "syllabus",
    "pyq",
    "ca_note",
    "answer",
    "study_note",
    "mistake",
    "memory",
)


class Vector(UserDefinedType[list[float]]):
    """pgvector `vector(n)` without an extra Python dependency (values travel as '[x,y,...]')."""

    cache_ok = True

    def __init__(self, dims: int) -> None:
        self.dims = dims

    def get_col_spec(self, **kw: Any) -> str:
        return f"vector({self.dims})"

    def bind_expression(self, bindvalue: Any) -> Any:
        return cast(bindvalue, self)

    def bind_processor(self, dialect: Any) -> Any:
        def process(value: list[float] | None) -> str | None:
            return None if value is None else "[" + ",".join(repr(float(v)) for v in value) + "]"

        return process

    def result_processor(self, dialect: Any, coltype: Any) -> Any:
        def process(value: str | None) -> list[float] | None:
            if value is None:
                return None
            return [float(v) for v in value.strip("[]").split(",") if v]

        return process


class KnowledgeChunk(Base):
    """One retrievable piece of the owner's knowledge base (UPSC mentor, M9c).

    Rebuilt incrementally from its sources (syllabus, PYQs, CA notes, answers, notes,
    mistakes and, only when sharing is on, memories); see app/knowledge/store.py."""

    __tablename__ = "knowledge_chunks"
    __table_args__ = (
        UniqueConstraint("user_id", "content_hash"),
        CheckConstraint(_in("source_kind", KNOWLEDGE_SOURCE_KINDS), name="source_kind_valid"),
        Index("ix_knowledge_chunks_user_dept_kind", "user_id", "department_id", "source_kind"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = _owner()
    department_id: Mapped[str] = mapped_column(ForeignKey("departments.id"))
    source_kind: Mapped[str] = mapped_column(String(20))
    source_ref: Mapped[str] = mapped_column(String(100))
    title: Mapped[str] = mapped_column(String(300))
    text: Mapped[str] = mapped_column(Text)
    content_hash: Mapped[str] = mapped_column(String(64))
    embedding: Mapped[list[float] | None] = mapped_column(Vector(EMBEDDING_DIMS))
    embedding_model: Mapped[str | None] = mapped_column(String(60))
    created_at: Mapped[datetime] = _created()


class Approval(Base):
    """One proposed action awaiting the owner (blueprint diagram 06); see app/approvals."""

    __tablename__ = "approvals"
    __table_args__ = (
        CheckConstraint(_in("status", APPROVAL_STATUSES), name="status_valid"),
        CheckConstraint("payload_fingerprint ~ '^[0-9a-f]{64}$'", name="fingerprint_sha256"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = _owner()
    department_id: Mapped[str | None] = mapped_column(ForeignKey("departments.id"))
    action_type: Mapped[str] = mapped_column(String(50))
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
    payload_fingerprint: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(20), default="pending")
    created_at: Mapped[datetime] = _created()
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    executed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    result: Mapped[dict[str, Any] | None] = mapped_column(JSONB)


class AuditLog(Base):
    """Append-only: a database trigger rejects UPDATE and DELETE."""

    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    # No ON DELETE action: audit rows are permanent, so a user with history cannot be deleted.
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    actor: Mapped[str] = mapped_column(String(100))
    event: Mapped[str] = mapped_column(String(100))
    approval_id: Mapped[int | None] = mapped_column(ForeignKey("approvals.id"))
    details: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = _created()


class OrchestrationRun(Base):
    """One goal planned across departments (blueprint diagrams 02 and 03); see app/orchestrator."""

    __tablename__ = "orchestration_runs"
    __table_args__ = (CheckConstraint(_in("status", RUN_STATUSES), name="status_valid"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = _owner()
    goal: Mapped[str] = mapped_column(Text)
    options: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    plan_method: Mapped[str] = mapped_column(String(20))  # "ai" | "keyword" | "user"
    status: Mapped[str] = mapped_column(String(20), default="planned")
    result: Mapped[str | None] = mapped_column(Text)
    ai_connected: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = _created()
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class OrchestrationStep(Base):
    __tablename__ = "orchestration_steps"
    __table_args__ = (
        CheckConstraint(_in("status", STEP_STATUSES), name="status_valid"),
        UniqueConstraint("run_id", "position", name="run_position"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    run_id: Mapped[int] = mapped_column(
        ForeignKey("orchestration_runs.id", ondelete="CASCADE"), index=True
    )
    position: Mapped[int] = mapped_column(SmallInteger)
    department_id: Mapped[str] = mapped_column(ForeignKey("departments.id"))
    title: Mapped[str] = mapped_column(String(200))
    instruction: Mapped[str] = mapped_column(Text)
    needs_research: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    output: Mapped[str | None] = mapped_column(Text)
    sources: Mapped[int] = mapped_column(SmallInteger, default=0)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
