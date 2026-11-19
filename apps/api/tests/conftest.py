import os

# Tests always run against the throwaway test database, never dev or production.
os.environ["MYSOUL_DATABASE_URL"] = os.environ.get(
    "MYSOUL_TEST_DATABASE_URL", "postgresql+psycopg://localhost:5432/mysoul_test"
)
# Environment variables beat apps/api/.env, so real AI keys there can never reach a test.
os.environ.update(
    MYSOUL_AI_PROVIDER="mock",
    MYSOUL_AI_API_KEY="",
    MYSOUL_AI_API_BASE="",
    MYSOUL_AI_MODEL="gemini-3.5-flash-lite",
    MYSOUL_AI_ENABLE_FALLBACK="false",
    MYSOUL_AI_OPENROUTER_KEY="",
    MYSOUL_AI_SHARE_MEMORIES="false",
)

from collections.abc import Iterator  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.db import engine, get_session  # noqa: E402
from app.deps import get_current_user  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User  # noqa: E402

API_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session", autouse=True)
def migrated_database() -> None:
    """Rebuild the test schema from migrations once per test run."""
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
    command.upgrade(Config(str(API_ROOT / "alembic.ini")), "head")


@pytest.fixture
def db() -> Iterator[Session]:
    """A session whose changes are rolled back after each test."""
    with engine.connect() as conn:
        outer = conn.begin()
        session = Session(bind=conn, join_transaction_mode="create_savepoint")
        try:
            yield session
        finally:
            session.close()
            outer.rollback()


@pytest.fixture
def owner(db: Session) -> User:
    user = User(email="owner@example.com")
    db.add(user)
    db.flush()
    return user


@pytest.fixture
def anon_client(db: Session) -> Iterator[TestClient]:
    """A visitor who is not logged in; requests share the test's rolled-back session."""
    app.dependency_overrides[get_session] = lambda: db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def client(anon_client: TestClient, owner: User) -> TestClient:
    """Logged in as `owner` (login itself is covered in test_auth.py)."""
    app.dependency_overrides[get_current_user] = lambda: owner
    return anon_client
