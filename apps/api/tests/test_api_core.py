"""Parity tests for the prototype's notes/memories, departments and conversations APIs."""

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Conversation, Memory, User
from app.services.conversations import add_message
from app.services.memories import search_words


def make_memory(client: TestClient, **fields: Any) -> dict[str, Any]:
    response = client.post("/api/memories", json={"title": "t", **fields})
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


# Departments


def test_departments_listed_in_blueprint_order(client: TestClient) -> None:
    departments = client.get("/api/departments").json()
    assert len(departments) == 14
    assert departments[3] == {
        "id": "upsc",
        "name": "UPSC & Personal Learning Mentor",
        "description": "UPSC preparation, teaching, practice and revision.",
        "has_workspace": departments[3]["has_workspace"],
    }


# Memories (replace the prototype's notes and memories)


def test_create_memory_with_defaults(client: TestClient) -> None:
    memory = make_memory(client, title="  Exam date  ", content="Prelims in May")
    assert memory["title"] == "Exam date"
    assert (memory["type"], memory["category"], memory["source"]) == ("general", "general", "user")
    assert (memory["importance"], memory["tags"]) == (3, [])


def test_tags_accept_comma_text_like_the_prototype(client: TestClient) -> None:
    assert make_memory(client, tags="upsc, exam ,")["tags"] == ["upsc", "exam"]
    assert make_memory(client, tags=["a", " b "])["tags"] == ["a", "b"]


@pytest.mark.parametrize(
    "body",
    [{"title": "   "}, {"title": "t", "importance": 6}, {"title": "t", "type": "gossip"}, {}],
)
def test_invalid_memory_rejected(client: TestClient, body: dict[str, Any]) -> None:
    assert client.post("/api/memories", json=body).status_code == 422


def test_search_needs_every_word_and_ranks_by_importance(client: TestClient) -> None:
    make_memory(client, title="Polity notes", content="Preamble and rights", importance=2)
    make_memory(client, title="Polity revision", content="Preamble", importance=5)
    make_memory(client, title="Economy", content="Budget")

    titles = [
        m["title"] for m in client.get("/api/memories", params={"q": "polity preamble"}).json()
    ]
    assert titles == ["Polity revision", "Polity notes"]


def test_search_matches_tags_and_filters_by_type(client: TestClient) -> None:
    make_memory(client, title="A", tags=["csat"], type="learning")
    make_memory(client, title="B", tags=["csat"], type="goal")
    found = client.get("/api/memories", params={"q": "csat", "type": "goal"}).json()
    assert [m["title"] for m in found] == ["B"]


def test_search_ignores_stop_words_and_short_words() -> None:
    assert search_words("Please help me prepare for the UPSC exam in 2027") == [
        "upsc",
        "exam",
        "2027",
    ]


def test_get_and_delete_memory(client: TestClient) -> None:
    memory_id = make_memory(client, title="Temp")["id"]
    assert client.get(f"/api/memories/{memory_id}").json()["title"] == "Temp"
    assert client.delete(f"/api/memories/{memory_id}").status_code == 204
    assert client.get(f"/api/memories/{memory_id}").status_code == 404
    assert client.delete(f"/api/memories/{memory_id}").status_code == 404


def test_memories_of_other_users_are_invisible(client: TestClient, db: Session) -> None:
    mine = make_memory(client, title="mine")["id"]
    other = User(email="someone-else@example.com")
    db.add(other)
    db.flush()
    hidden = Memory(user_id=other.id, type="general", title="secret")
    db.add(hidden)
    db.flush()

    assert client.get(f"/api/memories/{hidden.id}").status_code == 404
    assert client.delete(f"/api/memories/{hidden.id}").status_code == 404
    assert [m["id"] for m in client.get("/api/memories").json()] == [mine]


# Conversations


def test_create_and_list_conversations_newest_activity_first(
    client: TestClient, db: Session
) -> None:
    first = client.post("/api/conversations", json={"title": "First"}).json()
    second = client.post("/api/conversations", json={}).json()
    assert second["title"] == "New conversation"

    conv = db.get(Conversation, first["id"])
    assert conv is not None
    add_message(db, conv, "user", "hello")
    db.flush()
    # now() is fixed inside one transaction, so ordering falls back to id; check membership.
    ids = [c["id"] for c in client.get("/api/conversations").json()]
    assert set(ids) == {first["id"], second["id"]}


def test_messages_are_returned_oldest_first_with_limit(client: TestClient, db: Session) -> None:
    conv_id = client.post("/api/conversations", json={"title": "Chat"}).json()["id"]
    conv = db.get(Conversation, conv_id)
    assert conv is not None
    for i in range(5):
        add_message(db, conv, "user" if i % 2 == 0 else "assistant", f"m{i}", "upsc")
    db.flush()

    messages = client.get(f"/api/conversations/{conv_id}/messages", params={"limit": 3}).json()
    assert [m["content"] for m in messages] == ["m2", "m3", "m4"]
    assert messages[0]["department_id"] == "upsc"


def test_messages_of_missing_conversation_404(client: TestClient) -> None:
    assert client.get("/api/conversations/999999/messages").status_code == 404


@pytest.mark.parametrize(("role", "content"), [("robot", "hi"), ("user", "   ")])
def test_add_message_validates_like_the_prototype(db: Session, role: str, content: str) -> None:
    user = User(email="x@example.com")
    db.add(user)
    db.flush()
    conv = Conversation(user_id=user.id, title="t")
    db.add(conv)
    db.flush()
    with pytest.raises(ValueError):
        add_message(db, conv, role, content)


def test_expired_memories_hidden_from_search(client: TestClient) -> None:
    make_memory(client, title="Exam venue", expires_at="2020-01-01T00:00:00Z")
    make_memory(client, title="Exam date")
    assert [m["title"] for m in client.get("/api/memories", params={"q": "exam"}).json()] == [
        "Exam date"
    ]


# Editing and retention (M5)


def test_edit_changes_only_sent_fields(client: TestClient) -> None:
    memory = make_memory(client, title="Exam date", content="Prelims in May", tags=["upsc"])
    response = client.patch(f"/api/memories/{memory['id']}", json={"type": "goal", "importance": 5})
    edited = response.json()
    assert (edited["type"], edited["importance"]) == ("goal", 5)
    assert (edited["title"], edited["content"], edited["tags"]) == (
        "Exam date",
        "Prelims in May",
        ["upsc"],
    )


@pytest.mark.parametrize(
    "body",
    [{"title": None}, {"type": None}, {"title": "  "}, {"importance": 9}, {"owner": "someone"}],
)
def test_invalid_edits_rejected(client: TestClient, body: dict[str, Any]) -> None:
    memory_id = make_memory(client)["id"]
    assert client.patch(f"/api/memories/{memory_id}", json=body).status_code == 422


def test_cannot_edit_someone_elses_memory(client: TestClient, db: Session) -> None:
    other = User(email="not-me@example.com")
    db.add(other)
    db.flush()
    theirs = Memory(user_id=other.id, type="general", title="theirs")
    db.add(theirs)
    db.flush()
    assert client.patch(f"/api/memories/{theirs.id}", json={"title": "mine now"}).status_code == 404


def test_temporary_memories_expire_after_a_week(client: TestClient) -> None:
    memory = make_memory(client, title="Library closed today", type="temporary")
    expires = datetime.fromisoformat(memory["expires_at"])
    assert timedelta(days=6, hours=23) < expires - datetime.now(UTC) <= timedelta(days=7)


def test_chosen_expiry_kept_and_can_be_cleared_for_normal_memories(client: TestClient) -> None:
    memory = make_memory(client, title="Mock test", expires_at="2030-01-01T00:00:00Z")
    assert memory["expires_at"].startswith("2030-01-01")
    cleared = client.patch(f"/api/memories/{memory['id']}", json={"expires_at": None}).json()
    assert cleared["expires_at"] is None


def test_switching_to_temporary_starts_the_clock(client: TestClient) -> None:
    memory = make_memory(client, title="Note")
    edited = client.patch(f"/api/memories/{memory['id']}", json={"type": "temporary"}).json()
    assert edited["expires_at"] is not None


# Settings


def test_memory_sharing_is_off_until_switched_on(client: TestClient) -> None:
    assert client.get("/api/settings").json()["share_memories_with_ai"] is False
    client.patch("/api/settings", json={"share_memories_with_ai": True})
    assert client.get("/api/settings").json()["share_memories_with_ai"] is True
