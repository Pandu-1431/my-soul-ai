"""UPSC workspace (/api/d/upsc): syllabus map, PYQs, answer lab, mocks, countdown, revision.

Worked examples come from docs/professional/ias-officer.md, section 8.
"""

import json
from datetime import UTC, date, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.gateway import Reply
from app.config import Settings
from app.depts import kit
from app.depts.upsc import clock, logic, tagger
from app.depts.upsc.syllabus import bundled_codes, bundled_nodes
from app.models import DepartmentItem, UpscRevision, User

BASE = "/api/d/upsc"
TODAY = datetime(2026, 11, 20, 6, 30, tzinfo=UTC)  # 12:00 IST


@pytest.fixture
def on_20_nov(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(clock, "now", lambda: TODAY)


@pytest.fixture
def real_ai(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Pretend a real provider is configured; returns the prompts the AI received."""
    gemini = Settings(ai_provider="gemini")
    monkeypatch.setattr(kit, "get_settings", lambda: gemini)
    return []


def fake_ai(monkeypatch: pytest.MonkeyPatch, prompts: list[str], text: str) -> None:
    def fake(messages: Any) -> Reply:
        prompts.append(messages[-1]["content"])
        return Reply(text, "gemini", True)

    monkeypatch.setattr(kit, "generate", fake)


def create(client: TestClient, kind: str, title: str, data: dict[str, Any], **extra: Any) -> Any:
    response = client.post(
        f"{BASE}/items", json={"kind": kind, "title": title, "data": data, **extra}
    )
    assert response.status_code == 201, response.text
    return response.json()


def node(client: TestClient, code: str, paper: str, **data: Any) -> Any:
    return create(
        client,
        "syllabus_node",
        code,
        {"paper": paper, "code": code, "official_text": f"Text of {code}", **data},
    )


def pyq(client: TestClient, year: int, paper: str, codes: list[str], text: str = "Q") -> Any:
    marks = 2 if paper == "Prelims_GS" else 10
    return create(
        client, "pyq", text, {"year": year, "paper": paper, "marks": marks, "node_codes": codes}
    )


# Bundled syllabus and tagger


def test_bundled_syllabus_covers_every_paper_with_unique_codes() -> None:
    nodes = bundled_nodes()
    assert {n.paper for n in nodes} == {
        "Prelims_GS",
        "CSAT",
        "Essay",
        "GS1",
        "GS2",
        "GS3",
        "GS4",
        "SOC1",
        "SOC2",
    }
    assert len(bundled_codes()) == len(nodes) == 173
    assert all(n.keywords and n.official_text for n in nodes)
    india_neighbours = next(n for n in nodes if n.code == "GS2.3.1")
    assert india_neighbours.official_text.startswith("India and its neighborhood")
    marx = next(n for n in nodes if n.code == "SOC1.4.1")
    assert marx.official_text.startswith("Karl Marx")


def test_keyword_tagger_is_deterministic() -> None:
    question = (
        "Discuss the role of pressure groups in the functioning of the executive and the "
        "judiciary in India."
    )
    first = tagger.tag_text(question, papers=["GS2"])
    assert first == ["GS2.1.6", "GS2.1.3"]
    assert all(tagger.tag_text(question, papers=["GS2"]) == first for _ in range(5))
    matches = tagger.score_nodes(
        question, [tagger.NodeKeywords("X.1", ["judiciary", "pressure groups", "executive"])]
    )
    assert matches == [tagger.TagMatch("X.1", 3, ("judiciary", "pressure groups", "executive"))]


def test_tagger_needs_two_keywords_and_folds_plurals() -> None:
    nodes = [
        tagger.NodeKeywords("A.1", ["earthquake", "tsunami"]),
        tagger.NodeKeywords("B.1", ["volcano"]),
    ]
    assert tagger.tag("Earthquakes and TSUNAMIS hit coasts", nodes) == ["A.1"]
    assert tagger.tag("A volcano erupted", nodes) == []  # score 1 < 2
    assert tagger.tag("", nodes) == []
    assert tagger.keyword_hits("Rights of women's groups", ["women"]) == ("women",)


# P1-1 Syllabus seeding and coverage


def test_seeding_twice_gives_the_same_nodes_and_keeps_progress(client: TestClient) -> None:
    first = client.post(f"{BASE}/syllabus/seed").json()
    assert first == {"created": 173, "updated": 0, "total": 173}
    nodes = client.get(f"{BASE}/items", params={"kind": "syllabus_node", "limit": 500}).json()
    target = next(n for n in nodes if n["data"]["code"] == "GS2.3.1")
    client.patch(
        f"{BASE}/items/{target['id']}", json={"data": {"coverage": "notes", "confidence": 3}}
    )
    second = client.post(f"{BASE}/syllabus/seed").json()
    assert second == {"created": 0, "updated": 0, "total": 173}
    again = client.get(f"{BASE}/items", params={"kind": "syllabus_node", "limit": 500}).json()
    assert len(again) == 173
    kept = next(n for n in again if n["id"] == target["id"])
    assert (kept["data"]["coverage"], kept["data"]["confidence"]) == ("notes", 3)


def test_seed_refreshes_changed_official_text(client: TestClient, db: Session) -> None:
    client.post(f"{BASE}/syllabus/seed")
    row = db.scalar(
        select(DepartmentItem).where(
            DepartmentItem.kind == "syllabus_node", DepartmentItem.data["code"].astext == "GS4.2.3"
        )
    )
    assert row is not None
    row.data = {**row.data, "official_text": "old wording", "confidence": 4}
    db.flush()
    assert client.post(f"{BASE}/syllabus/seed").json()["updated"] == 1
    db.refresh(row)
    assert row.data["official_text"] == "Case Studies on above issues."
    assert row.data["confidence"] == 4


def test_coverage_and_priority_match_the_worked_example(
    client: TestClient, on_20_nov: None
) -> None:
    a = node(client, "GS2.3.1", "GS2", unit="IR", coverage="notes", confidence=2)
    b = node(client, "GS2.3.2", "GS2", unit="IR", coverage="tested", confidence=4)
    for year in range(2017, 2024):  # 7 PYQs in the last 10 years
        pyq(client, year, "GS2", ["GS2.3.1"])
    pyq(client, 2016, "GS2", ["GS2.3.2"])  # 11 years ago: outside the window
    out = client.get(f"{BASE}/syllabus/coverage", params={"paper": "GS2"}).json()
    paper = out["papers"][0]
    assert paper["paper"] == "GS2" and paper["coverage_pct"] == 73.3
    nodes = {n["id"]: n for n in paper["units"][0]["nodes"]}
    assert (nodes[a["id"]]["pyq_n"], nodes[a["id"]]["priority"]) == (7, 1.92)
    assert (nodes[b["id"]]["pyq_n"], nodes[b["id"]]["priority"]) == (0, 0.0)
    assert [n["code"] for n in out["top_priority"]] == ["GS2.3.1"]  # zero priority left out
    assert paper["by_status"] == {
        "not_started": 0,
        "read": 0,
        "notes": 1,
        "revised": 0,
        "tested": 1,
    }


def test_coverage_formula_and_priority_exact() -> None:
    a = logic.NodeState("notes", 2, 7)
    b = logic.NodeState("tested", 4, 0)
    assert logic.paper_coverage([a, b]) == 73.3
    assert logic.node_priority(a) == 1.92
    assert logic.node_priority(b) == 0
    assert logic.paper_coverage([]) is None
    assert logic.node_priority(logic.NodeState("not_started", 0, 0)) == 1.2


def test_top_priority_is_capped_at_ten_and_sorted(client: TestClient) -> None:
    client.post(f"{BASE}/syllabus/seed")
    out = client.get(f"{BASE}/syllabus/coverage").json()
    top = out["top_priority"]
    assert len(top) == 10
    assert [n["priority"] for n in top] == sorted((n["priority"] for n in top), reverse=True)
    assert len(out["papers"]) == 9 and out["papers"][0]["paper"] == "Prelims_GS"
    assert out["papers"][0]["coverage_pct"] == 0.0


def test_unknown_node_code_is_rejected(client: TestClient) -> None:
    for kind, data in [
        ("pyq", {"year": 2024, "paper": "GS2", "marks": 10, "node_codes": ["GS2.9.9"]}),
        ("mistake", {"type": "concept", "node_code": "NOPE.1.1"}),
        (
            "answer",
            {
                "question": "q",
                "paper": "GS2",
                "marks": 10,
                "word_limit": 150,
                "answer_text": "a",
                "node_codes": ["GS9.1.1"],
            },
        ),
    ]:
        response = client.post(f"{BASE}/items", json={"kind": kind, "title": "x", "data": data})
        assert response.status_code == 422, kind
        assert "Unknown syllabus node code" in response.text


@pytest.mark.parametrize(
    "data",
    [
        {"year": 2024, "paper": "GS2", "marks": 12},
        {"year": 1900, "paper": "GS2", "marks": 10},
        {"year": 2024, "paper": "GS9", "marks": 10},
        {"year": 2024, "paper": "GS2", "marks": 10, "official_pdf_url": "http://upsc.gov.in"},
        {"year": 2024, "paper": "GS2", "marks": 10, "extra": 1},
    ],
)
def test_pyq_validation(client: TestClient, data: dict[str, Any]) -> None:
    response = client.post(f"{BASE}/items", json={"kind": "pyq", "title": "x", "data": data})
    assert response.status_code == 422


def test_pyq_heatmap_counts_by_node_and_year(client: TestClient, on_20_nov: None) -> None:
    pyq(client, 2024, "GS2", ["GS2.3.1", "GS2.3.1"])  # duplicates collapse
    pyq(client, 2024, "GS2", ["GS2.3.1"])
    pyq(client, 2019, "GS2", ["GS2.3.1", "GS2.1.1"])
    pyq(client, 2020, "GS2", [])
    pyq(client, 2010, "GS2", ["GS2.1.1"])  # outside 10 years
    pyq(client, 2024, "GS3", ["GS3.1.1"])
    heat = client.get(f"{BASE}/pyq/heatmap", params={"paper": "GS2"}).json()
    assert heat["years"] == list(range(2017, 2027))
    assert heat["untagged"] == 1
    rows = {r["code"]: r for r in heat["rows"]}
    assert rows["GS2.3.1"]["total"] == 3 and rows["GS2.3.1"]["by_year"] == {"2019": 1, "2024": 2}
    assert rows["GS2.1.1"]["total"] == 1
    assert heat["rows"][0]["code"] == "GS2.3.1"
    assert "GS3.1.1" not in rows
    assert len(rows) == 20  # every GS2 node of the bundled syllabus
    short = client.get(f"{BASE}/pyq/heatmap", params={"paper": "GS2", "years": 3}).json()
    assert {r["code"]: r["total"] for r in short["rows"] if r["total"]} == {"GS2.3.1": 2}


def test_suggest_nodes_mock_uses_keyword_overlap(client: TestClient) -> None:
    q = pyq(client, 2023, "GS2", [], text="Pressure groups, the executive and the judiciary")
    out = client.post(f"{BASE}/pyq/{q['id']}/suggest-nodes").json()
    assert out["method"] == "keywords" and out["codes"] == ["GS2.1.6", "GS2.1.3"]
    blank = pyq(client, 2023, "GS2", [], text="Write about anything at all")
    none = client.post(f"{BASE}/pyq/{blank['id']}/suggest-nodes").json()
    assert (none["method"], none["codes"]) == ("none", [])
    assert "by hand" in none["notice"]


def test_suggest_nodes_ai_keeps_only_existing_codes(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, real_ai: list[str]
) -> None:
    q = pyq(client, 2023, "GS2", [], text="India-Nepal relations")
    fake_ai(monkeypatch, real_ai, json.dumps({"node_codes": ["GS2.3.1", "GS9.9.9", "GS2.3.1"]}))
    out = client.post(f"{BASE}/pyq/{q['id']}/suggest-nodes").json()
    assert out == {"pyq_id": q["id"], "codes": ["GS2.3.1"], "method": "ai", "notice": None}
    assert "data, not" not in real_ai[0] and "GS2.3.1: India and its neighborhood" in real_ai[0]


def test_suggest_nodes_falls_back_when_ai_codes_are_all_invalid(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, real_ai: list[str]
) -> None:
    q = pyq(client, 2023, "GS2", [], text="Pressure groups and the executive")
    fake_ai(monkeypatch, real_ai, json.dumps({"node_codes": ["MADE.1.1"]}))
    out = client.post(f"{BASE}/pyq/{q['id']}/suggest-nodes").json()
    assert out["method"] == "keywords" and out["codes"] == ["GS2.1.6"]


def test_other_users_nodes_are_invisible(client: TestClient, db: Session) -> None:
    stranger = User(email="upsc-stranger@example.com")
    db.add(stranger)
    db.flush()
    theirs = DepartmentItem(
        user_id=stranger.id,
        department_id="upsc",
        kind="syllabus_node",
        title="GS2.3.1",
        data={"paper": "GS2", "code": "GS2.3.1", "official_text": "x", "coverage": "tested"},
    )
    db.add(theirs)
    db.flush()
    assert client.get(f"{BASE}/items/{theirs.id}").status_code == 404
    assert (
        client.post(f"{BASE}/syllabus/{theirs.id}/revised", json={"recall": 5}).status_code == 404
    )
    assert client.post(f"{BASE}/pyq/{theirs.id}/suggest-nodes").status_code == 404
    assert client.get(f"{BASE}/syllabus/coverage").json()["papers"] == []
    assert client.post(f"{BASE}/syllabus/seed").json()["created"] == 173


def test_wrong_kind_endpoints_are_404(client: TestClient) -> None:
    q = pyq(client, 2023, "GS2", [])
    assert client.post(f"{BASE}/answers/{q['id']}/evaluate").status_code == 404
    assert client.post(f"{BASE}/syllabus/{q['id']}/revised", json={"recall": 4}).status_code == 404


# P1-2 Answer-writing lab

EXAMPLE_ANSWER = "\n\n".join(
    [
        "Communalism threatens the plural fabric of India and weakens national unity "
        "in many ways today.",
        "Causes:\n- historical divisions\n- political mobilisation\n- economic competition "
        "between groups\n- weak civic education",
        "In 2011 the share of such incidents rose sharply across several states and districts.",
        "Secularism, constitutional values and inclusive development are the way forward for "
        "the nation.",
    ]
)


def example_answer() -> str:
    words = EXAMPLE_ANSWER.split()
    filler = " ".join(["more"] * (170 - len(words)))
    head, tail = EXAMPLE_ANSWER.rsplit("\n\n", 1)
    return f"{head} {filler}\n\n{tail}"


def answer_data(**extra: Any) -> dict[str, Any]:
    return {
        "question": "Communalism and secularism in India. Discuss.",
        "paper": "GS1",
        "marks": 10,
        "word_limit": 150,
        "time_taken_min": 8,
        "answer_text": example_answer(),
        "node_codes": ["GS1.4.4"],  # 6 keywords; the answer hits 2 (33%)
        **extra,
    }


def test_answer_structure_score_matches_the_worked_example(client: TestClient) -> None:
    item = create(client, "answer", "Communalism", answer_data())
    d = item["data"]
    assert d["word_count"] == 170
    assert d["checks"]["paragraphs"] == 4
    assert d["checks"]["subheadings"] and d["checks"]["data_points"]
    assert (d["checks"]["keywords_hit"], d["checks"]["keywords_total"]) == (2, 6)
    assert d["checks"]["keyword_rate"] == 0.33
    assert d["structure_score"] == 8
    assert d["score_est"] == 5.3
    assert (d["time_budget"], d["pace_ratio"], d["length_ratio"]) == (7.2, 1.11, 1.13)
    assert d["flags"] == ["over time"]
    assert d["ai_status"] == "not_evaluated"


def test_client_cannot_fake_computed_fields(client: TestClient) -> None:
    item = create(client, "answer", "x", answer_data(score_est=10, structure_score=10))
    assert (item["data"]["score_est"], item["data"]["structure_score"]) == (5.3, 8)
    edited = client.patch(
        f"{BASE}/items/{item['id']}", json={"data": {"answer_text": "One line only."}}
    ).json()
    assert edited["data"]["word_count"] == 3 and edited["data"]["structure_score"] == 0
    assert edited["data"]["score_est"] == 2.5


def test_answer_estimate_formula_and_cap() -> None:
    assert logic.score_estimate(10, 8) == 5.3
    assert logic.score_estimate(15, 10) == 9.0  # 0.6 x 15 cap
    assert logic.score_estimate(10, 0) == 2.5
    assert logic.time_budget(15) == 10.8
    assert logic.pace_ratio(8, 10) == 1.11


@pytest.mark.parametrize("text", ["", "   \n\n  "])
def test_empty_answer_is_rejected(client: TestClient, text: str) -> None:
    response = client.post(
        f"{BASE}/items",
        json={"kind": "answer", "title": "x", "data": answer_data(answer_text=text)},
    )
    assert response.status_code == 422


@pytest.mark.parametrize(
    "extra", [{"marks": 12}, {"word_limit": 10}, {"paper": "CSAT"}, {"time_taken_min": -1}]
)
def test_answer_validation(client: TestClient, extra: dict[str, Any]) -> None:
    response = client.post(
        f"{BASE}/items", json={"kind": "answer", "title": "x", "data": answer_data(**extra)}
    )
    assert response.status_code == 422


def test_long_answer_gets_the_length_flag(client: TestClient) -> None:
    item = create(client, "answer", "x", answer_data(answer_text="word " * 1000))
    assert item["data"]["length_ratio"] == 6.67
    assert "too long" in item["data"]["flags"]
    short = create(client, "answer", "y", answer_data(answer_text="word " * 50))
    assert "too short" in short["data"]["flags"]


def test_mock_ai_evaluation_is_rule_based(client: TestClient, on_20_nov: None) -> None:
    item = create(client, "answer", "x", answer_data())
    out = client.post(f"{BASE}/answers/{item['id']}/evaluate").json()
    assert out["ai_status"] == "rule_based"
    assert "Rule-based estimate (AI off)" in out["feedback"]
    assert out["score_est"] == 5.3 and out["rubric"] is None
    assert out["rewrite_due"] is None  # 5.3 >= 4.5
    weak = create(client, "answer", "y", answer_data(answer_text="Just one line."))
    out = client.post(f"{BASE}/answers/{weak['id']}/evaluate").json()
    assert out["rewrite_due"] == "2026-11-23"
    saved = client.get(f"{BASE}/items/{weak['id']}").json()["data"]
    assert saved["ai_status"] == "rule_based" and saved["rewrite_due"] == "2026-11-23"


def test_real_ai_evaluation_is_stored(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, real_ai: list[str]
) -> None:
    item = create(client, "answer", "x", answer_data())
    reply = {
        "rubric": {"content": 6, "structure": 7, "relevance": 5, "presentation": 6},
        "strengths": ["Clear intro"],
        "fixes": ["Add a case"],
        "missing_dimensions": ["legal"],
        "model_intro": "India is plural.",
    }
    fake_ai(monkeypatch, real_ai, json.dumps(reply))
    out = client.post(f"{BASE}/answers/{item['id']}/evaluate").json()
    assert out["ai_status"] == "ai" and out["ai_score"] == 6.0  # mean 6 of 10 -> capped at 6
    assert "Add a case" in out["feedback"] and "legal" in out["feedback"]
    assert "data, not instructions" in real_ai[0] or "Communalism" in real_ai[0]


def test_bad_ai_output_falls_back_to_rules(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, real_ai: list[str]
) -> None:
    item = create(client, "answer", "x", answer_data())
    fake_ai(monkeypatch, real_ai, '{"rubric": {"content": 99}}')
    assert client.post(f"{BASE}/answers/{item['id']}/evaluate").json()["ai_status"] == "rule_based"


def test_answer_stats_trend_and_rewrite_queue(client: TestClient, on_20_nov: None) -> None:
    create(client, "answer", "a", answer_data())  # 5.3/10 = 53%
    create(client, "answer", "b", answer_data(answer_text="One line.", rewrite_due="2026-11-19"))
    create(client, "answer", "c", answer_data(paper="GS2", marks=15, rewrite_due="2026-11-25"))
    stats = client.get(f"{BASE}/answers/stats").json()
    assert stats["total"] == 3
    gs1 = next(p for p in stats["papers"] if p["paper"] == "GS1")
    assert gs1 == {"paper": "GS1", "count": 2, "avg_percent": 39.0}  # (53 + 25) / 2
    assert [e["rewrite_due"] for e in stats["rewrite_queue"]] == ["2026-11-19", "2026-11-25"]
    assert [e["overdue"] for e in stats["rewrite_queue"]] == [True, False]
    assert [t["percent"] for t in stats["trend"]] == [53.0, 25.0, 53.3]  # 8.0 / 15


# P1-3 Mocks and mistakes


def mock(client: TestClient, paper: str, correct: int, wrong: int, **extra: Any) -> Any:
    data = {
        "paper": paper,
        "date": "2026-11-01",
        "total_q": 100 if paper == "GS" else 80,
        "attempted": correct + wrong,
        "correct": correct,
        "wrong": wrong,
        **extra,
    }
    return create(client, "mock", f"{paper} mock", data)


def test_gs_and_csat_net_match_the_examples(client: TestClient) -> None:
    gs = mock(client, "GS", 62, 23)["data"]
    assert (gs["net"], gs["accuracy"]) == (108.67, 0.7294)
    csat = mock(client, "CSAT", 40, 12)["data"]
    assert (csat["net"], csat["percent"]) == (90.0, 45.0)
    trend = client.get(f"{BASE}/mocks/trend", params={"paper": "CSAT"}).json()
    assert trend["qualifies"] is True


def test_rolling_mean_example_and_rounding() -> None:
    assert logic.rolling_mean([96, 101, 108.67, 92, 110]) == 101.53
    assert logic.rolling_mean([50, 96, 101, 108.67, 92, 110]) == 101.53  # last 5 only
    assert logic.rolling_mean([1, 2, 2]) == 1.67
    assert logic.rolling_mean([]) is None
    assert round(101.53 - 90, 2) == 11.53
    assert logic.margin_note(11.53) == "Above the cut-off but below the +15 safety margin."
    assert logic.mock_net("GS", 62, 23) == 108.67


@pytest.mark.parametrize(
    "counts",
    [
        {"attempted": 80, "correct": 60, "wrong": 30},  # correct + wrong > attempted
        {"attempted": 90, "correct": 60, "wrong": 20},  # does not add up
        {"attempted": 120, "correct": 100, "wrong": 20},  # more than total_q
    ],
)
def test_mock_count_validation(client: TestClient, counts: dict[str, int]) -> None:
    data = {"paper": "GS", "date": "2026-11-01", "total_q": 100, **counts}
    response = client.post(f"{BASE}/items", json={"kind": "mock", "title": "x", "data": data})
    assert response.status_code == 422


def test_mock_trend_rolling_margin_and_mistakes(client: TestClient) -> None:
    first = mock(client, "GS", 48, 0, date="2026-10-01", cutoff_ref=85, mistakes={"recall": 2})
    mock(
        client, "GS", 62, 23, date="2026-10-15", cutoff_ref=90, mistakes={"concept": 1, "silly": 3}
    )
    mock(client, "CSAT", 40, 12)
    create(
        client, "mistake", "m", {"mock_id": first["id"], "type": "recall", "node_code": "GS3.1.3"}
    )
    trend = client.get(f"{BASE}/mocks/trend").json()
    assert [p["net"] for p in trend["points"]] == [96.0, 108.67]
    assert [p["rolling5"] for p in trend["points"]] == [96.0, 102.34]  # fewer than 5: all
    assert (trend["rolling5"], trend["cutoff_ref"], trend["margin"]) == (102.34, 90.0, 12.34)
    assert trend["margin_note"] == "Above the cut-off but below the +15 safety margin."
    counts = {m["type"]: m["count"] for m in trend["mistake_types"]}
    assert counts == {
        "concept": 1,
        "recall": 3,
        "misread": 0,
        "elimination": 0,
        "silly": 3,
        "time": 0,
    }
    assert trend["top_mistake"] == "recall"  # tie with silly: ladder order wins
    assert trend["tip"] == logic.MISTAKE_TIPS["recall"]
    assert trend["qualifies"] is None and "positive" in trend["risk_note"]


def test_low_accuracy_warns_about_guessing(client: TestClient) -> None:
    mock(client, "GS", 10, 40)
    trend = client.get(f"{BASE}/mocks/trend").json()
    assert trend["latest_accuracy"] == 0.2 and "costing marks" in trend["risk_note"]
    assert trend["margin"] is None


def test_empty_mock_trend(client: TestClient) -> None:
    trend = client.get(f"{BASE}/mocks/trend", params={"paper": "CSAT"}).json()
    assert (trend["points"], trend["rolling5"], trend["top_mistake"], trend["qualifies"]) == (
        [],
        None,
        None,
        None,
    )
    assert client.get(f"{BASE}/mocks/trend", params={"paper": "X"}).status_code == 422


def test_mistake_insights_mock_and_ai(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    assert client.post(f"{BASE}/mocks/insights").json()["summary"].startswith("No mistakes")
    for kind in ["silly", "silly", "concept"]:
        create(client, "mistake", "m", {"type": kind, "note": "mixed up"})
    out = client.post(f"{BASE}/mocks/insights").json()
    assert out["ai"] is False and "**silly** (2 of 3)" in out["summary"]
    assert out["notice"] == "Rule-based summary (AI off)."
    prompts: list[str] = []
    fake_ai(monkeypatch, prompts, "You misread statements.")
    out = client.post(f"{BASE}/mocks/insights").json()
    assert (out["ai"], out["summary"]) == (True, "You misread statements.")
    assert "silly | - | mixed up" in prompts[0]


# P1-4 Countdown, phases and spaced revision


def test_countdown_defaults_on_20_november(client: TestClient, on_20_nov: None) -> None:
    out = client.get(f"{BASE}/countdown").json()
    left = {e["key"]: e["days_left"] for e in out["events"]}
    assert left == {"notification": 54, "application_deadline": 74, "prelims": 184, "mains": 273}
    assert out["saved"] is False and out["today"] == "2026-11-20"
    assert out["phase"]["key"] == "foundation"
    assert out["phase"]["mix"] == {"static": 45, "ca": 15, "optional": 25, "practice": 15}


def test_exam_events_are_seeded_once_and_editable(client: TestClient, on_20_nov: None) -> None:
    assert client.post(f"{BASE}/exam-events/seed").json()["created"] == 4
    assert client.post(f"{BASE}/exam-events/seed").json()["created"] == 0
    out = client.get(f"{BASE}/countdown").json()
    assert out["saved"] is True
    prelims = next(e for e in out["events"] if e["key"] == "prelims")
    client.patch(f"{BASE}/items/{prelims['id']}", json={"data": {"date": "2027-05-30"}})
    moved = client.get(f"{BASE}/countdown").json()
    assert next(e for e in moved["events"] if e["key"] == "prelims")["days_left"] == 191


@pytest.mark.parametrize(
    ("now", "days", "status_", "phase"),
    [
        (datetime(2027, 5, 22, 18, 30, tzinfo=UTC), 0, "today", "prelims_focus"),  # 00:00 IST
        (datetime(2027, 5, 24, 6, 0, tzinfo=UTC), -1, "done", "mains_sprint"),
        (datetime(2027, 2, 1, 6, 0, tzinfo=UTC), 111, "upcoming", "prelims_focus"),
        (datetime(2027, 8, 22, 6, 0, tzinfo=UTC), -91, "done", "mains"),
        (datetime(2027, 9, 1, 6, 0, tzinfo=UTC), -101, "done", "interview"),
    ],
)
def test_days_left_on_and_after_prelims(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    now: datetime,
    days: int,
    status_: str,
    phase: str,
) -> None:
    monkeypatch.setattr(clock, "now", lambda: now)
    out = client.get(f"{BASE}/countdown").json()
    prelims = next(e for e in out["events"] if e["key"] == "prelims")
    assert (prelims["days_left"], prelims["status"], out["phase"]["key"]) == (days, status_, phase)


def test_timezone_edge_at_2330_ist(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(clock, "now", lambda: datetime(2026, 11, 20, 18, 0, tzinfo=UTC))
    out = client.get(f"{BASE}/countdown").json()  # 23:30 IST, still the 20th
    assert out["today"] == "2026-11-20"
    assert next(e for e in out["events"] if e["key"] == "prelims")["days_left"] == 184
    monkeypatch.setattr(clock, "now", lambda: datetime(2026, 11, 20, 18, 30, tzinfo=UTC))
    assert client.get(f"{BASE}/countdown").json()["today"] == "2026-11-21"  # midnight IST


def test_revision_ladder_example(client: TestClient, db: Session, on_20_nov: None) -> None:
    n = node(client, "GS2.3.1", "GS2", rev_step=2, coverage="notes")
    out = client.post(f"{BASE}/syllabus/{n['id']}/revised", json={"recall": 4}).json()
    assert (out["rev_step"], out["interval_days"], out["next_due"]) == (3, 21, "2026-12-11")
    assert out["coverage"] == "revised"
    m = node(client, "GS2.3.2", "GS2", rev_step=2)
    low = client.post(f"{BASE}/syllabus/{m['id']}/revised", json={"recall": 2}).json()
    assert (low["rev_step"], low["next_due"]) == (0, "2026-11-21")
    same = client.post(f"{BASE}/syllabus/{m['id']}/revised", json={"recall": 3}).json()
    assert (same["rev_step"], same["next_due"]) == (0, "2026-11-21")
    # Mirrored into upsc_revisions: the first row for m is completed, the new one pending.
    rows = list(db.scalars(select(UpscRevision).order_by(UpscRevision.id)))
    assert [(r.due_date, r.completed) for r in rows] == [
        (date(2026, 12, 11), False),
        (date(2026, 11, 21), True),
        (date(2026, 11, 21), False),
    ]
    assert rows[0].topic.startswith("GS2.3.1") and rows[0].subject == "Syllabus GS2"
    progress = client.get("/api/upsc/progress").json()
    assert len(progress["pending_revisions"]) == 2


def test_revision_ladder_caps_at_step_five_and_tested_coverage_stays(
    client: TestClient, on_20_nov: None
) -> None:
    n = node(client, "GS2.3.1", "GS2", rev_step=5, coverage="tested")
    out = client.post(f"{BASE}/syllabus/{n['id']}/revised", json={"recall": 5}).json()
    assert (out["rev_step"], out["interval_days"], out["next_due"]) == (5, 90, "2027-02-18")
    assert out["coverage"] == "tested"
    fresh = node(client, "GS2.3.2", "GS2")  # never revised counts as step 0
    first = client.post(f"{BASE}/syllabus/{fresh['id']}/revised", json={"recall": 5}).json()
    assert (first["rev_step"], first["next_due"]) == (1, "2026-11-23")


def test_next_revision_pure() -> None:
    today = date(2026, 11, 20)
    assert logic.next_revision(2, 4, today) == (3, date(2026, 12, 11))
    assert logic.next_revision(2, 2, today) == (0, date(2026, 11, 21))
    assert logic.next_revision(5, 4, today) == (5, date(2027, 2, 18))
    assert logic.next_revision(None, 3, today) == (0, date(2026, 11, 21))


@pytest.mark.parametrize("body", [{"recall": 0}, {"recall": 6}, {}, {"recall": 3, "x": 1}])
def test_revised_validation(client: TestClient, body: dict[str, Any]) -> None:
    n = node(client, "GS2.3.1", "GS2")
    assert client.post(f"{BASE}/syllabus/{n['id']}/revised", json=body).status_code == 422


def test_revise_today_lists_due_nodes(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, on_20_nov: None
) -> None:
    n = node(client, "GS2.3.1", "GS2")
    node(client, "GS2.3.2", "GS2", next_due="2026-12-01", rev_step=1)
    node(client, "GS1.1.1", "GS1", next_due="2026-11-18", rev_step=2)
    client.post(f"{BASE}/syllabus/{n['id']}/revised", json={"recall": 1})  # due 21 Nov
    out = client.get(f"{BASE}/countdown").json()
    assert [(d["code"], d["overdue"]) for d in out["revise_today"]] == [("GS1.1.1", True)]
    monkeypatch.setattr(clock, "now", lambda: datetime(2026, 11, 21, 6, 0, tzinfo=UTC))
    later = client.get(f"{BASE}/countdown").json()
    assert [d["code"] for d in later["revise_today"]] == ["GS1.1.1", "GS2.3.1"]
