"""Voice department: stored speech preferences (speech itself runs in the browser)."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import DepartmentItem, User

BASE = "/api/d/voice"
DEFAULTS = {"recognition_lang": "en-IN", "speak_replies": False, "rate": 1.0}


def prefs(client: TestClient) -> dict[str, Any]:
    response = client.get(f"{BASE}/preferences")
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def test_defaults_when_nothing_saved(client: TestClient) -> None:
    assert prefs(client) == {**DEFAULTS, "saved": False, "item_id": None}


def test_put_creates_then_replaces_one_record(client: TestClient) -> None:
    first = client.put(
        f"{BASE}/preferences",
        json={"recognition_lang": "hi-IN", "speak_replies": True, "rate": 1.5},
    ).json()
    assert (first["recognition_lang"], first["speak_replies"], first["rate"]) == (
        "hi-IN",
        True,
        1.5,
    )
    assert first["saved"] is True

    second = client.put(f"{BASE}/preferences", json={"recognition_lang": "en-US"}).json()
    # Omitted fields take their defaults; still the same single record.
    assert second["item_id"] == first["item_id"]
    assert (second["recognition_lang"], second["speak_replies"], second["rate"]) == (
        "en-US",
        False,
        1.0,
    )
    items = client.get(f"{BASE}/items", params={"kind": "preference"}).json()
    assert len(items) == 1 and items[0]["data"]["recognition_lang"] == "en-US"
    assert prefs(client)["recognition_lang"] == "en-US"


def test_items_crud_and_latest_wins(client: TestClient) -> None:
    older = client.post(
        f"{BASE}/items",
        json={"kind": "preference", "title": "a", "data": {"recognition_lang": "hi-IN"}},
    )
    assert older.status_code == 201
    newer = client.post(
        f"{BASE}/items",
        json={"kind": "preference", "title": "b", "data": {"rate": 0.5}},
    ).json()
    got = prefs(client)
    assert (got["item_id"], got["rate"], got["recognition_lang"]) == (newer["id"], 0.5, "en-IN")

    edited = client.patch(f"{BASE}/items/{newer['id']}", json={"data": {"rate": 2.0}}).json()
    assert edited["data"]["rate"] == 2.0
    assert client.delete(f"{BASE}/items/{newer['id']}").status_code == 204
    assert prefs(client)["item_id"] == older.json()["id"]


@pytest.mark.parametrize(
    "data",
    [
        {"recognition_lang": "fr-FR"},
        {"rate": 0.49},
        {"rate": 2.01},
        {"speak_replies": "loud"},
        {"volume": 1},
    ],
)
def test_invalid_preferences_rejected(client: TestClient, data: dict[str, Any]) -> None:
    assert client.put(f"{BASE}/preferences", json=data).status_code == 422
    body = {"kind": "preference", "title": "x", "data": data}
    assert client.post(f"{BASE}/items", json=body).status_code == 422


@pytest.mark.parametrize("rate", [0.5, 2.0])
def test_rate_bounds_are_inclusive(client: TestClient, rate: float) -> None:
    assert client.put(f"{BASE}/preferences", json={"rate": rate}).json()["rate"] == rate


def test_other_users_preferences_are_invisible(client: TestClient, db: Session) -> None:
    stranger = User(email="voice-stranger@example.com")
    db.add(stranger)
    db.flush()
    theirs = DepartmentItem(
        user_id=stranger.id,
        department_id="voice",
        kind="preference",
        title="Voice preference",
        data={"recognition_lang": "hi-IN", "speak_replies": True, "rate": 1.8},
    )
    db.add(theirs)
    db.flush()
    assert prefs(client) == {**DEFAULTS, "saved": False, "item_id": None}
    assert client.get(f"{BASE}/items/{theirs.id}").status_code == 404
    # Saving mine must not touch theirs.
    client.put(f"{BASE}/preferences", json={"rate": 0.75})
    db.refresh(theirs)
    assert theirs.data["rate"] == 1.8


def test_corrupt_stored_preference_falls_back_to_defaults(
    client: TestClient, db: Session, owner: User
) -> None:
    item = DepartmentItem(
        user_id=owner.id, department_id="voice", kind="preference", title="x", data={"rate": 9}
    )
    db.add(item)
    db.flush()
    assert prefs(client) == {**DEFAULTS, "saved": True, "item_id": item.id}
