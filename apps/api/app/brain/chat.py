"""The central brain's chat flow, merging legacy central_brain_v3/v4 and the /chat handler.

route -> save user message -> recall memories -> build context -> AI -> save reply.
"""

from dataclasses import dataclass
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.gateway import ChatMessage, GatewayError, generate
from app.brain.ai_router import suggest_department
from app.brain.context import build_context
from app.brain.csat import verified_csat_context
from app.brain.memory import relevant_memories
from app.brain.routing import Route, RoutingMethod, route
from app.models import Conversation, Department, Memory, Message, User
from app.services.conversations import add_message, get_conversation, recent_messages

ChatStatus = Literal["generated", "mock", "gateway_unavailable"]
HISTORY_LIMIT = 12


class ChatError(Exception):
    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


@dataclass
class ChatResult:
    conversation: Conversation
    department: Department
    routing_method: RoutingMethod
    memories: list[Memory]
    memories_shared_with_ai: bool
    ai_connected: bool
    status: ChatStatus
    user_message: Message
    assistant_message: Message


def chat(
    session: Session,
    user: User,
    message: str,
    conversation_id: int | None = None,
    department_id: str | None = None,
) -> ChatResult:
    message = message.strip()
    if not message:
        raise ChatError("Message cannot be empty")

    routed = route(message, department_id)
    if routed.method == "default" and user.ai_routing:
        departments = list(session.scalars(select(Department).order_by(Department.sort_order)))
        session.commit()  # no transaction held open during the AI call
        suggested = suggest_department(message, departments)
        if suggested and suggested != routed.department_id:
            routed = Route(suggested, "ai_suggested")
    department = session.get(Department, routed.department_id)
    if department is None:
        raise ChatError("Invalid department selected")

    if conversation_id is None:
        conversation = Conversation(user_id=user.id, title=message[:60])
        session.add(conversation)
        session.flush()
    else:
        found = get_conversation(session, user.id, conversation_id)
        if found is None:
            raise ChatError("Conversation not found", status_code=404)
        conversation = found

    user_message = add_message(session, conversation, "user", message, department.id)
    memories = relevant_memories(session, user.id, message)
    # Privacy: memories reach the AI provider only when the owner opts in (Memory screen).
    share = user.share_memories_with_ai
    history = recent_messages(session, conversation.id, HISTORY_LIMIT)
    context = build_context(message, department, memories if share else (), history)
    if department.id == "upsc" and (verified := verified_csat_context(message)):
        context.insert(1, _csat_note(verified))
    # Save the question and end the transaction before the (slow) AI call, so no row
    # locks or connections are held while waiting and the question survives a timeout.
    session.commit()

    try:
        reply = generate(context)
        text, ai_connected = reply.text, reply.connected
        status: ChatStatus = "generated" if reply.connected else "mock"
    except GatewayError:
        text = (
            "Your request has been received and routed to "
            + department.name
            + ". The AI gateway is currently unavailable."
        )
        ai_connected, status = False, "gateway_unavailable"

    assistant_message = add_message(session, conversation, "assistant", text, department.id)
    session.commit()
    return ChatResult(
        conversation=conversation,
        department=department,
        routing_method=routed.method,
        memories=memories,
        memories_shared_with_ai=share and bool(memories),
        ai_connected=ai_connected,
        status=status,
        user_message=user_message,
        assistant_message=assistant_message,
    )


def _csat_note(verified: str) -> ChatMessage:
    return {
        "role": "system",
        "content": (
            "Trusted local CSAT arithmetic result. "
            "Use this exact result when answering the current "
            "calculation; do not describe unrelated calculations "
            "as verified. " + verified
        ),
    }
