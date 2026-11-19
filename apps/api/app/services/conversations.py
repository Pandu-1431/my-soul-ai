from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import MESSAGE_ROLES, Conversation, Message


def get_conversation(session: Session, user_id: int, conversation_id: int) -> Conversation | None:
    return session.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id, Conversation.user_id == user_id
        )
    )


def add_message(
    session: Session,
    conversation: Conversation,
    role: str,
    content: str,
    department_id: str | None = None,
) -> Message:
    role = role.strip().lower()
    content = content.strip()
    if role not in MESSAGE_ROLES:
        raise ValueError("Invalid message role")
    if not content:
        raise ValueError("Message content cannot be empty")
    message = Message(
        conversation_id=conversation.id, role=role, content=content, department_id=department_id
    )
    session.add(message)
    conversation.updated_at = func.now()
    session.flush()
    return message


def recent_messages(session: Session, conversation_id: int, limit: int = 100) -> list[Message]:
    """The last `limit` messages, oldest first."""
    newest = (
        select(Message.id)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.id.desc())
        .limit(limit)
    )
    return list(session.scalars(select(Message).where(Message.id.in_(newest)).order_by(Message.id)))
