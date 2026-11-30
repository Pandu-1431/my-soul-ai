from fastapi import APIRouter, HTTPException

from app.brain.chat import ChatError, chat
from app.deps import CurrentUser, DbSession
from app.schemas import (
    ChatKnowledgeSource,
    ChatMemoryOut,
    ChatRequest,
    ChatResponse,
    DepartmentOut,
    MessageOut,
)

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("")
def post_chat(body: ChatRequest, session: DbSession, user: CurrentUser) -> ChatResponse:
    try:
        result = chat(
            session, user, body.message, body.conversation_id, body.department_id, body.research
        )
    except ChatError as error:
        raise HTTPException(error.status_code, str(error)) from error
    return ChatResponse(
        conversation_id=result.conversation.id,
        department=DepartmentOut.model_validate(result.department),
        routing_method=result.routing_method,
        relevant_memories=[ChatMemoryOut.model_validate(m) for m in result.memories],
        memories_shared_with_ai=result.memories_shared_with_ai,
        ai_connected=result.ai_connected,
        status=result.status,
        user_message=MessageOut.model_validate(result.user_message),
        assistant_message=MessageOut.model_validate(result.assistant_message),
        research_sources=result.research_sources,
        knowledge_sources=[
            ChatKnowledgeSource(
                ref=f"K{i}",
                source_kind=h.chunk.source_kind,
                source_ref=h.chunk.source_ref,
                title=h.chunk.title,
                score=h.score,
            )
            for i, h in enumerate(result.knowledge_hits, 1)
        ],
    )
