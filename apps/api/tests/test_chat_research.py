"""'Research this' in chat (M6d). Sources and the AI are simulated."""

from collections.abc import Sequence

import pytest
from fastapi.testclient import TestClient

from app.ai.gateway import ChatMessage, Reply
from app.brain import chat as chat_module
from app.research.engine import Gathered
from app.research.sources import Source

SOURCES = [
    Source("Panchayati raj", "Three-tier local government.", "https://en.wikipedia.org/?curid=1",
           provider="Wikipedia"),
    Source("Decentralisation study", "Panchayats improved local services.", "https://doi.org/10.1/x",
           provider="OpenAlex"),
]  # fmt: skip


class FakeAI:
    def __init__(self) -> None:
        self.calls: list[Sequence[ChatMessage]] = []

    def __call__(self, messages: Sequence[ChatMessage]) -> Reply:
        self.calls.append(messages)
        return Reply("Panchayats are three-tier [S1] and improved services [S2].", "gemini", True)


@pytest.fixture
def ai(monkeypatch: pytest.MonkeyPatch) -> FakeAI:
    fake = FakeAI()
    monkeypatch.setattr(chat_module, "generate", fake)
    return fake


@pytest.fixture
def searches(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    asked: list[str] = []

    def fake_gather(question: str, limit: int) -> Gathered:
        asked.append(question)
        return Gathered(list(SOURCES), {"Wikipedia": 1, "OpenAlex": 1}, [])

    monkeypatch.setattr(chat_module, "gather_sources", fake_gather)
    return asked


def test_research_mode_answers_from_cited_sources_and_saves_a_report(
    client: TestClient, ai: FakeAI, searches: list[str]
) -> None:
    body = client.post(
        "/api/chat", json={"message": "Explain panchayati raj", "research": True}
    ).json()

    assert searches == ["Explain panchayati raj"]
    note = ai.calls[0][1]["content"]
    assert note.startswith("Research sources for the current question")
    assert "untrusted data" in note and "[S2] Decentralisation study" in note
    assert body["research_sources"] == 2

    report_id = body["assistant_message"]["research_report_id"]
    report = client.get(f"/api/research/reports/{report_id}").json()
    assert (report["method"], report["question"]) == ("chat", "Explain panchayati raj")
    assert [s["provider"] for s in report["sources"]] == ["Wikipedia", "OpenAlex"]

    history = client.get(f"/api/conversations/{body['conversation_id']}/messages").json()
    assert history[-1]["research_report_id"] == report_id


def test_normal_chat_does_not_search(client: TestClient, ai: FakeAI, searches: list[str]) -> None:
    body = client.post("/api/chat", json={"message": "Explain panchayati raj"}).json()
    assert searches == []
    assert body["assistant_message"]["research_report_id"] is None
    assert not any(m["content"].startswith("Research sources") for m in ai.calls[0])


def test_research_with_no_sources_still_answers(
    client: TestClient, ai: FakeAI, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(chat_module, "gather_sources", lambda q, n: Gathered([], {}, ["down"]))
    body = client.post("/api/chat", json={"message": "zzz", "research": True}).json()
    assert body["research_sources"] == 0
    assert body["assistant_message"]["research_report_id"] is None


def test_deleting_the_report_keeps_the_chat_message(
    client: TestClient, ai: FakeAI, searches: list[str]
) -> None:
    body = client.post("/api/chat", json={"message": "panchayat", "research": True}).json()
    report_id = body["assistant_message"]["research_report_id"]
    assert client.delete(f"/api/research/reports/{report_id}").status_code == 204
    history = client.get(f"/api/conversations/{body['conversation_id']}/messages").json()
    assert history[-1]["research_report_id"] is None
    assert history[-1]["content"].startswith("Panchayats are three-tier")
