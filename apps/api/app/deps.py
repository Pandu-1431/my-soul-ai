from typing import Annotated

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_session
from app.models import User

DbSession = Annotated[Session, Depends(get_session)]


def get_current_user(session: DbSession) -> User:
    """Single-owner mode until M3 adds login: the configured owner, created on first use."""
    email = get_settings().owner_email
    user = session.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(email=email)
        session.add(user)
        session.commit()
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
