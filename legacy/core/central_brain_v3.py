"""
MY SOUL AI Central Brain v3.
Local preparation only. No external AI calls.
"""

from core.brain import prepare_request
from core.context_v2 import build_context


def coordinate_request(
    message,
    department_id=None,
    history=None
):
    """Route, retrieve context and prepare AI messages."""

    if not isinstance(message, str):
        raise ValueError("Message must be text")

    message = message.strip()

    if not message:
        raise ValueError("Message cannot be empty")

    prepared = prepare_request(
        message,
        department_id
    )

    department = prepared["department"]
    memories = prepared["relevant_memories"]

    context = build_context(
        message=message,
        department=department,
        memories=memories,
        history=history
    )

    return {
        "message": message,
        "department": department,
        "routing_method": prepared["routing_method"],
        "relevant_memories": memories,
        "memory_count": len(memories),
        "context_messages": context,
        "ai_connected": False,
        "status": "prepared"
    }
