"""Copy the Termux prototype's SQLite database into PostgreSQL.

Usage (from apps/api):
    .venv/bin/python -m app.importers.legacy_sqlite --sqlite PATH --owner-email EMAIL

Runs in one transaction: either everything is imported and the row counts
match, or nothing is written. Refuses to run twice for the same owner.
"""

import argparse
import sqlite3
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import SessionLocal
from app.models import (
    Conversation,
    Department,
    Memory,
    Message,
    UpscPractice,
    UpscRevision,
    UpscTopic,
    User,
)

RECOVERED_TITLE = "Recovered messages (prototype)"


class LegacyImportError(Exception):
    """The import was refused or failed verification; nothing was written."""


@dataclass
class ImportReport:
    source_counts: dict[str, int] = field(default_factory=dict)
    imported_counts: dict[str, int] = field(default_factory=dict)
    orphan_messages: int = 0
    unknown_departments: dict[str, int] = field(default_factory=dict)


def _ts(value: str | None) -> datetime | None:
    # SQLite CURRENT_TIMESTAMP is UTC without a zone marker.
    if not value:
        return None
    parsed = datetime.fromisoformat(value.replace(" ", "T"))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _times(row: sqlite3.Row, *names: str) -> dict[str, datetime]:
    """Only pass timestamps that exist, so missing ones fall back to now()."""
    keys = row.keys()
    return {n: t for n in names if n in keys and (t := _ts(row[n])) is not None}


def _tags(value: str) -> list[str]:
    return [t.strip()[:50] for t in value.split(",") if t.strip()]


def _rows(src: sqlite3.Connection, table: str, tables: set[str]) -> list[sqlite3.Row]:
    if table not in tables:
        return []
    return src.execute(f'SELECT * FROM "{table}" ORDER BY id').fetchall()  # noqa: S608


def import_legacy(sqlite_path: Path, session: Session, owner_email: str) -> ImportReport:
    src = sqlite3.connect(f"file:{sqlite_path}?mode=ro", uri=True)
    src.row_factory = sqlite3.Row
    try:
        return _import(src, session, owner_email)
    finally:
        src.close()


def _import(src: sqlite3.Connection, session: Session, owner_email: str) -> ImportReport:
    if src.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
        raise LegacyImportError("SQLite integrity check failed")
    tables = {
        r[0] for r in src.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    }

    user = session.scalar(select(User).where(User.email == owner_email))
    if user is None:
        user = User(email=owner_email)
        session.add(user)
        session.flush()
    for model in (Conversation, Memory, UpscTopic, UpscPractice, UpscRevision):
        if session.scalar(select(func.count()).select_from(model).where(model.user_id == user.id)):
            raise LegacyImportError(f"{owner_email} already has data; refusing to import twice")

    report = ImportReport()
    known_departments = set(session.scalars(select(Department.id)))

    conversations = _rows(src, "conversations", tables)
    conv_ids: dict[int, Conversation] = {}
    for row in conversations:
        conv = Conversation(
            user_id=user.id,
            title=(row["title"] or "New conversation")[:200],
            **_times(row, "created_at", "updated_at"),
        )
        conv_ids[row["id"]] = conv
        session.add(conv)
    session.flush()

    recovered: Conversation | None = None
    messages = _rows(src, "messages", tables)
    for row in messages:
        target = conv_ids.get(row["conversation_id"])
        if target is None:
            if recovered is None:
                recovered = Conversation(user_id=user.id, title=RECOVERED_TITLE)
                session.add(recovered)
                session.flush()
            target = recovered
            report.orphan_messages += 1
        department = row["department_id"]
        if department is not None and department not in known_departments:
            report.unknown_departments[department] = (
                report.unknown_departments.get(department, 0) + 1
            )
            department = None
        session.add(
            Message(
                conversation_id=target.id,
                role=row["role"],
                content=row["content"],
                department_id=department,
                **_times(row, "created_at"),
            )
        )

    notes = _rows(src, "notes", tables)
    for row in notes:
        times = _times(row, "created_at", "updated_at")
        times.setdefault("updated_at", times.get("created_at", datetime.now(UTC)))
        session.add(
            Memory(
                user_id=user.id,
                type="general",
                title=row["title"][:200],
                content=row["content"] or "",
                category=row["category"],
                source=row["source"],
                importance=row["importance"],
                tags=_tags(row["tags"]),
                **times,
            )
        )

    topics = _rows(src, "upsc_topics", tables)
    for row in topics:
        session.add(
            UpscTopic(
                user_id=user.id,
                subject=row["subject"],
                topic=row["topic"],
                status=row["status"],
                confidence=row["confidence"],
                **_times(row, "updated_at"),
            )
        )

    practice = _rows(src, "upsc_practice", tables)
    for row in practice:
        session.add(
            UpscPractice(
                user_id=user.id,
                subject=row["subject"],
                topic=row["topic"],
                exam_type=row["exam_type"],
                score=row["score"],
                max_score=row["max_score"],
                feedback=row["feedback"],
                **_times(row, "created_at"),
            )
        )

    revisions = _rows(src, "upsc_revision", tables)
    for row in revisions:
        session.add(
            UpscRevision(
                user_id=user.id,
                subject=row["subject"],
                topic=row["topic"],
                due_date=date.fromisoformat(row["due_date"]),
                completed=bool(row["completed"]),
                **_times(row, "created_at"),
            )
        )
    session.flush()

    expected: dict[str, tuple[int, Any]] = {
        "conversations": (len(conversations) + (recovered is not None), Conversation),
        "messages": (len(messages), Message),
        "notes": (len(notes), Memory),
        "upsc_topics": (len(topics), UpscTopic),
        "upsc_practice": (len(practice), UpscPractice),
        "upsc_revision": (len(revisions), UpscRevision),
    }
    for name, (count, model) in expected.items():
        report.source_counts[name] = count
        stmt = select(func.count()).select_from(model)
        if model is Message:
            stmt = stmt.join(Conversation).where(Conversation.user_id == user.id)
        else:
            stmt = stmt.where(model.user_id == user.id)
        report.imported_counts[name] = session.scalar(stmt) or 0
    if report.imported_counts != report.source_counts:
        raise LegacyImportError(
            f"Row counts differ: source {report.source_counts} vs {report.imported_counts}"
        )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("--sqlite", type=Path, required=True)
    parser.add_argument("--owner-email", required=True)
    args = parser.parse_args()
    if not args.sqlite.is_file():
        parser.error(f"not a file: {args.sqlite}")

    target = make_url(get_settings().database_url)
    print(f"Importing into database '{target.database}' on {target.host}")
    with SessionLocal() as session:
        report = import_legacy(args.sqlite, session, args.owner_email)
        session.commit()
    for name, count in report.imported_counts.items():
        print(f"  {name:15} {count:5}  (source {report.source_counts[name]})")
    if report.orphan_messages:
        print(f"  {report.orphan_messages} orphan messages kept in '{RECOVERED_TITLE}'")
    if report.unknown_departments:
        print(f"  unknown departments cleared: {report.unknown_departments}")
    print("Done: counts verified.")


if __name__ == "__main__":
    main()
