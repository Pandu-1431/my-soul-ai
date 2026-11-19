"""Passwords, login sessions and login rate limiting."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from sqlalchemy import delete, func, select, text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import LoginAttempt, User, UserSession

MIN_PASSWORD_LENGTH = 12
RATE_WINDOW = timedelta(minutes=15)
# Failures are counted per (email, address) so a stranger guessing elsewhere cannot
# lock the owner out of their own device; the per-address cap limits spraying.
MAX_FAILURES_PER_EMAIL_AND_IP = 5
MAX_FAILURES_PER_IP = 20
LAST_SEEN_INTERVAL = timedelta(minutes=5)

_hasher = PasswordHasher()
# Verified against when the email is unknown, so response time doesn't reveal accounts.
_DUMMY_HASH = _hasher.hash(secrets.token_urlsafe(16))


class RateLimited(Exception):
    pass


def hash_password(password: str) -> str:
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters")
    return _hasher.hash(password)


def _verify(password_hash: str | None, password: str) -> bool:
    """Always runs argon2 once, whether or not there is a real hash."""
    try:
        matched = _hasher.verify(password_hash or _DUMMY_HASH, password)
    except (VerificationError, InvalidHashError):
        return False
    return matched and password_hash is not None


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _now() -> datetime:
    return datetime.now(UTC)


def _recent_failures(session: Session, email: str, ip_address: str) -> tuple[int, int]:
    """Failed logins in the window: (this email from this address, any email from it)."""
    recent = LoginAttempt.created_at > _now() - RATE_WINDOW
    from_ip = LoginAttempt.ip_address == ip_address
    pair = select(func.count()).where(recent, from_ip, LoginAttempt.email == email)
    by_ip = select(func.count()).where(recent, from_ip)
    return session.scalar(pair) or 0, session.scalar(by_ip) or 0


def login(session: Session, email: str, password: str, ip_address: str) -> tuple[User, str] | None:
    """Return (user, session token) on success, None on bad credentials.

    Raises RateLimited after too many recent failures from this address.
    """
    email = email.strip().lower()
    # Serialize logins per address so parallel guesses can't all pass the count
    # check before any failure is recorded. Released when the transaction ends.
    session.execute(text("SELECT pg_advisory_xact_lock(hashtext(:key))"), {"key": ip_address})
    session.execute(delete(LoginAttempt).where(LoginAttempt.created_at < _now() - RATE_WINDOW))
    pair_failures, ip_failures = _recent_failures(session, email, ip_address)
    if pair_failures >= MAX_FAILURES_PER_EMAIL_AND_IP or ip_failures >= MAX_FAILURES_PER_IP:
        session.commit()
        raise RateLimited

    user = session.scalar(select(User).where(func.lower(User.email) == email))
    if not _verify(user.password_hash if user else None, password) or user is None:
        session.add(LoginAttempt(email=email, ip_address=ip_address))
        session.commit()
        return None

    if _hasher.check_needs_rehash(user.password_hash or ""):
        user.password_hash = _hasher.hash(password)
    session.execute(
        delete(LoginAttempt).where(
            LoginAttempt.email == email, LoginAttempt.ip_address == ip_address
        )
    )
    session.execute(delete(UserSession).where(UserSession.expires_at < _now()))
    token = secrets.token_urlsafe(32)
    session.add(
        UserSession(
            user_id=user.id,
            token_hash=_token_hash(token),
            expires_at=_now() + timedelta(days=get_settings().session_days),
        )
    )
    session.commit()
    return user, token


def user_for_token(session: Session, token: str) -> User | None:
    found = session.scalar(
        select(UserSession).where(
            UserSession.token_hash == _token_hash(token), UserSession.expires_at > _now()
        )
    )
    if found is None:
        return None
    # Avoid a database write on every request; "last seen" only needs to be roughly right.
    if found.last_seen_at < _now() - LAST_SEEN_INTERVAL:
        found.last_seen_at = _now()
        session.commit()
    return session.get(User, found.user_id)


def logout(session: Session, token: str) -> None:
    session.execute(delete(UserSession).where(UserSession.token_hash == _token_hash(token)))
    session.commit()


def set_password(session: Session, email: str, password: str) -> User:
    """Create the user if needed and set their password; ends their other sessions."""
    email = email.strip().lower()
    user = session.scalar(select(User).where(func.lower(User.email) == email))
    if user is None:
        user = User(email=email)
        session.add(user)
        session.flush()
    user.password_hash = hash_password(password)
    session.execute(delete(UserSession).where(UserSession.user_id == user.id))
    session.commit()
    return user
