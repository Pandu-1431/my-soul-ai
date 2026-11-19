from fastapi import APIRouter

from app.deps import CurrentUser, DbSession
from app.schemas import UserSettings

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("")
def get_settings(user: CurrentUser) -> UserSettings:
    return UserSettings(share_memories_with_ai=user.share_memories_with_ai)


@router.put("")
def update_settings(body: UserSettings, session: DbSession, user: CurrentUser) -> UserSettings:
    user.share_memories_with_ai = body.share_memories_with_ai
    session.commit()
    return UserSettings(share_memories_with_ai=user.share_memories_with_ai)
