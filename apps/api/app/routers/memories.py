from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select

from app.deps import CurrentUser, DbSession
from app.models import Memory
from app.schemas import MemoryCreate, MemoryOut, MemoryType, MemoryUpdate
from app.services.memories import apply_retention, search_memories

router = APIRouter(prefix="/api/memories", tags=["memories"])


@router.post("", status_code=status.HTTP_201_CREATED)
def create_memory(body: MemoryCreate, session: DbSession, user: CurrentUser) -> MemoryOut:
    memory = Memory(user_id=user.id, **body.model_dump())
    apply_retention(memory)
    session.add(memory)
    session.commit()
    return MemoryOut.model_validate(memory)


@router.get("")
def list_memories(
    session: DbSession,
    user: CurrentUser,
    q: Annotated[str, Query(max_length=500)] = "",
    category: str = "",
    type: MemoryType | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[MemoryOut]:
    stmt = search_memories(user.id, q, category, type or "", limit)
    return [MemoryOut.model_validate(m) for m in session.scalars(stmt)]


def _owned(session: DbSession, user: CurrentUser, memory_id: int) -> Memory:
    memory = session.scalar(select(Memory).where(Memory.id == memory_id, Memory.user_id == user.id))
    if memory is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Memory not found")
    return memory


@router.get("/{memory_id}")
def get_memory(memory_id: int, session: DbSession, user: CurrentUser) -> MemoryOut:
    return MemoryOut.model_validate(_owned(session, user, memory_id))


@router.patch("/{memory_id}")
def update_memory(
    memory_id: int, body: MemoryUpdate, session: DbSession, user: CurrentUser
) -> MemoryOut:
    memory = _owned(session, user, memory_id)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(memory, field, value)
    apply_retention(memory)
    memory.updated_at = func.now()
    session.commit()
    session.refresh(memory)
    return MemoryOut.model_validate(memory)


@router.delete("/{memory_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_memory(memory_id: int, session: DbSession, user: CurrentUser) -> None:
    session.delete(_owned(session, user, memory_id))
    session.commit()
