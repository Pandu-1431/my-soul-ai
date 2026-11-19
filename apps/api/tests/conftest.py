import os

# Tests always run against the throwaway test database, never dev or production.
os.environ["MYSOUL_DATABASE_URL"] = os.environ.get(
    "MYSOUL_TEST_DATABASE_URL", "postgresql+psycopg://localhost:5432/mysoul_test"
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)
