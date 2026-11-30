"""The department kit (M9) that every specialist department builds on."""

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.orm import Session

from app.ai.gateway import GatewayError, Reply
from app.config import Settings
from app.db import get_session
from app.deps import get_current_user
from app.depts import kit
from app.models import Approval, User


class Habit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    target_per_week: int = Field(ge=1, le=7)


class Note(BaseModel):
    model_config = ConfigDict(extra="forbid")


@pytest.fixture
def dept(db: Session, owner: User) -> Iterator[TestClient]:
    test_app = FastAPI()
    test_app.include_router(
        kit.items_router("daily_life", {"habit": Habit, "note": Note}),
        dependencies=[Depends(get_current_user)],
    )
    test_app.dependency_overrides[get_session] = lambda: db
    test_app.dependency_overrides[get_current_user] = lambda: owner
    yield TestClient(test_app)


def create(dept: TestClient, **body: Any) -> dict[str, Any]:
    response = dept.post("/api/d/daily_life/items", json=body)
    assert response.status_code == 201, response.text
    result: dict[str, Any] = response.json()
    return result


def test_create_list_update_delete(dept: TestClient) -> None:
    habit = create(dept, kind="habit", title="Read the newspaper", data={"target_per_week": 5})
    assert (habit["status"], habit["data"]) == ("open", {"target_per_week": 5})
    create(dept, kind="note", title="Buy notebook")

    assert [i["kind"] for i in dept.get("/api/d/daily_life/items").json()] == ["note", "habit"]
    assert len(dept.get("/api/d/daily_life/items", params={"kind": "habit"}).json()) == 1

    path = f"/api/d/daily_life/items/{habit['id']}"
    edited = dept.patch(path, json={"status": "done", "data": {"target_per_week": 6}}).json()
    assert (edited["status"], edited["data"]["target_per_week"]) == ("done", 6)
    assert dept.delete(path).status_code == 204
    assert dept.get(path).status_code == 404


@pytest.mark.parametrize(
    "body",
    [
        {"kind": "spaceship", "title": "x"},
        {"kind": "habit", "title": "x", "data": {"target_per_week": 9}},
        {"kind": "habit", "title": "x", "data": {"target_per_week": 3, "extra": 1}},
        {"kind": "note", "title": "x", "status": "exploded"},
        {"kind": "note", "title": "   "},
    ],
)
def test_invalid_items_rejected(dept: TestClient, body: dict[str, Any]) -> None:
    assert dept.post("/api/d/daily_life/items", json=body).status_code == 422


def test_patch_validates_merged_data(dept: TestClient) -> None:
    habit = create(dept, kind="habit", title="Run", data={"target_per_week": 3})
    path = f"/api/d/daily_life/items/{habit['id']}"
    assert dept.patch(path, json={"data": {"target_per_week": 0}}).status_code == 422
    assert dept.patch(path, json={"title": None}).status_code == 422


def test_items_are_private_and_department_scoped(dept: TestClient, db: Session) -> None:
    stranger = User(email="kit-stranger@example.com")
    db.add(stranger)
    db.flush()
    from app.models import DepartmentItem

    theirs = DepartmentItem(user_id=stranger.id, department_id="daily_life", kind="note", title="x")
    other_dept = DepartmentItem(user_id=stranger.id, department_id="career", kind="note", title="y")
    db.add_all([theirs, other_dept])
    db.flush()
    assert dept.get(f"/api/d/daily_life/items/{theirs.id}").status_code == 404
    assert dept.get("/api/d/daily_life/items").json() == []


# AI helpers


class Plan(BaseModel):
    steps: list[str]


def test_ask_ai_degrades_safely(db: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    def down(_: Any) -> Reply:
        raise GatewayError("down", temporary=True)

    monkeypatch.setattr(kit, "generate", down)
    answer = kit.ask_ai(db, "system", "prompt")
    assert answer.connected is False and "unavailable" in answer.text


def test_ask_ai_json(db: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(kit, "get_settings", lambda: Settings(ai_provider="gemini"))
    monkeypatch.setattr(
        kit, "generate", lambda m: Reply('```json\n{"steps": ["a"]}\n```', "g", True)
    )
    assert kit.ask_ai_json(db, "s", "p", Plan) == Plan(steps=["a"])
    monkeypatch.setattr(kit, "generate", lambda m: Reply("not json", "g", True))
    assert kit.ask_ai_json(db, "s", "p", Plan) is None


def test_ask_ai_json_skips_mock(db: Session) -> None:
    assert kit.ask_ai_json(db, "s", "p", Plan) is None


def test_propose_action_goes_to_the_approvals_inbox(db: Session, owner: User) -> None:
    approval = kit.propose_action(db, owner, "daily_life", "memory.create", {"title": "Plan"})
    stored = db.get(Approval, approval.id)
    assert stored is not None
    assert (stored.status, stored.department_id) == ("pending", "daily_life")


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str

    @field_validator("code")
    @classmethod
    def must_be_upper(cls, value: str) -> str:
        if value != value.upper():
            raise ValueError("code must be upper case")  # context holds an exception object
        return value


def test_custom_validator_errors_are_422_not_500(db: Session, owner: User) -> None:
    test_app = FastAPI()
    test_app.include_router(kit.items_router("creative", {"thing": Strict}))
    test_app.dependency_overrides[get_session] = lambda: db
    test_app.dependency_overrides[get_current_user] = lambda: owner
    response = TestClient(test_app).post(
        "/api/d/creative/items", json={"kind": "thing", "title": "x", "data": {"code": "abc"}}
    )
    assert response.status_code == 422
    assert "upper case" in response.text
