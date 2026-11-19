"""
MY SOUL AI - Memory Coordinator v1.

Coordinates local memory retrieval for Central Brain.
Conversation search requires explicit opt-in.
Does not send information to external AI services.
"""

from core.unified_memory import search_unified_memory


def coordinate_memory(
    message,
    include_conversations=False,
    limit=5
):
    if not isinstance(message, str) or not message.strip():
        raise ValueError("Message cannot be empty")

    if not isinstance(include_conversations, bool):
        raise ValueError(
            "Conversation permission must be boolean"
        )

    if isinstance(limit, bool) or not isinstance(limit, int):
        raise ValueError("Limit must be an integer")

    if not 1 <= limit <= 20:
        raise ValueError("Limit must be 1-20")

    memory = search_unified_memory(
        query=message.strip(),
        limit=limit,
        include_conversations=include_conversations
    )

    return {
        "message": message.strip(),
        "memory": memory,
        "conversation_access_granted": include_conversations,
        "external_sharing_authorized": False,
        "status": "prepared",
        "read_only": True
    }
