from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from app.deps import CurrentUser, DbSession
from app.models import Conversation
from app.schemas import ConversationCreate, ConversationOut, MessageOut
from app.services.conversations import get_conversation, recent_messages

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


@router.get("")
def list_conversations(
    session: DbSession, user: CurrentUser, limit: Annotated[int, Query(ge=1, le=100)] = 50
) -> list[ConversationOut]:
    stmt = (
        select(Conversation)
        .where(Conversation.user_id == user.id)
        .order_by(Conversation.updated_at.desc(), Conversation.id.desc())
        .limit(limit)
    )
    return [ConversationOut.model_validate(c) for c in session.scalars(stmt)]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_conversation(
    body: ConversationCreate, session: DbSession, user: CurrentUser
) -> ConversationOut:
    conversation = Conversation(user_id=user.id, title=body.title)
    session.add(conversation)
    session.commit()
    return ConversationOut.model_validate(conversation)


@router.get("/{conversation_id}/messages")
def list_messages(
    conversation_id: int,
    session: DbSession,
    user: CurrentUser,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> list[MessageOut]:
    if get_conversation(session, user.id, conversation_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Conversation not found")
    return [MessageOut.model_validate(m) for m in recent_messages(session, conversation_id, limit)]
