"""
MY SOUL AI - Central Brain v4.

Combines existing request coordination with
local Unified Memory Intelligence.

No external AI calls or database writes.
"""

from core.central_brain_v3 import coordinate_request
from core.memory_coordinator import coordinate_memory


def coordinate_request_v4(
    message,
    department_id=None,
    history=None,
    include_conversations=False,
    memory_limit=5
):
    if not isinstance(message, str) or not message.strip():
        raise ValueError("Message cannot be empty")

    if not isinstance(include_conversations, bool):
        raise ValueError(
            "Conversation permission must be boolean"
        )

    if (
        isinstance(memory_limit, bool)
        or not isinstance(memory_limit, int)
        or not 1 <= memory_limit <= 20
    ):
        raise ValueError("Memory limit must be 1-20")

    prepared = coordinate_request(
        message=message,
        department_id=department_id,
        history=history
    )

    memory = coordinate_memory(
        message=message,
        include_conversations=include_conversations,
        limit=memory_limit
    )

    return {
        **prepared,
        "unified_memory": memory["memory"],
        "conversation_access_granted":
            memory["conversation_access_granted"],
        "external_sharing_authorized": False,
        "coordinator_version": "v4",
        "status": "prepared"
    }
