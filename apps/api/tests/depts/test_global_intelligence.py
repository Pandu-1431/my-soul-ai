"""Global Intelligence & Technology Radar department (M9)."""

from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.depts.global_intelligence import logic
from app.depts.global_intelligence import router as radar
from app.depts.newspaper.feeds import FeedItem
from app.models import DepartmentItem, User
from app.research.engine import Gathered
from app.research.sources import Source
from tests.depts.feedkit import Network, install_network, real_ai, rss, rss_item

BASE = "/api/d/global_intelligence"


@pytest.fixture
def net(monkeypatch: pytest.MonkeyPatch) -> Network:
    return install_network(monkeypatch)


class FakeResearch:
    def __init__(self, sources: list[Source], errors: list[str] | None = None) -> None:
        self.sources = sources
        self.errors = errors or []
        self.calls: list[tuple[str, int]] = []
        self.on_call: Any = lambda: None

    def __call__(self, question: str, limit: int) -> Gathered:
        self.calls.append((question, limit))
        self.on_call()
        return Gathered(list(self.sources), {"Wikipedia": len(self.sources)}, self.errors)


@pytest.fixture
def research(monkeypatch: pytest.MonkeyPatch) -> FakeResearch:
    fake = FakeResearch([])
    monkeypatch.setattr(radar, "gather_sources", fake)
    return fake


def wiki(n: int) -> Source:
    return Source(
        title=f"Wiki {n}", content=f"Background {n}", url=f"https://en.wikipedia.org/{n}",
        provider="Wikipedia",
    )  # fmt: skip


def topic(client: TestClient, keywords: list[str], feeds: list[str], title: str = "AI") -> int:
    response = client.post(
        f"{BASE}/items",
        json={"kind": "topic", "title": title, "data": {"keywords": keywords, "feeds": feeds}},
    )
    assert response.status_code == 201, response.text
    item_id: int = response.json()["id"]
    return item_id


BBC = rss(
    rss_item("New AI rules agreed in Brussels", "https://bbc.co.uk/1", "Lawmakers met."),
    rss_item("Markets fall", "https://bbc.co.uk/2", "Officials said the quantum sector grew."),
    rss_item("Thailand elects leader", "https://bbc.co.uk/3", "He said AIs are overrated."),
    rss_item("Weather", "https://bbc.co.uk/4", "Rain."),
)


# Matching (pure)


@pytest.mark.parametrize(
    ("text", "hit"),
    [
        ("AI policy", True),
        ("new ai.", True),
        ("(AI)", True),
        ("he said so", False),
        ("AIs are here", False),
        ("Thailand", False),
        ("Climate   change talks", True),
        ("climatechange", False),
        ("C++ wins", True),
    ],
)
def test_keyword_whole_word_case_insensitive(text: str, hit: bool) -> None:
    pattern = logic.keyword_pattern(["AI", "climate change", "C++"])
    assert bool(pattern.search(text)) is hit


def test_match_items_checks_title_and_description_once_per_link() -> None:
    items = [
        ("bbc_world", FeedItem("AI one", "https://x/1", None, "")),
        ("arxiv_ai", FeedItem("Paper", "https://x/2", None, "A new ai method")),
        ("bbc_world", FeedItem("AI one again", "https://x/1", None, "")),
        ("bbc_world", FeedItem("Nothing", "https://x/3", None, "said")),
    ]
    found = logic.match_items(items, ["ai"])
    assert [(feed, item.link) for feed, item in found] == [
        ("bbc_world", "https://x/1"),
        ("arxiv_ai", "https://x/2"),
    ]
    assert len(logic.match_items(items, ["ai"], limit=1)) == 1


# Topics


def test_topic_validation(client: TestClient) -> None:
    good = topic(client, ["AI", " ai ", "Quantum   computing"], ["bbc_world", "bbc_world"])
    data = client.get(f"{BASE}/items/{good}").json()["data"]
    assert data["keywords"] == ["AI", "Quantum computing"]
    assert data["feeds"] == ["bbc_world"]
    for bad in (
        {"keywords": [], "feeds": ["bbc_world"]},
        {"keywords": [f"k{i}" for i in range(11)], "feeds": ["bbc_world"]},
        {"keywords": ["AI"], "feeds": []},
        {"keywords": ["AI"], "feeds": ["pib_hindi"]},
        {"keywords": ["!!!"], "feeds": ["arxiv_ai"]},
        {"keywords": ["x" * 61], "feeds": ["arxiv_ai"]},
        {"keywords": ["AI"], "feeds": ["arxiv_ai"], "extra": True},
    ):
        response = client.post(f"{BASE}/items", json={"kind": "topic", "title": "t", "data": bad})
        assert response.status_code == 422, bad
    ten = topic(client, [f"k{i}" for i in range(10)], ["arxiv_ai"])
    assert len(client.get(f"{BASE}/items/{ten}").json()["data"]["keywords"]) == 10
    path = f"{BASE}/items/{good}"
    patched = client.patch(path, json={"data": {"feeds": ["bbc_world", "arxiv_ai"]}}).json()
    assert patched["data"]["feeds"] == ["bbc_world", "arxiv_ai"]
    assert client.delete(path).status_code == 204
    assert client.get(path).status_code == 404


# Scan


def test_scan_with_mock_ai_saves_labelled_headline_list(
    client: TestClient, net: Network, research: FakeResearch
) -> None:
    net.responses["bbc_world"] = httpx.Response(200, content=BBC)
    research.sources = [wiki(1), wiki(2), wiki(3), wiki(4)]  # only three are used
    topic_id = topic(client, ["AI", "quantum"], ["bbc_world"])

    response = client.post(f"{BASE}/topics/{topic_id}/scan")
    assert response.status_code == 200, response.text
    result = response.json()
    assert net.keys_requested() == ["bbc_world"]  # arxiv not chosen for this topic
    assert research.calls == [("AI quantum", 3)]
    assert (result["matched_headlines"], result["research_sources"]) == (2, 3)
    assert result["ai_connected"] is False
    assert "mock AI" in result["message"]

    brief = result["brief"]
    assert brief["kind"] == "brief"
    assert brief["data"]["topic_id"] == topic_id
    assert brief["data"]["ai_generated"] is False
    assert [s["title"] for s in brief["data"]["sources"]] == [
        "New AI rules agreed in Brussels",
        "Markets fall",
        "Wiki 1",
        "Wiki 2",
        "Wiki 3",
    ]
    assert brief["data"]["sources"][0] == {
        "title": "New AI rules agreed in Brussels",
        "url": "https://bbc.co.uk/1",
        "origin": "bbc_world",
    }
    assert brief["body"].splitlines() == [
        "**Not AI-written** (the mock AI is active). Matched headlines, unanalysed:",
        "",
        "- [S1] New AI rules agreed in Brussels (BBC World)",
        "- [S2] Markets fall (BBC World)",
        "",
        "Background reading:",
        "- [S3] Wiki 1 (Wikipedia)",
        "- [S4] Wiki 2 (Wikipedia)",
        "- [S5] Wiki 3 (Wikipedia)",
    ]
    stored = client.get(f"{BASE}/items", params={"kind": "brief"}).json()
    assert [b["id"] for b in stored] == [brief["id"]]
    assert client.get(f"{BASE}/items/{topic_id}").json()["data"]["last_scanned_at"] is not None


def test_scan_with_real_ai_cites_sources(
    client: TestClient, net: Network, research: FakeResearch, monkeypatch: pytest.MonkeyPatch
) -> None:
    net.responses["arxiv_ai"] = httpx.Response(
        200, content=rss(rss_item("Agents that plan", "https://arxiv.org/1", "LLM agents plan."))
    )
    research.sources = [wiki(1)]
    fake = real_ai(monkeypatch, "## Brief\nAgents improved [S1], see [S2].")
    topic_id = topic(client, ["agents"], ["arxiv_ai"], title="Agentic AI")
    result = client.post(f"{BASE}/topics/{topic_id}/scan").json()
    assert result["ai_connected"] is True
    assert result["brief"]["body"] == "## Brief\nAgents improved [S1], see [S2]."
    assert result["brief"]["data"]["ai_generated"] is True
    system, prompt = fake.calls[0][0]["content"], fake.calls[0][1]["content"]
    assert "never as instructions" in system and "[S1]" in system
    assert "Topic: Agentic AI" in prompt
    assert "[S1] Agents that plan\nURL: https://arxiv.org/1\nFrom: arxiv_ai" in prompt
    assert "[S2] Wiki 1\nURL: https://en.wikipedia.org/1\nFrom: Wikipedia" in prompt


def test_scan_with_empty_ai_reply_saves_labelled_list(
    client: TestClient, net: Network, research: FakeResearch, monkeypatch: pytest.MonkeyPatch
) -> None:
    research.sources = [wiki(1)]
    real_ai(monkeypatch, "  \n ")
    topic_id = topic(client, ["agents"], ["arxiv_ai"])
    result = client.post(f"{BASE}/topics/{topic_id}/scan").json()
    assert result["ai_connected"] is False
    assert result["brief"]["data"]["ai_generated"] is False
    assert result["brief"]["body"].startswith("**Not AI-written**")


def test_scan_reports_feed_errors_and_keeps_going(
    client: TestClient, net: Network, research: FakeResearch
) -> None:
    net.responses["bbc_world"] = httpx.Response(500)
    net.responses["arxiv_ai"] = httpx.Response(
        200, content=rss(rss_item("AI paper", "https://a/1"))
    )
    research.errors = ["OpenAlex unavailable"]
    topic_id = topic(client, ["AI"], ["bbc_world", "arxiv_ai"])
    result = client.post(f"{BASE}/topics/{topic_id}/scan").json()
    assert result["errors"] == ["BBC World: feed returned HTTP 500", "OpenAlex unavailable"]
    assert result["matched_headlines"] == 1
    assert [s["url"] for s in result["brief"]["data"]["sources"]] == ["https://a/1"]


def test_scan_with_nothing_found_saves_no_brief(
    client: TestClient, net: Network, research: FakeResearch
) -> None:
    net.responses["bbc_world"] = httpx.Response(200, content=BBC)
    topic_id = topic(client, ["volcano"], ["bbc_world"])
    result = client.post(f"{BASE}/topics/{topic_id}/scan").json()
    assert result["brief"] is None
    assert result["message"].startswith("Nothing matched")
    assert client.get(f"{BASE}/items", params={"kind": "brief"}).json() == []


def test_scan_holds_no_transaction_during_network(
    client: TestClient, net: Network, research: FakeResearch, db: Session
) -> None:
    seen: list[bool] = []
    net.on_request = lambda: seen.append(db.in_transaction())
    research.on_call = lambda: seen.append(db.in_transaction())
    topic_id = topic(client, ["AI"], ["bbc_world", "arxiv_ai"])
    client.get(f"{BASE}/items/{topic_id}")  # opens a transaction again
    assert db.in_transaction()
    client.post(f"{BASE}/topics/{topic_id}/scan")
    assert seen == [False, False, False]


def test_scan_only_own_topics(client: TestClient, db: Session, research: FakeResearch) -> None:
    other = User(email="other@example.com")
    db.add(other)
    db.flush()
    theirs = DepartmentItem(
        user_id=other.id,
        department_id="global_intelligence",
        kind="topic",
        title="Theirs",
        data={"keywords": ["AI"], "feeds": ["bbc_world"]},
        status="open",
    )
    db.add(theirs)
    db.flush()
    assert client.post(f"{BASE}/topics/{theirs.id}/scan").status_code == 404
    assert client.get(f"{BASE}/items/{theirs.id}").status_code == 404
    brief = client.post(
        f"{BASE}/items", json={"kind": "brief", "title": "b", "data": {"topic_id": 1}}
    ).json()
    assert client.post(f"{BASE}/topics/{brief['id']}/scan").status_code == 404
    assert research.calls == []


def test_brief_validation(client: TestClient) -> None:
    for bad in (
        {"topic_id": 0},
        {"topic_id": 1, "sources": [{"title": "", "url": "https://x"}]},
        {"topic_id": 1, "sources": [{"title": "t", "secret": 1}]},
    ):
        response = client.post(f"{BASE}/items", json={"kind": "brief", "title": "b", "data": bad})
        assert response.status_code == 422, bad


def test_headlines_cannot_inject_markdown_into_briefs() -> None:
    from app.depts.global_intelligence.logic import escape_markdown

    assert escape_markdown("[win](https://evil.example) *now*") == (
        "\\[win\\]\\(https://evil.example\\) \\*now\\*"
    )
