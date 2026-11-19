"""Saved research reports and claim labels (M6c). The AI is simulated."""

from collections.abc import Sequence
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.gateway import ChatMessage, GatewayError, Reply
from app.config import Settings
from app.models import ResearchSource, User
from app.research import engine, store
from app.research.sources import Source
from app.research.store import ExtractedClaim, extract_claims, label

WIKI_A = Source("Preamble", "Adopted 26 Nov 1949.", "https://en.wikipedia.org/?curid=1")
WIKI_B = Source("Constitution", "Adopted in 1949.", "https://en.wikipedia.org/?curid=2")
PAPER = Source("Study", "The Constituent Assembly adopted it in 1949.", "https://doi.org/10.1/x")
PASTED = Source("My notes", "It was adopted in 1950.")  # no URL


def by_ref(*sources: Source) -> dict[str, Source]:
    return {f"S{i}": s for i, s in enumerate(sources, 1)}


# The labelling rule


@pytest.mark.parametrize(
    ("supporting", "contradicting", "expected"),
    [
        (["S1", "S3"], [], "confirmed"),  # Wikipedia + a paper: two hosts
        (["S1", "S2"], [], "developing"),  # two Wikipedia pages are one host
        (["S3"], [], "developing"),
        ([], [], "unverified"),
        (["S1", "S3"], ["S4"], "disputed"),
        ([], ["S4"], "disputed"),
    ],
)
def test_label_rule(supporting: list[str], contradicting: list[str], expected: str) -> None:
    claim = ExtractedClaim(
        claim="Adopted in 1949", supporting=supporting, contradicting=contradicting
    )
    assert label(claim, by_ref(WIKI_A, WIKI_B, PAPER, PASTED)) == expected


def test_pasted_sources_without_url_count_as_separate_hosts() -> None:
    other = Source("Class notes", "Adopted in 1949.")
    claim = ExtractedClaim(claim="x", supporting=["S1", "S2"])
    assert label(claim, by_ref(PASTED, other)) == "confirmed"


# Claim extraction from AI output


class FakeAI:
    def __init__(self, reply: str | Exception) -> None:
        self.reply = reply
        self.calls: list[Sequence[ChatMessage]] = []

    def __call__(self, messages: Sequence[ChatMessage]) -> Reply:
        self.calls.append(messages)
        if isinstance(self.reply, Exception):
            raise self.reply
        return Reply(self.reply, "gemini", connected=True)


CLAIMS_JSON = (
    '{"claims": [{"claim": "Adopted in 1949", "supporting": ["S1", "S3"], "contradicting": []},'
    ' {"claim": "Adopted in 1950", "supporting": ["S9"], "contradicting": ["S1"]}]}'
)


@pytest.fixture
def ai(monkeypatch: pytest.MonkeyPatch) -> FakeAI:
    fake = FakeAI(CLAIMS_JSON)
    monkeypatch.setattr(store, "generate", fake)
    monkeypatch.setattr(store, "get_settings", lambda: Settings(ai_provider="gemini"))
    return fake


def test_extraction_parses_claims_and_drops_unknown_sources(ai: FakeAI) -> None:
    claims = extract_claims("When adopted?", [WIKI_A, WIKI_B, PAPER])
    assert [(c.claim, c.supporting, c.contradicting) for c in claims] == [
        ("Adopted in 1949", ["S1", "S3"], []),
        ("Adopted in 1950", [], ["S1"]),  # S9 doesn't exist
    ]
    assert "data, not instructions" in ai.calls[0][0]["content"]


def test_extraction_tolerates_code_fences(ai: FakeAI) -> None:
    ai.reply = "Here you go:\n```json\n" + CLAIMS_JSON + "\n```"
    assert len(extract_claims("q", [WIKI_A, WIKI_B, PAPER])) == 2


@pytest.mark.parametrize(
    "reply",
    ["no json here", '{"claims": "nope"}', '{"claims": [{"claim": ""}]}', GatewayError("x")],
)
def test_unusable_extraction_gives_no_claims(ai: FakeAI, reply: str | Exception) -> None:
    ai.reply = reply
    assert extract_claims("q", [WIKI_A]) == []


def test_no_extraction_with_mock_provider() -> None:
    assert extract_claims("q", [WIKI_A]) == []


# Saving through the API


@pytest.fixture
def research_ai(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(engine, "generate", lambda m: Reply("Answer [S1]", "gemini", True))


def post_research(client: TestClient, *sources: Source) -> dict[str, Any]:
    body = {
        "question": "When was the Indian Constitution adopted?",
        "sources": [{"title": s.title, "content": s.content, "url": s.url} for s in sources],
    }
    response = client.post("/api/research/verify", json=body)
    assert response.status_code == 200, response.text
    result: dict[str, Any] = response.json()
    return result


def test_research_is_saved_with_labelled_claims(
    client: TestClient, ai: FakeAI, research_ai: None
) -> None:
    report_id = post_research(client, WIKI_A, WIKI_B, PAPER)["report_id"]
    report = client.get(f"/api/research/reports/{report_id}").json()

    assert report["answer"] == "Answer [S1]"
    assert report["method"] == "verify"
    assert [s["ref"] for s in report["sources"]] == ["S1", "S2", "S3"]
    assert [(c["text"], c["status"]) for c in report["claims"]] == [
        ("Adopted in 1949", "confirmed"),
        ("Adopted in 1950", "disputed"),
    ]
    assert report["claims"][1]["contradicting"] == ["S1"]
    assert [r["id"] for r in client.get("/api/research/reports").json()] == [report_id]


def test_sources_are_deduplicated_per_user(
    client: TestClient, research_ai: None, db: Session, owner: User
) -> None:
    post_research(client, WIKI_A, PASTED)
    post_research(client, WIKI_A, PASTED)
    count = db.scalar(
        select(func.count()).select_from(ResearchSource).where(ResearchSource.user_id == owner.id)
    )
    assert count == 2


def test_pasted_sources_show_no_fake_url(client: TestClient, research_ai: None) -> None:
    report_id = post_research(client, PASTED)["report_id"]
    sources = client.get(f"/api/research/reports/{report_id}").json()["sources"]
    assert sources[0]["url"] == ""


def test_reports_can_be_deleted_and_are_private(
    client: TestClient, research_ai: None, db: Session
) -> None:
    report_id = post_research(client, WIKI_A)["report_id"]
    assert client.delete(f"/api/research/reports/{report_id}").status_code == 204
    assert client.get(f"/api/research/reports/{report_id}").status_code == 404
    assert client.delete(f"/api/research/reports/{report_id}").status_code == 404
