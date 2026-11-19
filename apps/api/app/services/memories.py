import re
from datetime import UTC, datetime, timedelta

from sqlalchemy import ColumnElement, Select, func, or_, select

from app.models import Memory

# Ported from the prototype's GET /memories keyword search.
STOP_WORDS = frozenset(
    "the and for with from that this have has are was were you your help please about "
    "what when where how can me my into prepare".split()
)
MAX_SEARCH_WORDS = 8


TEMPORARY_LIFETIME = timedelta(days=7)


def apply_retention(memory: Memory) -> None:
    """Retention rule (blueprint diagram 05): temporary memories expire after 7 days
    unless the owner chose a date."""
    if memory.type == "temporary" and memory.expires_at is None:
        memory.expires_at = datetime.now(UTC) + TEMPORARY_LIFETIME


def not_expired() -> ColumnElement[bool]:
    return or_(Memory.expires_at.is_(None), Memory.expires_at > func.now())


def search_words(query: str) -> list[str]:
    words = re.findall(r"[a-zA-Z0-9]+", query.lower())
    unique = dict.fromkeys(w for w in words if len(w) > 2 and w not in STOP_WORDS)
    return list(unique)[:MAX_SEARCH_WORDS]


def search_memories(
    user_id: int, query: str = "", category: str = "", memory_type: str = "", limit: int = 50
) -> Select[Memory]:
    """Every search word must appear in the title, content, category or tags."""
    stmt = select(Memory).where(Memory.user_id == user_id, not_expired())
    tags_text = func.array_to_string(Memory.tags, " ")
    for word in search_words(query):
        pattern = f"%{word}%"
        stmt = stmt.where(
            or_(
                Memory.title.ilike(pattern),
                Memory.content.ilike(pattern),
                Memory.category.ilike(pattern),
                tags_text.ilike(pattern),
            )
        )
    if category:
        stmt = stmt.where(Memory.category == category)
    if memory_type:
        stmt = stmt.where(Memory.type == memory_type)
    return stmt.order_by(Memory.importance.desc(), Memory.id.desc()).limit(limit)
