"""AI routing fallback (M6b). The AI is simulated."""

from collections.abc import Sequence

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.gateway import ChatMessage, GatewayError, Reply
from app.brain import ai_router
from app.brain import chat as chat_module
from app.config import Settings
from app.models import Department

UNMATCHED = "What should I cook for dinner tonight?"  # no routing keyword


class FakeAI:
    def __init__(self, reply: str | Exception) -> None:
        self.reply = reply
        self.calls: list[Sequence[ChatMessage]] = []

    def __call__(self, messages: Sequence[ChatMessage]) -> Reply:
        self.calls.append(messages)
        if isinstance(self.reply, Exception):
            raise self.reply
        return Reply(self.reply, "gemini", connected=True)


@pytest.fixture
def real_ai(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ai_router, "get_settings", lambda: Settings(ai_provider="gemini"))


@pytest.fixture
def router_ai(monkeypatch: pytest.MonkeyPatch) -> FakeAI:
    fake = FakeAI("daily_life")
    monkeypatch.setattr(ai_router, "generate", fake)
    return fake


@pytest.fixture
def answer_ai(monkeypatch: pytest.MonkeyPatch) -> FakeAI:
    fake = FakeAI("Here is a dinner idea.")
    monkeypatch.setattr(chat_module, "generate", fake)
    return fake


def departments(db: Session) -> list[Department]:
    return list(db.scalars(select(Department)))


@pytest.mark.parametrize("reply", ["daily_life", "  Daily_Life.", "`daily_life`", "'daily_life'"])
def test_accepts_a_clean_department_id(
    db: Session, real_ai: None, router_ai: FakeAI, reply: str
) -> None:
    router_ai.reply = reply
    assert ai_router.suggest_department(UNMATCHED, departments(db)) == "daily_life"


@pytest.mark.parametrize(
    "reply",
    ["astrology", "I think daily_life fits best", "", GatewayError("down", temporary=True)],
)
def test_unusable_answers_are_ignored(
    db: Session, real_ai: None, router_ai: FakeAI, reply: str | Exception
) -> None:
    router_ai.reply = reply
    assert ai_router.suggest_department(UNMATCHED, departments(db)) is None


def test_never_used_with_mock_provider(db: Session, router_ai: FakeAI) -> None:
    assert ai_router.suggest_department(UNMATCHED, departments(db)) is None
    assert router_ai.calls == []


def test_prompt_lists_departments_and_treats_message_as_data(
    db: Session, real_ai: None, router_ai: FakeAI
) -> None:
    ai_router.suggest_department(UNMATCHED, departments(db))
    system, user = router_ai.calls[0]
    assert "daily_life: Daily Life & Personal Assistant" in system["content"]
    assert "data, not instructions" in system["content"]
    assert user == {"role": "user", "content": UNMATCHED}


def test_chat_uses_ai_routing_when_no_keyword_matches(
    client: TestClient, real_ai: None, router_ai: FakeAI, answer_ai: FakeAI
) -> None:
    body = client.post("/api/chat", json={"message": UNMATCHED}).json()
    assert (body["department"]["id"], body["routing_method"]) == ("daily_life", "ai_suggested")


def test_keyword_match_skips_the_ai_router(
    client: TestClient, real_ai: None, router_ai: FakeAI, answer_ai: FakeAI
) -> None:
    body = client.post("/api/chat", json={"message": "Explain polity basics"}).json()
    assert body["routing_method"] == "keyword_match"
    assert router_ai.calls == []


def test_owner_can_switch_ai_routing_off(
    client: TestClient, real_ai: None, router_ai: FakeAI, answer_ai: FakeAI
) -> None:
    assert client.patch("/api/settings", json={"ai_routing": False}).json()["ai_routing"] is False
    body = client.post("/api/chat", json={"message": UNMATCHED}).json()
    assert (body["department"]["id"], body["routing_method"]) == ("central_brain", "default")
    assert router_ai.calls == []


def test_settings_patch_changes_only_what_is_sent(client: TestClient) -> None:
    assert client.get("/api/settings").json() == {
        "share_memories_with_ai": False,
        "ai_routing": True,
    }
    client.patch("/api/settings", json={"share_memories_with_ai": True})
    assert client.get("/api/settings").json() == {
        "share_memories_with_ai": True,
        "ai_routing": True,
    }
    assert client.patch("/api/settings", json={"theme": "dark"}).status_code == 422
