from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.models import MEMORY_TYPES

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
MemoryType = Literal[MEMORY_TYPES]  # type: ignore[valid-type]


class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class DepartmentOut(Out):
    id: str
    name: str
    description: str


class MemoryCreate(BaseModel):
    title: Title
    content: str = Field(default="", max_length=20_000)
    type: MemoryType = "general"
    category: Annotated[str, StringConstraints(strip_whitespace=True, max_length=50)] = "general"
    source: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] = "user"
    importance: int = Field(default=3, ge=1, le=5)
    confidence: float = Field(default=1.0, ge=0, le=1)
    tags: list[str] = Field(default_factory=list, max_length=30)
    expires_at: datetime | None = None

    @field_validator("tags", mode="before")
    @classmethod
    def split_tags(cls, value: object) -> object:
        # The prototype accepted "a, b, c" as well as a list.
        if isinstance(value, str):
            value = value.split(",")
        if isinstance(value, list):
            return [str(t).strip()[:50] for t in value if str(t).strip()]
        return value


class MemoryOut(Out):
    id: int
    type: str
    title: str
    content: str
    category: str
    source: str
    importance: int
    confidence: float
    tags: list[str]
    expires_at: datetime | None
    created_at: datetime
    updated_at: datetime


class ConversationCreate(BaseModel):
    title: Title = "New conversation"


class ConversationOut(Out):
    id: int
    title: str
    created_at: datetime
    updated_at: datetime


class MessageOut(Out):
    id: int
    conversation_id: int
    role: str
    content: str
    department_id: str | None
    created_at: datetime


class ChatRequest(BaseModel):
    message: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10_000)
    ]
    conversation_id: int | None = None
    department_id: str | None = None


class ChatMemoryOut(Out):
    id: int
    title: str
    type: str
    importance: int


class ChatResponse(BaseModel):
    conversation_id: int
    department: DepartmentOut
    routing_method: str
    relevant_memories: list[ChatMemoryOut]
    memories_shared_with_ai: bool
    ai_connected: bool
    status: str
    user_message: MessageOut
    assistant_message: MessageOut
