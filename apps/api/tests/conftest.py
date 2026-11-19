import os

# Tests always run against the throwaway test database, never dev or production.
os.environ["MYSOUL_DATABASE_URL"] = os.environ.get(
    "MYSOUL_TEST_DATABASE_URL", "postgresql+psycopg://localhost:5432/mysoul_test"
)

from collections.abc import Iterator  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.db import engine  # noqa: E402
from app.main import app  # noqa: E402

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
def client() -> TestClient:
    return TestClient(app)
