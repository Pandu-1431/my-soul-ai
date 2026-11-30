from datetime import datetime
from typing import Annotated, Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from app.models import MEMORY_TYPES

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
MemoryType = Literal[MEMORY_TYPES]  # type: ignore[valid-type]


class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class DepartmentOut(Out):
    id: str
    name: str
    description: str
    has_workspace: bool = False  # has its own screen at /d/<id> (M9)


Category = Annotated[str, StringConstraints(strip_whitespace=True, max_length=50)]
Importance = Annotated[int, Field(ge=1, le=5)]
Confidence = Annotated[float, Field(ge=0, le=1)]
Tags = Annotated[list[str], Field(max_length=30)]


def _split_tags(value: object) -> object:
    # The prototype accepted "a, b, c" as well as a list.
    if isinstance(value, str):
        value = value.split(",")
    if isinstance(value, list):
        return [str(t).strip()[:50] for t in value if str(t).strip()]
    return value


class MemoryCreate(BaseModel):
    title: Title
    content: str = Field(default="", max_length=20_000)
    type: MemoryType = "general"
    category: Category = "general"
    source: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] = "user"
    importance: Importance = 3
    confidence: Confidence = 1.0
    tags: Tags = Field(default_factory=list)
    expires_at: datetime | None = None

    _tags = field_validator("tags", mode="before")(_split_tags)


class MemoryUpdate(BaseModel):
    """Partial edit: only the fields sent are changed. Send expires_at: null to keep forever."""

    model_config = ConfigDict(extra="forbid")

    title: Title | None = None
    content: str | None = Field(default=None, max_length=20_000)
    type: MemoryType | None = None
    category: Category | None = None
    importance: Importance | None = None
    confidence: Confidence | None = None
    tags: Tags | None = None
    expires_at: datetime | None = None

    _tags = field_validator("tags", mode="before")(_split_tags)

    @model_validator(mode="after")
    def only_expiry_can_be_cleared(self) -> Self:
        cleared = [
            f for f in self.model_fields_set if f != "expires_at" and getattr(self, f) is None
        ]
        if cleared:
            raise ValueError(f"{', '.join(sorted(cleared))} cannot be null")
        return self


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
    research_report_id: int | None = None
    created_at: datetime


class ChatRequest(BaseModel):
    message: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10_000)
    ]
    conversation_id: int | None = None
    department_id: str | None = None
    research: bool = False  # find sources and answer from them ("Research this")


class ChatMemoryOut(Out):
    id: int
    title: str
    type: str
    importance: int


class ChatKnowledgeSource(BaseModel):
    ref: str  # K1, K2... as cited in the reply
    source_kind: str
    source_ref: str
    title: str
    score: float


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
    research_sources: int = 0
    knowledge_sources: list[ChatKnowledgeSource] = []


class UserSettings(BaseModel):
    share_memories_with_ai: bool
    ai_routing: bool


class UserSettingsUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    share_memories_with_ai: bool | None = None
    ai_routing: bool | None = None
