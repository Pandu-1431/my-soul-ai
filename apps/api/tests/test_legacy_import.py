"""Importer tests use a made-up SQLite file with the prototype's exact schema."""

import sqlite3
from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.importers.legacy_sqlite import RECOVERED_TITLE, LegacyImportError, import_legacy
from app.models import Conversation, Memory, Message, UpscPractice, UpscRevision, UpscTopic

# Copied from the prototype (legacy/core/database.py and the phone database).
LEGACY_SCHEMA = """
CREATE TABLE conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL DEFAULT 'New conversation',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    department_id TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE notes (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, content TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP, category TEXT NOT NULL DEFAULT 'general',
    source TEXT NOT NULL DEFAULT 'user', importance INTEGER NOT NULL DEFAULT 3,
    tags TEXT NOT NULL DEFAULT '', updated_at DATETIME);
CREATE TABLE upsc_practice (id INTEGER PRIMARY KEY AUTOINCREMENT, subject TEXT NOT NULL,
    topic TEXT NOT NULL, exam_type TEXT NOT NULL, score REAL NOT NULL,
    max_score REAL NOT NULL CHECK(max_score > 0), feedback TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE upsc_revision (id INTEGER PRIMARY KEY AUTOINCREMENT, subject TEXT NOT NULL,
    topic TEXT NOT NULL, due_date TEXT NOT NULL,
    completed INTEGER NOT NULL DEFAULT 0 CHECK(completed IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE upsc_topics (id INTEGER PRIMARY KEY AUTOINCREMENT, subject TEXT NOT NULL,
    topic TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'not_started',
    confidence INTEGER NOT NULL DEFAULT 0 CHECK(confidence BETWEEN 0 AND 5),
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, UNIQUE(subject, topic));
"""

OWNER = "owner@example.com"


@pytest.fixture
def legacy_db(tmp_path: Path) -> Path:
    path = tmp_path / "legacy.db"
    con = sqlite3.connect(path)
    con.executescript(LEGACY_SCHEMA)
    con.executescript(
        """
        INSERT INTO conversations (id, title, created_at, updated_at)
            VALUES (1, 'Polity doubts', '2026-11-16 15:24:45', '2026-11-16 15:30:00'),
                   (2, 'Plan my day', '2026-11-17 08:00:00', '2026-11-17 08:05:00');
        INSERT INTO messages (conversation_id, role, content, department_id, created_at) VALUES
            (1, 'user', 'What is the Preamble?', 'upsc', '2026-11-16 15:24:45'),
            (1, 'assistant', 'The Preamble is...', 'upsc', '2026-11-16 15:24:50'),
            (2, 'user', 'Plan my day', 'daily_life', '2026-11-17 08:00:00'),
            (2, 'assistant', 'Here is a plan', 'astrology', '2026-11-17 08:00:05'),
            (99, 'user', 'Message whose conversation was deleted', NULL, '2026-11-18 10:00:00');
        INSERT INTO notes (title, content, category, source, importance, tags, created_at)
            VALUES ('Exam date', 'Prelims in May', 'general', 'user', 5, 'upsc, exam ,',
                    '2026-11-16 10:00:00');
        INSERT INTO upsc_topics (subject, topic, status, confidence)
            VALUES ('Polity', 'Preamble', 'in_progress', 3);
        INSERT INTO upsc_practice (subject, topic, exam_type, score, max_score)
            VALUES ('Polity', 'Preamble', 'Prelims', 7, 10);
        INSERT INTO upsc_revision (subject, topic, due_date, completed)
            VALUES ('Polity', 'Preamble', '2026-12-01', 1);
        """
    )
    con.commit()
    con.close()
    return path


def test_imports_everything_and_counts_match(db: Session, legacy_db: Path) -> None:
    report = import_legacy(legacy_db, db, OWNER)

    assert report.imported_counts == report.source_counts
    assert report.imported_counts == {
        "conversations": 3,  # two real + one for the orphan
        "messages": 5,
        "notes": 1,
        "upsc_topics": 1,
        "upsc_practice": 1,
        "upsc_revision": 1,
    }
    assert report.orphan_messages == 1
    assert report.unknown_departments == {"astrology": 1}


def test_keeps_titles_timestamps_and_departments(db: Session, legacy_db: Path) -> None:
    import_legacy(legacy_db, db, OWNER)

    conv = db.scalars(select(Conversation).where(Conversation.title == "Polity doubts")).one()
    assert conv.created_at == datetime(2026, 11, 16, 15, 24, 45, tzinfo=UTC)
    msgs = db.scalars(
        select(Message).where(Message.conversation_id == conv.id).order_by(Message.id)
    ).all()
    assert [(m.role, m.department_id) for m in msgs] == [("user", "upsc"), ("assistant", "upsc")]

    recovered = db.scalars(select(Conversation).where(Conversation.title == RECOVERED_TITLE)).one()
    assert db.scalars(select(Message.content).where(Message.conversation_id == recovered.id)).all()


def test_notes_become_unclassified_memories(db: Session, legacy_db: Path) -> None:
    import_legacy(legacy_db, db, OWNER)

    memory = db.scalars(select(Memory)).one()
    assert (memory.type, memory.title, memory.importance) == ("general", "Exam date", 5)
    assert memory.tags == ["upsc", "exam"]
    assert memory.updated_at == memory.created_at


def test_upsc_records_are_copied(db: Session, legacy_db: Path) -> None:
    import_legacy(legacy_db, db, OWNER)

    assert db.scalars(select(UpscTopic.status)).one() == "in_progress"
    assert db.scalars(select(UpscPractice.score)).one() == 7
    revision = db.scalars(select(UpscRevision)).one()
    assert (revision.due_date.isoformat(), revision.completed) == ("2026-12-01", True)


def test_refuses_to_import_twice(db: Session, legacy_db: Path) -> None:
    import_legacy(legacy_db, db, OWNER)
    with pytest.raises(LegacyImportError, match="refusing to import twice"):
        import_legacy(legacy_db, db, OWNER)


def test_source_file_is_never_modified(db: Session, legacy_db: Path) -> None:
    before = legacy_db.read_bytes()
    import_legacy(legacy_db, db, OWNER)
    assert legacy_db.read_bytes() == before
