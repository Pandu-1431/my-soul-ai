"""
MY SOUL AI - Unified Memory Intelligence v1.

Read-only retrieval using the existing Central Brain.
No external AI API calls.
"""

from core.brain import retrieve_memories


def search_memory_intelligence(query, limit=5):
    """Return structured, relevant saved memories."""

    if not isinstance(query, str):
        raise ValueError("Query must be text")

    query = query.strip()

    if not query:
        raise ValueError("Query cannot be empty")

    try:
        limit = int(limit)
    except (TypeError, ValueError):
        raise ValueError("Invalid memory limit")

    if not 1 <= limit <= 20:
        raise ValueError("Memory limit must be 1-20")

    memories = retrieve_memories(
        query,
        limit=limit
    )

    results = []

    for memory in memories:
        results.append({
            "id": memory.get("id"),
            "title": memory.get("title", ""),
            "content": memory.get("content", ""),
            "category": memory.get("category", ""),
            "importance": memory.get("importance", 0),
            "created_at": memory.get("created_at"),
            "source": "saved_notes"
        })

    return {
        "query": query,
        "count": len(results),
        "results": results,
        "retrieval": "existing_weighted_keyword_search",
        "read_only": True
    }
