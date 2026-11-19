"""
MY SOUL AI - Unified Memory Search v1.

Combines saved notes and optional conversation search.
Local and read-only. No external AI calls.
"""

from core.memory_intelligence import search_memory_intelligence
from core.conversation_memory import search_conversation_memory


def search_unified_memory(
    query,
    limit=5,
    include_conversations=False
):
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query cannot be empty")

    query = query.strip()

    if isinstance(limit, bool) or not isinstance(limit, int):
        raise ValueError("Limit must be an integer")

    if not 1 <= limit <= 20:
        raise ValueError("Limit must be 1-20")

    if not isinstance(include_conversations, bool):
        raise ValueError(
            "include_conversations must be boolean"
        )

    notes = search_memory_intelligence(
        query, limit=limit
    )

    conversations = {
        "query": query,
        "count": 0,
        "results": [],
        "read_only": True
    }

    if include_conversations:
        conversations = search_conversation_memory(
            query, limit=limit
        )

    return {
        "query": query,
        "notes": notes["results"],
        "conversations": conversations["results"],
        "note_count": notes["count"],
        "conversation_count": conversations["count"],
        "total_count": (
            notes["count"] + conversations["count"]
        ),
        "conversation_search_enabled": include_conversations,
        "external_sharing": False,
        "read_only": True
    }
