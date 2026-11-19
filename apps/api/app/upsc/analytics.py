"""UPSC progress and analytics, ported from legacy upsc_progress.py and upsc_analytics.py.

Computed in Python over one user's rows: personal data volumes are small and
this keeps the prototype's exact rounding and ordering rules readable.
"""

from collections import defaultdict
from datetime import date, datetime
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import UpscPractice, UpscRevision, UpscTopic

WEAK_PERCENT = 60
LOW_CONFIDENCE = 2
LIST_LIMIT = 20


def today() -> date:
    return datetime.now(ZoneInfo(get_settings().timezone)).date()


def _practice(session: Session, user_id: int) -> list[UpscPractice]:
    return list(session.scalars(select(UpscPractice).where(UpscPractice.user_id == user_id)))


def _topics(session: Session, user_id: int) -> list[UpscTopic]:
    return list(session.scalars(select(UpscTopic).where(UpscTopic.user_id == user_id)))


def _revisions(session: Session, user_id: int) -> list[UpscRevision]:
    return list(session.scalars(select(UpscRevision).where(UpscRevision.user_id == user_id)))


def _by_subject(practice: list[UpscPractice]) -> dict[str, tuple[int, float, float]]:
    totals: dict[str, list[float]] = defaultdict(lambda: [0, 0.0, 0.0])
    for p in practice:
        t = totals[p.subject]
        t[0] += 1
        t[1] += p.score
        t[2] += p.max_score
    return {s: (int(t[0]), t[1], t[2]) for s, t in totals.items()}


def progress_summary(session: Session, user_id: int, on: date | None = None) -> dict[str, Any]:
    on = on or today()
    subjects: list[dict[str, Any]] = [
        {
            "subject": subject,
            "attempts": attempts,
            "percentage": round(100 * earned / possible, 1) if possible else None,
        }
        for subject, (attempts, earned, possible) in _by_subject(
            _practice(session, user_id)
        ).items()
    ]
    subjects.sort(key=lambda s: (s["percentage"] is not None, s["percentage"] or 0, s["subject"]))

    status_counts: dict[str, int] = defaultdict(int)
    for t in _topics(session, user_id):
        status_counts[t.status] += 1

    pending = sorted(
        (r for r in _revisions(session, user_id) if not r.completed),
        key=lambda r: (r.due_date, r.id),
    )[:LIST_LIMIT]

    return {
        "subjects": subjects,
        "weak_subjects": [
            s for s in subjects if s["percentage"] is not None and s["percentage"] < WEAK_PERCENT
        ],
        "topic_status": [
            {"status": status, "total": total} for status, total in sorted(status_counts.items())
        ],
        "pending_revisions": [
            {
                "id": r.id,
                "subject": r.subject,
                "topic": r.topic,
                "due_date": r.due_date.isoformat(),
                "overdue": r.due_date < on,
            }
            for r in pending
        ],
        "practice_attempts": sum(s["attempts"] for s in subjects),
        "has_practice_data": bool(subjects),
    }


def analytics_summary(session: Session, user_id: int, on: date | None = None) -> dict[str, Any]:
    on = on or today()
    practice = _practice(session, user_id)
    earned = sum(p.score for p in practice)
    possible = sum(p.max_score for p in practice)

    topics = _topics(session, user_id)
    revisions = _revisions(session, user_id)
    low = sorted(
        (t for t in topics if t.confidence <= LOW_CONFIDENCE and t.status != "completed"),
        key=lambda t: (t.confidence, t.subject, t.topic),
    )[:LIST_LIMIT]

    return {
        "practice": {
            "attempts": len(practice),
            "total_score": earned,
            "total_max_score": possible,
            "accuracy_percent": round(100 * earned / possible, 2) if possible else None,
        },
        "subjects": [
            {
                "subject": subject,
                "attempts": attempts,
                "accuracy_percent": round(100 * got / out_of, 2) if out_of else None,
            }
            for subject, (attempts, got, out_of) in sorted(_by_subject(practice).items())
        ],
        "topics": {
            "total": len(topics),
            "completed": sum(t.status == "completed" for t in topics),
            "in_progress": sum(t.status == "in_progress" for t in topics),
            "not_started": sum(t.status == "not_started" for t in topics),
            "average_confidence": (
                round(sum(t.confidence for t in topics) / len(topics), 2) if topics else None
            ),
        },
        "revisions": {
            "pending": sum(not r.completed for r in revisions),
            "overdue": sum(not r.completed and r.due_date < on for r in revisions),
            "completed": sum(r.completed for r in revisions),
        },
        "low_confidence_topics": [
            {"subject": t.subject, "topic": t.topic, "confidence": t.confidence} for t in low
        ],
    }
