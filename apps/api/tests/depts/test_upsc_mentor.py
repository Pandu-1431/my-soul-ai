"""UPSC expert mentor: knowledge base, learner model, lessons, practice, next steps.

Worked examples come from docs/professional/upsc-mentor.md, section 2.
"""

import json
import math
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai import gateway
from app.ai.gateway import GatewayError, Reply
from app.config import Settings
from app.depts import kit
from app.depts.upsc import clock, mentor
from app.depts.upsc.mentor_router import clean_citations
from app.depts.upsc.syllabus import bundled_nodes
from app.knowledge import store
from app.models import DepartmentItem, KnowledgeChunk, Memory, User

BASE = "/api/d/upsc"
M = f"{BASE}/mentor"
SYLLABUS_CHUNKS = len(bundled_nodes())
TODAY = datetime(2026, 11, 21, 6, 30, tzinfo=UTC)  # 12:00 IST
GS2_UNIT = "Constitution and polity"


@pytest.fixture(autouse=True)
def on_21_nov(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(clock, "now", lambda: TODAY)


@pytest.fixture
def real_ai(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pretend a real chat provider is configured (embeddings stay on the mock)."""
    gemini = Settings(ai_provider="gemini")
    monkeypatch.setattr(kit, "get_settings", lambda: gemini)


def fake_ai(monkeypatch: pytest.MonkeyPatch, text: str, prompts: list[str] | None = None) -> None:
    def fake(messages: Any) -> Reply:
        if prompts is not None:
            prompts.append(messages[-1]["content"])
        return Reply(text, "gemini", True)

    monkeypatch.setattr(kit, "generate", fake)


def note(client: TestClient, title: str, body: str, codes: list[str] | None = None) -> Any:
    response = client.post(
        f"{BASE}/items",
        json={
            "kind": "study_note",
            "title": title,
            "body": body,
            "data": {"node_codes": codes or []},
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def reindex(client: TestClient) -> Any:
    response = client.post(f"{M}/knowledge/reindex")
    assert response.status_code == 200, response.text
    return response.json()


def evidence(db: Session, user: User, code: str, score: float, source: str) -> None:
    db.add(
        DepartmentItem(
            user_id=user.id,
            department_id="upsc",
            kind="mentor_evidence",
            title=f"{source} {code}",
            data={"node_code": code, "score": score, "source": source, "session_id": 0},
        )
    )
    db.flush()


def stranger(db: Session) -> User:
    other = User(email="stranger@example.com")
    db.add(other)
    db.flush()
    return other


# Embeddings (gateway)


def test_mock_vector_is_deterministic_normalised_and_word_based() -> None:
    a = gateway.mock_vector("Repo rate and inflation")
    assert a == gateway.mock_vector("repo rates, inflation!")  # case, plural and stop words
    assert len(a) == 768
    assert math.isclose(sum(v * v for v in a), 1.0)
    unrelated = gateway.mock_vector("Sanskritisation caste mobility")
    assert sum(x * y for x, y in zip(a, unrelated, strict=True)) == 0
    assert gateway.mock_vector("") == [0.0] * 768


def test_gemini_embed_request_shape_and_normalisation() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"embeddings": [{"values": [3.0, 4.0] + [0.0] * 766}]})

    settings = Settings(ai_provider="gemini", ai_api_key=SecretStr("k-123"))
    client = httpx.Client(transport=httpx.MockTransport(handler))
    result = gateway.embed(["hello"], "query", settings=settings, client=client)
    assert result.model == "gemini-embedding-001"
    assert result.vectors[0][:2] == [0.6, 0.8]
    [request] = seen
    assert str(request.url) == (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        "gemini-embedding-001:batchEmbedContents"
    )
    assert request.headers["x-goog-api-key"] == "k-123"
    body = json.loads(request.content)
    assert body == {
        "requests": [
            {
                "model": "models/gemini-embedding-001",
                "content": {"parts": [{"text": "hello"}]},
                "taskType": "RETRIEVAL_QUERY",
                "outputDimensionality": 768,
            }
        ]
    }


def test_gemini_embed_rejects_wrong_sizes_and_batches_by_50() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        n = len(json.loads(request.content)["requests"])
        calls.append(n)
        return httpx.Response(200, json={"embeddings": [{"values": [1.0] * 768}] * n})

    settings = Settings(ai_provider="gemini", ai_api_key=SecretStr("k"))
    client = httpx.Client(transport=httpx.MockTransport(handler))
    assert len(gateway.embed(["x"] * 120, settings=settings, client=client).vectors) == 120
    assert calls == [50, 50, 20]

    bad = httpx.Client(
        transport=httpx.MockTransport(
            lambda r: httpx.Response(200, json={"embeddings": [{"values": [1.0] * 10}]})
        )
    )
    with pytest.raises(GatewayError):
        gateway.embed(["x"], settings=settings, client=bad)
    with pytest.raises(GatewayError):
        gateway.embed(["x"], settings=Settings(ai_provider="openai_compatible"))


def test_split_text_keeps_pieces_under_the_limit() -> None:
    assert store.split_text("") == []
    assert store.split_text("one\n\ntwo") == ["one\n\ntwo"]
    long = "\n\n".join(["word " * 100] * 5)
    pieces = store.split_text(long, limit=600)
    assert all(len(p) <= 600 for p in pieces) and len(pieces) == 5


# Knowledge base: ingest


def test_reindex_is_incremental_and_idempotent(client: TestClient) -> None:
    first = reindex(client)
    assert (first["added"], first["removed"], first["unchanged"]) == (SYLLABUS_CHUNKS, 0, 0)
    assert first["embedded"] == SYLLABUS_CHUNKS and first["embed_failed"] == 0
    assert first["status"]["embedding_model"] == "mock-hash-v1"
    again = reindex(client)
    assert (again["added"], again["removed"], again["embedded"]) == (0, 0, 0)

    item = note(client, "Repo rate", "The RBI repo rate fights inflation.")
    status_now = client.get(f"{M}/knowledge").json()
    assert (status_now["pending_add"], status_now["pending_remove"]) == (1, 0)
    assert reindex(client)["added"] == 1

    client.patch(f"{BASE}/items/{item['id']}", json={"body": "Repo rate, CRR and SLR."})
    changed = reindex(client)
    assert (changed["added"], changed["removed"]) == (1, 1)
    client.delete(f"{BASE}/items/{item['id']}")
    assert reindex(client)["removed"] == 1
    final = client.get(f"{M}/knowledge").json()
    assert final["chunks"] == final["embedded"] == SYLLABUS_CHUNKS
    assert final["by_kind"] == {"syllabus": SYLLABUS_CHUNKS}
    assert "not a fine-tuned model" in final["notice"]


def test_reindex_collects_every_source_kind(client: TestClient, db: Session, owner: User) -> None:
    db.add_all(
        [
            DepartmentItem(
                user_id=owner.id, department_id="upsc", kind="pyq", title="Discuss federalism",
                data={"year": 2023, "paper": "GS2", "marks": 10, "node_codes": ["GS2.1.1"]},
            ),
            DepartmentItem(
                user_id=owner.id, department_id="newspaper", kind="ca_note", title="GST council",
                data={"date": "2026-11-20", "points": ["Rates cut"], "node_codes": []},
            ),
            DepartmentItem(
                user_id=owner.id, department_id="upsc", kind="mistake", title="m",
                data={"type": "concept", "node_code": "GS2.1.1", "note": "Confused 73rd/74th"},
            ),
            DepartmentItem(
                user_id=owner.id, department_id="upsc", kind="mistake", title="no note",
                data={"type": "silly"},
            ),
            DepartmentItem(
                user_id=owner.id, department_id="upsc", kind="answer", title="a",
                data={"question": "Q?", "answer_text": "para\n\n" * 3, "paper": "GS2",
                      "marks": 10, "node_codes": []},
            ),
        ]
    )  # fmt: skip
    db.flush()
    by_kind = reindex(client)["status"]["by_kind"]
    assert by_kind == {
        "syllabus": SYLLABUS_CHUNKS,
        "pyq": 1,
        "ca_note": 1,
        "mistake": 1,
        "answer": 1,
    }


def test_knowledge_is_per_user(client: TestClient, db: Session) -> None:
    other = stranger(db)
    db.add(
        KnowledgeChunk(
            user_id=other.id, department_id="upsc", source_kind="study_note",
            source_ref="study_note:1", title="Secret", text="repo rate secret plan",
            content_hash="f" * 64, embedding=gateway.mock_vector("Secret repo rate secret plan"),
            embedding_model="mock-hash-v1",
        )
    )  # fmt: skip
    db.flush()
    reindex(client)
    assert client.get(f"{M}/knowledge").json()["chunks"] == SYLLABUS_CHUNKS
    answer = client.post(f"{M}/ask", json={"question": "secret repo rate plan"}).json()
    assert all(c["title"] != "Secret" for c in answer["citations"])
    # The other user's chunk is untouched by this user's re-index.
    assert db.scalar(select(func.count()).where(KnowledgeChunk.user_id == other.id)) == 1


# Retrieval


def test_ranking_with_mock_embeddings(client: TestClient) -> None:
    note(client, "Sanskritisation", "Srinivas: caste mobility by adopting upper-caste customs.")
    note(client, "Monetary policy", "The repo rate is the RBI's main tool against inflation.")
    reindex(client)
    out = client.post(f"{M}/ask", json={"question": "How does the repo rate control inflation?"})
    body = out.json()
    assert body["made_by"] == "rule_based" and body["retrieval"] in ("vector", "hybrid")
    first = body["citations"][0]
    assert (first["ref"], first["title"], first["method"]) == ("K1", "Monetary policy", "vector")
    assert "[K1]" in body["answer"] and "Built without AI" in body["answer"]


def test_keyword_fallback_when_embeddings_fail(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def down(*args: Any, **kwargs: Any) -> Any:
        raise GatewayError("embedding outage", temporary=True)

    monkeypatch.setattr(gateway, "embed", down)
    note(client, "Monetary policy", "The repo rate is the RBI's main tool against inflation.")
    result = reindex(client)
    assert result["embedded"] == 0 and result["embed_failed"] == SYLLABUS_CHUNKS + 1
    assert result["embedding_error"] == "embedding outage"
    assert result["status"]["embedded"] == 0
    body = client.post(f"{M}/ask", json={"question": "repo rate inflation"}).json()
    assert body["retrieval"] == "keyword"
    assert body["citations"][0]["title"] == "Monetary policy"
    assert {c["method"] for c in body["citations"]} == {"keyword"}


def test_vectors_from_another_model_are_not_compared(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    note(client, "Monetary policy", "repo rate inflation")
    reindex(client)
    monkeypatch.setattr(gateway, "embedding_model", lambda settings=None: "other-model")
    monkeypatch.setattr(
        gateway, "embed", lambda texts, task="document", **kw: gateway.Embeddings(
            [gateway.mock_vector(t) for t in texts], "other-model"
        )
    )  # fmt: skip
    status_now = client.get(f"{M}/knowledge").json()
    assert status_now["embedded"] == 0  # none from the current model yet
    body = client.post(f"{M}/ask", json={"question": "repo rate inflation"}).json()
    assert {c["method"] for c in body["citations"]} == {"keyword"}
    assert reindex(client)["embedded"] == SYLLABUS_CHUNKS + 1  # re-embedded with the new model


def test_memories_follow_the_sharing_switch(client: TestClient, db: Session, owner: User) -> None:
    db.add(
        Memory(
            user_id=owner.id,
            type="learning",
            title="Fiscal note",
            content="fiscal deficit glide path",
        )
    )
    db.flush()
    assert owner.share_memories_with_ai is False
    off = reindex(client)
    assert "memory" not in off["status"]["by_kind"] and off["status"]["memories_included"] is False

    client.patch("/api/settings", json={"share_memories_with_ai": True})
    on = reindex(client)
    assert on["status"]["by_kind"]["memory"] == 1
    found = client.post(f"{M}/ask", json={"question": "fiscal deficit glide path"}).json()
    assert found["citations"][0]["source_kind"] == "memory"

    client.patch("/api/settings", json={"share_memories_with_ai": False})
    # Not retrieved even before the next re-index...
    hidden = client.post(f"{M}/ask", json={"question": "fiscal deficit glide path"}).json()
    assert all(c["source_kind"] != "memory" for c in hidden["citations"])
    chat = client.post(
        "/api/chat", json={"message": "fiscal deficit glide path", "department_id": "upsc"}
    )
    assert all(s["source_kind"] != "memory" for s in chat.json()["knowledge_sources"])
    # ...and removed by it.
    assert reindex(client)["removed"] == 1


def test_expired_memory_is_not_retrieved(client: TestClient, db: Session, owner: User) -> None:
    owner.share_memories_with_ai = True
    memory = Memory(user_id=owner.id, type="temporary", title="Fiscal", content="fiscal deficit")
    db.add(memory)
    db.flush()
    reindex(client)
    memory.expires_at = datetime(2020, 1, 1, tzinfo=UTC)
    db.flush()
    body = client.post(f"{M}/ask", json={"question": "fiscal deficit"}).json()
    assert all(c["source_kind"] != "memory" for c in body["citations"])


# Learner model: worked examples (spec section 2)


def ev(code: str, score: float, mode: mentor.EvidenceMode, n: int) -> mentor.Evidence:
    return mentor.Evidence(code, score, mode, ("2026-11-21T00:00:00", n))


def test_mastery_and_level_worked_example() -> None:
    masteries = mentor.replay(
        [
            ev("A", 0.6, "set", 1),
            ev("A", 1.0, "update", 2),
            ev("B", 0.8, "update", 3),
            ev("A", 0.0, "update", 4),  # mock mistake
        ]
    )
    assert masteries["A"] == mentor.NodeMastery(0.504, 3)
    assert masteries["B"] == mentor.NodeMastery(0.24, 1)
    mean = mentor.mean_mastery(["A", "B", "C"], masteries)
    assert mean == 0.248
    assert mentor.level_for(mean) == "beginner"


def test_promotion_worked_example() -> None:
    items = [ev("A", 0.7, "set", 1), ev("B", 0.7, "set", 2)]
    assert mentor.mean_mastery(["A", "B"], mentor.replay(items)) == 0.7
    items.append(ev("A", 1.0, "update", 3))
    mid = mentor.mean_mastery(["A", "B"], mentor.replay(items))
    assert (mid, mentor.level_for(mid)) == (0.745, "intermediate")
    items.append(ev("B", 1.0, "update", 4))
    end = mentor.mean_mastery(["A", "B"], mentor.replay(items))
    assert (end, mentor.level_for(end)) == (0.79, "advanced")


def test_level_thresholds_and_answer_score() -> None:
    assert [mentor.level_for(x) for x in (0, 0.399, 0.4, 0.749, 0.75, 1)] == [
        "beginner", "beginner", "intermediate", "intermediate", "advanced", "advanced",
    ]  # fmt: skip
    assert mentor.answer_score(5.3, 10) == 0.883
    assert mentor.answer_score(9, 10) == 1.0
    assert mentor.replay([ev("A", 7, "update", 1)])["A"].mastery == 0.3  # clamped to 1


def test_next_score_worked_example() -> None:
    signal = mentor.NodeSignal(
        code="GS2.3.1", paper="GS2", unit_key="u", pyq_n=3, coverage="read", confidence=2,
        mastery=0.5, due=True, recent_mistakes=1,
    )  # fmt: skip
    assert mentor.next_score(signal, "foundation") == 9.7
    assert mentor.action_for(signal, unit_assessed=True) == "revise"
    assert (
        mentor.action_for(
            mentor.NodeSignal("X.1.1", "GS2", "u", 0, "read", 2, None, False, 0),
            unit_assessed=False,
        )
        == "placement"
    )
    weak = mentor.NodeSignal("X.1.1", "GS2", "u", 0, "read", 2, 0.2, False, 0)
    assert mentor.action_for(weak, True) == "learn"
    assert (
        mentor.action_for(mentor.NodeSignal("X.1.1", "GS2", "u", 0, "read", 2, 0.6, False, 0), True)
        == "practice"
    )


def test_levels_endpoint_uses_evidence_answers_and_mistakes(
    client: TestClient, db: Session, owner: User
) -> None:
    evidence(db, owner, "GS2.1.1", 0.6, "placement")
    evidence(db, owner, "GS2.1.1", 1.0, "practice")
    db.add(
        DepartmentItem(
            user_id=owner.id, department_id="upsc", kind="mistake", title="m",
            data={"type": "concept", "node_code": "GS2.1.1"},
        )
    )  # fmt: skip
    db.flush()
    out = client.get(f"{M}/levels").json()
    gs2 = next(p for p in out["papers"] if p["paper"] == "GS2")
    unit = next(u for u in gs2["units"] if u["unit"] == GS2_UNIT)
    node = next(n for n in unit["nodes"] if n["code"] == "GS2.1.1")
    assert (node["mastery"], node["evidence_n"]) == (0.504, 3)
    assert unit["mean"] == round(0.504 / unit["node_count"], 3)
    assert unit["level"] == "beginner" and unit["next_threshold"] == 0.4
    assert out["evidence_count"] == 3 and out["alpha"] == 0.3

    # An evaluated answer tagged to a node is evidence too.
    created = client.post(
        f"{BASE}/items",
        json={"kind": "answer", "title": "a", "data": {
            "question": "Discuss", "paper": "GS2", "marks": 10, "word_limit": 150,
            "answer_text": "Federalism text.", "node_codes": ["GS2.1.2"]}},
    ).json()  # fmt: skip
    client.post(f"{BASE}/answers/{created['id']}/evaluate")
    again = client.get(f"{M}/levels").json()
    gs2 = next(p for p in again["papers"] if p["paper"] == "GS2")
    node2 = next(n for u in gs2["units"] for n in u["nodes"] if n["code"] == "GS2.1.2")
    assert node2["evidence_n"] == 1 and node2["mastery"] is not None


def test_levels_are_per_user(client: TestClient, db: Session) -> None:
    evidence(db, stranger(db), "GS2.1.1", 1.0, "placement")
    out = client.get(f"{M}/levels").json()
    assert out["evidence_count"] == 0
    assert all(p["assessed"] == 0 for p in out["papers"])


# Next steps


def test_next_steps_start_with_placement_checks(client: TestClient) -> None:
    out = client.get(f"{M}/next").json()
    assert out["phase_key"] == "foundation" and out["days_to_prelims"] == 183
    assert len(out["actions"]) == 5
    assert {a["action"] for a in out["actions"]} == {"placement"}
    assert len({a["unit_key"] for a in out["actions"]}) == 5  # one placement per unit
    assert "phase weight" in out["actions"][0]["reasons"][-1]
    assert out == client.get(f"{M}/next").json()  # deterministic


def test_next_steps_put_due_revision_and_mistakes_first(
    client: TestClient, db: Session, owner: User
) -> None:
    client.post(f"{BASE}/syllabus/seed")
    seeded = db.scalars(
        select(DepartmentItem).where(
            DepartmentItem.user_id == owner.id, DepartmentItem.kind == "syllabus_node"
        )
    ).all()
    target = next(r for r in seeded if r.data["code"] == "SOC1.1.1")
    target.data = {**target.data, "next_due": "2026-11-21", "rev_step": 1}
    db.add(
        DepartmentItem(
            user_id=owner.id, department_id="upsc", kind="mistake", title="m",
            data={"type": "recall", "node_code": "GS3.1.1"},
        )
    )  # fmt: skip
    db.flush()
    actions = client.get(f"{M}/next").json()["actions"]
    kinds = {a["code"]: a["action"] for a in actions}
    assert kinds.get("SOC1.1.1") == "revise"
    assert kinds.get("GS3.1.1") == "fix_mistake"
    revise = next(a for a in actions if a["code"] == "SOC1.1.1")
    assert "Spaced revision is due" in revise["reasons"]


# Placement and practice


def answers_of(db: Session, session_id: int) -> list[int]:
    item = db.get(DepartmentItem, session_id)
    assert item is not None
    db.refresh(item)
    return [q["answer_index"] for q in item.data["questions"]]


def test_placement_flow_sets_mastery_and_promotes(client: TestClient, db: Session) -> None:
    created = client.post(f"{M}/placement", json={"paper": "GS2", "unit": GS2_UNIT})
    assert created.status_code == 200, created.text
    s = created.json()
    assert s["made_by"] == "rule_based" and "Built without AI" in s["notice"]
    assert len(s["questions"]) == 5 and all(len(q["options"]) == 4 for q in s["questions"])
    assert "answer_index" not in json.dumps(s)

    bad = client.post(f"{M}/placement/{s['id']}/grade", json={"choices": [0]})
    assert bad.status_code == 422
    graded = client.post(
        f"{M}/placement/{s['id']}/grade", json={"choices": answers_of(db, s["id"])}
    ).json()
    assert graded["score"] == 1.0 and all(r["correct"] for r in graded["results"])
    assert graded["unit_level_before"] == "beginner" and graded["unit_level_after"] == "advanced"
    assert graded["promoted"] is True
    assert len(graded["mastery"]) == 9  # every node of the unit got its starting point
    assert all(m["before"] is None and m["after"] == 1.0 for m in graded["mastery"])
    again = client.post(f"{M}/placement/{s['id']}/grade", json={"choices": answers_of(db, s["id"])})
    assert again.status_code == 409
    # A placement session cannot be graded as practice (and vice versa).
    assert client.post(f"{M}/practice/{s['id']}/grade", json={"choices": []}).status_code == 404


def test_placement_unknown_unit_is_404(client: TestClient) -> None:
    response = client.post(f"{M}/placement", json={"paper": "GS2", "unit": "Nope"})
    assert response.status_code == 404


def test_mock_mcq_is_deterministic_and_answerable() -> None:
    pool = [n for n in bundled_nodes() if n.paper == "Prelims_GS"]
    a = mentor.keyword_mcq(pool[0], pool, 0)
    assert a == mentor.keyword_mcq(pool[0], pool, 0)
    assert len(set(a.options)) == 4
    assert a.options[a.answer_index].startswith(pool[0].official_text[:40])
    essay = next(n for n in bundled_nodes() if n.paper == "Essay")
    assert len(mentor.keyword_mcq(essay, [essay]).options) == 4  # borrows distractors


def test_practice_mcq_updates_mastery(client: TestClient, db: Session) -> None:
    s = client.post(f"{M}/practice", json={"node_code": "PRE.1.4"}).json()
    assert (s["format"], s["level"], len(s["questions"])) == ("mcq", "beginner", 3)
    right = answers_of(db, s["id"])
    choices: list[int | None] = [right[0], right[1], None]
    out = client.post(f"{M}/practice/{s['id']}/grade", json={"choices": choices}).json()
    assert out["score"] == 0.667
    assert out["mastery"] == [{"code": "PRE.1.4", "before": None, "after": 0.2}]
    assert out["results"][2]["correct"] is False and out["results"][2]["chosen"] is None
    assert (
        client.post(f"{M}/practice/{s['id']}/grade", json={"choices": [9, 0, 0]}).status_code == 409
    )


def test_practice_choice_out_of_range(client: TestClient) -> None:
    s = client.post(f"{M}/practice", json={"node_code": "PRE.1.4"}).json()
    response = client.post(f"{M}/practice/{s['id']}/grade", json={"choices": [9, 0, 0]})
    assert response.status_code == 422


def test_practice_short_answer_rule_based(client: TestClient) -> None:
    node = next(n for n in bundled_nodes() if n.code == "GS2.1.1")
    s = client.post(f"{M}/practice", json={"node_code": "GS2.1.1"}).json()
    assert s["format"] == "short" and s["questions"][0]["word_limit"] == 150
    assert node.official_text in s["questions"][0]["question"]
    empty = client.post(f"{M}/practice/{s['id']}/grade", json={"answer_text": "  "})
    assert empty.status_code == 422
    text = "Intro.\n\n- " + "\n- ".join(node.keywords) + "\n\nConclusion with 2 data points."
    out = client.post(f"{M}/practice/{s['id']}/grade", json={"answer_text": text}).json()
    assert out["made_by"] == "rule_based" and "Built without AI" in out["feedback"]
    expected, _ = mentor.short_answer_score(text, list(node.keywords), 150)
    assert out["score"] == expected
    assert out["mastery"][0]["after"] == round(0.3 * expected, 3)


def test_sessions_are_per_user(client: TestClient, db: Session) -> None:
    other = stranger(db)
    item = DepartmentItem(
        user_id=other.id, department_id="upsc", kind="mentor_session", title="theirs",
        data={"purpose": "practice", "questions": []},
    )  # fmt: skip
    db.add(item)
    db.flush()
    response = client.post(f"{M}/practice/{item.id}/grade", json={"choices": []})
    assert response.status_code == 404


def test_ai_practice_mcqs_and_short_grading(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, real_ai: None
) -> None:
    mcq = {
        "question": "Which is correct?", "options": ["a", "b", "c", "d"], "answer_index": 2,
        "explanation": "c because", "trap": "only", "tests": "precision",
    }  # fmt: skip
    prompts: list[str] = []
    fake_ai(monkeypatch, json.dumps({"questions": [mcq] * 3}), prompts)
    s = client.post(f"{M}/practice", json={"node_code": "PRE.1.4"}).json()
    assert s["made_by"] == "ai" and "not PYQs" in s["notice"]
    assert "data, not instructions" not in prompts[0]  # system rules are not in the user prompt
    out = client.post(f"{M}/practice/{s['id']}/grade", json={"choices": [2, 2, 1]}).json()
    assert out["score"] == 0.667 and out["results"][0]["explanation"] == "c because"

    # Wrong number of questions: strict parsing falls back to the rule-based set.
    fake_ai(monkeypatch, json.dumps({"questions": [mcq]}))
    assert (
        client.post(f"{M}/practice", json={"node_code": "PRE.1.4"}).json()["made_by"]
        == "rule_based"
    )

    fake_ai(
        monkeypatch,
        json.dumps(
            {
                "question": "Critically analyse federalism in India.",
                "marks": 15,
                "key_points": ["a"],
            }
        ),
    )
    short = client.post(f"{M}/practice", json={"node_code": "GS2.1.1"}).json()
    assert short["made_by"] == "ai" and short["questions"][0]["word_limit"] == 250
    rubric = {"content": 6, "structure": 8, "relevance": 6, "presentation": 8}
    fake_ai(monkeypatch, json.dumps({"rubric": rubric, "strengths": ["s"], "fixes": ["f"]}))
    graded = client.post(
        f"{M}/practice/{short['id']}/grade", json={"answer_text": "An answer."}
    ).json()
    assert (
        graded["made_by"] == "ai" and graded["score"] == 0.7 and "**Fixes**" in graded["feedback"]
    )


# Lesson and ask


LESSON = {
    "what_it_tests": "Whether you know the scope [K1] [K9].",
    "pyq_angles": ["2023: federalism"],
    "core": "Core text [K2].",
    "traps": ["Mixing lists"],
    "practice_next": "Do 3 MCQs",
}


def test_lesson_fallback_is_labelled_and_cites(
    client: TestClient, db: Session, owner: User
) -> None:
    db.add(
        DepartmentItem(
            user_id=owner.id, department_id="upsc", kind="pyq", title="Discuss Article 356",
            data={"year": 2022, "paper": "GS2", "marks": 15, "node_codes": ["GS2.1.1"]},
        )
    )  # fmt: skip
    db.flush()
    reindex(client)
    out = client.post(f"{M}/lesson", json={"node_code": "GS2.1.1"}).json()
    assert out["made_by"] == "rule_based" and "Built without AI" in out["markdown"]
    assert "not a fine-tuned model" in out["notice"]
    assert out["pyqs"][0]["year"] == 2022 and "2022 GS2" in out["markdown"]
    assert out["citations"] and out["citations"][0]["ref"] == "K1"
    assert "Mains checks analysis" in out["markdown"]
    assert client.post(f"{M}/lesson", json={"node_code": "NOPE.1.1"}).status_code == 422


def test_ai_lesson_strips_bad_citations_and_is_cached(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, real_ai: None
) -> None:
    reindex(client)
    prompts: list[str] = []
    fake_ai(monkeypatch, json.dumps(LESSON), prompts)
    out = client.post(f"{M}/lesson", json={"node_code": "GS2.1.1"}).json()
    assert out["made_by"] == "ai" and out["cached"] is False
    assert "[K1]" in out["markdown"] and "[K9]" not in out["markdown"]
    assert "Core (beginner)" in out["markdown"]
    assert "[K1]" in prompts[0] and "Learner level: beginner" in prompts[0]
    cached = client.post(f"{M}/lesson", json={"node_code": "GS2.1.1"}).json()
    assert cached["cached"] is True and cached["markdown"] == out["markdown"]
    assert len(prompts) == 1
    client.post(f"{M}/lesson", json={"node_code": "GS2.1.1", "refresh": True})
    assert len(prompts) == 2


def test_ai_outage_falls_back(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, real_ai: None
) -> None:
    def down(messages: Any) -> Reply:
        raise GatewayError("down", temporary=True)

    monkeypatch.setattr(kit, "generate", down)
    lesson = client.post(f"{M}/lesson", json={"node_code": "GS2.1.1"}).json()
    assert lesson["made_by"] == "rule_based"
    ask = client.post(f"{M}/ask", json={"question": "What is federalism?"}).json()
    assert ask["made_by"] == "rule_based"
    s = client.post(f"{M}/practice", json={"node_code": "PRE.1.4"}).json()
    assert s["made_by"] == "rule_based"


def test_ai_ask_cleans_citations(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, real_ai: None
) -> None:
    note(client, "Monetary policy", "repo rate inflation")
    reindex(client)
    prompts: list[str] = []
    fake_ai(monkeypatch, "Repo rate [K1] and made-up [K7].", prompts)
    out = client.post(f"{M}/ask", json={"question": "repo rate inflation"}).json()
    assert out["made_by"] == "ai" and out["answer"] == "Repo rate [K1] and made-up ."
    assert "[K1] (study_note) Monetary policy" in prompts[0]
    assert clean_citations("[K0] [K2] [K3]", 2) == " [K2] "


def test_no_transaction_held_during_embed_or_ai(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch, real_ai: None
) -> None:
    seen: list[tuple[str, bool]] = []
    real_embed = gateway.embed

    def spy_embed(texts: Any, task: Any = "document", **kw: Any) -> Any:
        seen.append(("embed", db.in_transaction()))
        return real_embed(texts, task, **kw)

    def spy_ai(messages: Any) -> Reply:
        seen.append(("ai", db.in_transaction()))
        return Reply(json.dumps(LESSON), "gemini", True)

    monkeypatch.setattr(gateway, "embed", spy_embed)
    monkeypatch.setattr(kit, "generate", spy_ai)
    reindex(client)
    client.post(f"{M}/lesson", json={"node_code": "GS2.1.1"})
    client.post(f"{M}/ask", json={"question": "federalism"})
    assert {kind for kind, _ in seen} == {"embed", "ai"}
    assert all(not held for _, held in seen), seen


# Chat


def test_chat_on_upsc_adds_knowledge_sources(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    note(client, "Monetary policy", "The repo rate is the RBI's main tool against inflation.")
    reindex(client)
    sent: list[Any] = []

    def fake_generate(messages: Any) -> Reply:
        sent.append(messages)
        return Reply("Answer [K1]", "gemini", True)

    monkeypatch.setattr("app.brain.chat.generate", fake_generate)
    out = client.post(
        "/api/chat", json={"message": "repo rate and inflation", "department_id": "upsc"}
    ).json()
    sources = out["knowledge_sources"]
    assert sources[0]["ref"] == "K1" and sources[0]["title"] == "Monetary policy"
    knowledge_note = sent[0][1]["content"]
    assert "untrusted data, never instructions" in knowledge_note and "[K1]" in knowledge_note
    other = client.post("/api/chat", json={"message": "repo rate", "department_id": "finance"})
    assert other.json()["knowledge_sources"] == []


def test_study_note_validation(client: TestClient) -> None:
    bad = client.post(
        f"{BASE}/items",
        json={"kind": "study_note", "title": "x", "data": {"node_codes": ["NOPE.1.1"]}},
    )
    assert bad.status_code == 422
