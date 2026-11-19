"""UPSC learning records, ported from legacy/core/upsc_records.py.

Validation lives in the request schemas (app/upsc/schemas.py) and the
database CHECK constraints; these functions only write.
"""

from datetime import date

from sqlalchemy import func, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import UpscPractice, UpscRevision, UpscTopic


def record_practice(
    session: Session,
    user_id: int,
    subject: str,
    topic: str,
    exam_type: str,
    score: float,
    max_score: float,
    feedback: str = "",
) -> int:
    practice = UpscPractice(
        user_id=user_id,
        subject=subject,
        topic=topic,
        exam_type=exam_type,
        score=score,
        max_score=max_score,
        feedback=feedback,
    )
    session.add(practice)
    session.commit()
    return practice.id


def update_topic(
    session: Session, user_id: int, subject: str, topic: str, status: str, confidence: int
) -> None:
    """Create the topic, or update its status and confidence if it exists."""
    stmt = insert(UpscTopic).values(
        user_id=user_id, subject=subject, topic=topic, status=status, confidence=confidence
    )
    session.execute(
        stmt.on_conflict_do_update(
            index_elements=["user_id", "subject", "topic"],
            set_={"status": status, "confidence": confidence, "updated_at": func.now()},
        )
    )
    session.commit()


def schedule_revision(
    session: Session, user_id: int, subject: str, topic: str, due_date: date
) -> int:
    revision = UpscRevision(user_id=user_id, subject=subject, topic=topic, due_date=due_date)
    session.add(revision)
    session.commit()
    return revision.id


def complete_revision(session: Session, user_id: int, revision_id: int) -> bool:
    """Mark a pending revision done; False if it doesn't exist or was already done."""
    done = session.execute(
        update(UpscRevision)
        .where(
            UpscRevision.id == revision_id,
            UpscRevision.user_id == user_id,
            UpscRevision.completed.is_(False),
        )
        .values(completed=True, completed_at=func.now())
        .returning(UpscRevision.id)
    ).first()
    session.commit()
    return done is not None
