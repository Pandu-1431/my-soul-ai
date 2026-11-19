from fastapi import APIRouter

from app.deps import CurrentUser, DbSession
from app.models import User
from app.schemas import UserSettings, UserSettingsUpdate

router = APIRouter(prefix="/api/settings", tags=["settings"])


def _current(user: User) -> UserSettings:
    return UserSettings(
        share_memories_with_ai=user.share_memories_with_ai, ai_routing=user.ai_routing
    )


@router.get("")
def get_settings(user: CurrentUser) -> UserSettings:
    return _current(user)


@router.patch("")
def update_settings(
    body: UserSettingsUpdate, session: DbSession, user: CurrentUser
) -> UserSettings:
    for field, value in body.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(user, field, value)
    session.commit()
    return _current(user)
