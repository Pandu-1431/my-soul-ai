"""Relevant-memory retrieval, ported from legacy/core/brain.py retrieve_memories().

Each search word scores by where it appears (title 5, tags 4, category 3,
content 1). Ranking: score, then words matched, then importance, then newest.
"""

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import Memory
from app.services.memories import not_expired, search_words

FIELD_WEIGHTS = (("title", 5), ("tags", 4), ("category", 3), ("content", 1))
MAX_LIMIT = 20


def _fields(memory: Memory) -> dict[str, str]:
    return {
        "title": memory.title.lower(),
        "tags": ", ".join(memory.tags).lower(),
        "category": memory.category.lower(),
        "content": memory.content.lower(),
    }


def relevant_memories(session: Session, user_id: int, query: str, limit: int = 5) -> list[Memory]:
    words = search_words(query)
    if not words:
        return []
    limit = max(1, min(limit, MAX_LIMIT))

    # Narrow in SQL to memories mentioning any word, then rank exactly like the prototype.
    tags_text = func.array_to_string(Memory.tags, ", ")
    conditions = []
    for word in words:
        pattern = f"%{word}%"
        conditions += [
            Memory.title.ilike(pattern),
            Memory.content.ilike(pattern),
            Memory.category.ilike(pattern),
            tags_text.ilike(pattern),
        ]
    candidates = session.scalars(
        select(Memory).where(Memory.user_id == user_id, not_expired(), or_(*conditions))
    ).all()

    ranked = []
    for memory in candidates:
        fields = _fields(memory)
        score = matches = 0
        for word in words:
            weight = sum(w for field, w in FIELD_WEIGHTS if word in fields[field])
            if weight:
                matches += 1
                score += weight
        if matches:
            ranked.append((score, matches, memory.importance, memory.id, memory))
    ranked.sort(key=lambda item: item[:4], reverse=True)
    return [item[4] for item in ranked[:limit]]
