"""Validated UPSC learning-record operations for MY SOUL AI."""
import sqlite3
from datetime import date
from pathlib import Path
from core.upsc_progress import DB


def clean_text(value, field):
    if not isinstance(value, str):
        raise ValueError(field + ' must be text')
    value = value.strip()
    if not value or len(value) > 200:
        raise ValueError(field + ' must contain 1–200 characters')
    return value


def connect(db_path):
    path = Path(db_path)
    if not path.is_file():
        raise FileNotFoundError(path)
    con = sqlite3.connect(path)
    con.execute('PRAGMA busy_timeout=5000')
    return con


def record_practice(subject, topic, exam_type, score, max_score,
                    feedback='', db_path=DB):
    subject = clean_text(subject, 'subject')
    topic = clean_text(topic, 'topic')
    exam_type = clean_text(exam_type, 'exam_type')

    if exam_type not in (
        'Prelims', 'Mains', 'Sociology Optional', 'CSAT'
    ):
        raise ValueError('Unsupported exam_type')

    if isinstance(score, bool) or isinstance(max_score, bool):
        raise ValueError('Scores must be numbers')

    import math
    if not all(
        isinstance(x, (int, float)) and math.isfinite(x)
        for x in (score, max_score)
    ):
        raise ValueError('Scores must be finite numbers')

    if max_score <= 0 or score < 0 or score > max_score:
        raise ValueError(
            'Scores must satisfy 0 <= score <= max_score '
            'and max_score > 0'
        )

    if not isinstance(feedback, str) or len(feedback) > 2000:
        raise ValueError('Invalid feedback')

    with connect(db_path) as con:
        cur = con.execute("""
            INSERT INTO upsc_practice
            (subject, topic, exam_type, score, max_score, feedback)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            subject, topic, exam_type,
            score, max_score, feedback
        ))
        return cur.lastrowid


def update_topic(
    subject, topic, status, confidence=0, db_path=DB
):
    subject = clean_text(subject, 'subject')
    topic = clean_text(topic, 'topic')

    if status not in (
        'not_started', 'in_progress', 'completed'
    ):
        raise ValueError('Unsupported topic status')

    if type(confidence) is not int or not 0 <= confidence <= 5:
        raise ValueError(
            'Confidence must be an integer from 0 to 5'
        )

    with connect(db_path) as con:
        con.execute("""
            INSERT INTO upsc_topics
            (subject, topic, status, confidence)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(subject, topic) DO UPDATE SET
                status=excluded.status,
                confidence=excluded.confidence,
                updated_at=CURRENT_TIMESTAMP
        """, (subject, topic, status, confidence))


def schedule_revision(
    subject, topic, due_date, db_path=DB
):
    subject = clean_text(subject, 'subject')
    topic = clean_text(topic, 'topic')

    if not isinstance(due_date, str):
        raise ValueError('due_date must be YYYY-MM-DD')

    try:
        parsed = date.fromisoformat(due_date)
    except ValueError:
        raise ValueError('Invalid due_date') from None

    if parsed.isoformat() != due_date:
        raise ValueError('due_date must be YYYY-MM-DD')

    with connect(db_path) as con:
        cur = con.execute("""
            INSERT INTO upsc_revision
            (subject, topic, due_date)
            VALUES (?, ?, ?)
        """, (subject, topic, due_date))
        return cur.lastrowid


def complete_revision(revision_id, db_path=DB):
    if type(revision_id) is not int or revision_id <= 0:
        raise ValueError('Invalid revision ID')

    with connect(db_path) as con:
        cur = con.execute("""
            UPDATE upsc_revision SET completed=1
            WHERE id=? AND completed=0
        """, (revision_id,))
        return cur.rowcount == 1
