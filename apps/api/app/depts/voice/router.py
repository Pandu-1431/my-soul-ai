"""Voice settings. Speech recognition and read-aloud run in the browser (Web Speech
API, free, no keys); the server only remembers the owner's preferences."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import func

from app.deps import CurrentUser, DbSession
from app.depts.kit import items_router, list_items
from app.models import DepartmentItem

DEPARTMENT = "voice"
PREFERENCE = "preference"
RecognitionLang = Literal["en-IN", "hi-IN", "en-US"]


class VoicePref(BaseModel):
    model_config = ConfigDict(extra="forbid")

    recognition_lang: RecognitionLang = "en-IN"
    speak_replies: bool = False
    rate: float = Field(default=1.0, ge=0.5, le=2.0)


class VoicePrefOut(VoicePref):
    saved: bool  # False: nothing stored yet, these are the defaults
    item_id: int | None


router = items_router(DEPARTMENT, {PREFERENCE: VoicePref})


def _latest(session: DbSession, user: CurrentUser) -> DepartmentItem | None:
    """The newest stored preference (older ones are ignored)."""
    found = list_items(session, user, DEPARTMENT, kind=PREFERENCE, limit=1)
    return found[0] if found else None


def _out(item: DepartmentItem | None) -> VoicePrefOut:
    if item is None:
        return VoicePrefOut(**VoicePref().model_dump(), saved=False, item_id=None)
    try:
        pref = VoicePref.model_validate(item.data)
    except ValidationError:
        pref = VoicePref()  # stored data no longer valid: fall back to defaults
    return VoicePrefOut(**pref.model_dump(), saved=True, item_id=item.id)


@router.get("/preferences")
def get_preferences(session: DbSession, user: CurrentUser) -> VoicePrefOut:
    """The stored voice preference, or the defaults when none is saved."""
    return _out(_latest(session, user))


@router.put("/preferences")
def save_preferences(body: VoicePref, session: DbSession, user: CurrentUser) -> VoicePrefOut:
    """Create or replace the single voice preference record."""
    item = _latest(session, user)
    data = body.model_dump(mode="json")
    if item is None:
        item = DepartmentItem(
            user_id=user.id,
            department_id=DEPARTMENT,
            kind=PREFERENCE,
            title="Voice preference",
            data=data,
        )
        session.add(item)
    else:
        item.data = data
        item.updated_at = func.now()
    session.commit()
    session.refresh(item)
    return _out(item)
