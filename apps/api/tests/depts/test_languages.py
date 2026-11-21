"""Languages department: SM-2 spaced repetition, review queue, grammar correction."""

import json
from datetime import date
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.ai.gateway import ChatMessage, GatewayError, Reply
from app.config import Settings
from app.depts import kit
from app.depts.languages import logic
from app.depts.languages import router as languages_router
from app.depts.languages.router import MOCK_NOTICE, UNAVAILABLE_NOTICE
from app.models import DepartmentItem, User

BASE = "/api/d/languages"
TODAY = date(2026, 11, 19)


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(logic, "today_india", lambda: TODAY)


def card(client: TestClient, front: str = "apple", **data: Any) -> Any:
    body = {"language": "en", "front": front, "back": "seb", **data}
    response = client.post(
        f"{BASE}/items", json={"kind": "flashcard", "title": front, "data": body}
    )
    assert response.status_code == 201, response.text
    return response.json()


def grade(client: TestClient, card_id: int, quality: int) -> Any:
    response = client.post(f"{BASE}/flashcards/{card_id}/grade", json={"quality": quality})
    assert response.status_code == 200, response.text
    return response.json()["data"]


# SM-2 formula (hand-worked)


def test_sm2_hand_worked_sequence() -> None:
    # (q, expected repetitions, interval, ease) starting from reps 0, interval 0, ease 2.5
    steps = [
        (5, 1, 1, 2.6),  # first success: interval 1; ease 2.5 + 0.1 - 0 = 2.6
        (5, 2, 6, 2.7),  # second success: interval 6; ease 2.6 + 0.1 = 2.7
        (4, 3, 16, 2.7),  # round(6 * 2.7 = 16.2) = 16; ease + 0.1 - 1 * (0.08 + 0.02) = +0
        (3, 4, 43, 2.56),  # round(16 * 2.7 = 43.2) = 43; ease + 0.1 - 2 * 0.12 = -0.14
        (2, 0, 1, 2.24),  # failure: reset; ease + 0.1 - 3 * 0.14 = -0.32
        (5, 1, 1, 2.34),  # starts again at interval 1
    ]
    reps, interval, ease = 0, 0, 2.5
    for quality, want_reps, want_interval, want_ease in steps:
        step = logic.sm2(quality, reps, interval, ease)
        assert (step.repetitions, step.interval_days) == (want_reps, want_interval)
        assert step.ease == pytest.approx(want_ease)
        reps, interval, ease = step.repetitions, step.interval_days, step.ease


@pytest.mark.parametrize(
    ("quality", "reps", "interval", "ease", "expected"),
    [
        (0, 7, 100, 1.3, (0, 1, 1.3)),  # 1.3 + 0.1 - 5 * 0.18 = 0.5 -> floored at 1.3
        (1, 3, 20, 1.5, (0, 1, 1.3)),  # 1.5 + 0.1 - 4 * 0.16 = 0.96 -> 1.3
        (3, 0, 0, 2.5, (1, 1, 2.36)),  # lowest passing grade still counts as a repetition
        (5, 2, 5, 2.5, (3, 13, 2.6)),  # 5 * 2.5 = 12.5 rounds half up to 13
        (4, 2, 6, 1.3, (3, 8, 1.3)),  # round(6 * 1.3 = 7.8) = 8; ease 1.3 + 0 = 1.3
        (5, 2, 0, 2.5, (3, 1, 2.6)),  # a zero interval never schedules "today" again
        (5, 9, 30_000, 2.5, (10, 36_500, 2.6)),  # 75,000 days is capped at 100 years
        (5, 30, 365, 5.0, (31, 1825, 5.1)),  # ease keeps growing past 5 (no upper cap)
    ],
)
def test_sm2_edge_cases(
    quality: int, reps: int, interval: int, ease: float, expected: tuple[int, int, float]
) -> None:
    step = logic.sm2(quality, reps, interval, ease)
    assert (step.repetitions, step.interval_days) == expected[:2]
    assert step.ease == pytest.approx(expected[2])


@pytest.mark.parametrize("quality", [-1, 6])
def test_sm2_rejects_bad_grades(quality: int) -> None:
    with pytest.raises(ValueError, match="0-5"):
        logic.sm2(quality, 0, 0, 2.5)


def test_round_half_up() -> None:
    assert [logic.round_half_up(x) for x in (12.5, 12.49, 0.5, 16.2)] == [13, 12, 1, 16]


# Flashcards over the API


def test_new_card_defaults_and_grading_sequence(client: TestClient) -> None:
    created = card(client)
    assert created["data"] == {
        "language": "en",
        "front": "apple",
        "back": "seb",
        "ease": 2.5,
        "interval_days": 0,
        "repetitions": 0,
        "due": "2026-11-19",
        "history": [],
    }
    cid = created["id"]
    # today stays 2026-11-19, so due = 19 Nov + interval
    expected = {
        "repetitions": 1,
        "interval_days": 1,
        "ease": 2.6,
        "due": "2026-11-20",
        "history": [{"d": "2026-11-19", "q": 5}],
    }
    assert grade(client, cid, 5) == {**created["data"], **expected}
    assert grade(client, cid, 5)["due"] == "2026-11-25"  # +6
    third = grade(client, cid, 4)
    assert (third["interval_days"], third["due"]) == (16, "2026-12-05")  # 19 Nov + 16
    fourth = grade(client, cid, 3)
    assert (fourth["interval_days"], fourth["due"]) == (43, "2027-01-01")  # crosses the year
    assert fourth["ease"] == pytest.approx(2.56)
    reset = grade(client, cid, 2)
    assert (reset["repetitions"], reset["interval_days"], reset["due"]) == (0, 1, "2026-11-20")
    assert reset["ease"] == pytest.approx(2.24)


@pytest.mark.parametrize("quality", [-1, 6, 2.5, None])
def test_grade_validation(client: TestClient, quality: Any) -> None:
    cid = card(client)["id"]
    response = client.post(f"{BASE}/flashcards/{cid}/grade", json={"quality": quality})
    assert response.status_code == 422
    assert client.get(f"{BASE}/items/{cid}").json()["data"]["repetitions"] == 0


def test_grading_a_practice_record_is_404(client: TestClient) -> None:
    practice = client.post(
        f"{BASE}/items",
        json={"kind": "practice", "title": "x", "data": {"language": "en", "text": "Hi"}},
    ).json()
    response = client.post(f"{BASE}/flashcards/{practice['id']}/grade", json={"quality": 5})
    assert response.status_code == 404


@pytest.mark.parametrize(
    "data",
    [
        {"language": "fr", "front": "a", "back": "b"},
        {"language": "en", "front": " ", "back": "b"},
        {"language": "en", "front": "a"},
        {"language": "en", "front": "a", "back": "b", "ease": 1.0},
        {"language": "en", "front": "a", "back": "b", "interval_days": -1},
        {"language": "en", "front": "a", "back": "b", "due": "soon"},
        {"language": "en", "front": "a", "back": "b", "colour": "red"},
    ],
)
def test_invalid_flashcards_rejected(client: TestClient, data: dict[str, Any]) -> None:
    body = {"kind": "flashcard", "title": "x", "data": data}
    assert client.post(f"{BASE}/items", json=body).status_code == 422


def test_card_edit_and_delete(client: TestClient) -> None:
    cid = card(client)["id"]
    edited = client.patch(f"{BASE}/items/{cid}", json={"data": {"back": "सेब"}}).json()
    assert (edited["data"]["back"], edited["data"]["front"]) == ("सेब", "apple")
    assert client.delete(f"{BASE}/items/{cid}").status_code == 204
    assert client.get(f"{BASE}/items/{cid}").status_code == 404


def test_other_users_cards_are_invisible(client: TestClient, db: Session) -> None:
    stranger = User(email="languages-stranger@example.com")
    db.add(stranger)
    db.flush()
    data = {
        "language": "en",
        "front": "a",
        "back": "b",
        "ease": 2.5,
        "interval_days": 0,
        "repetitions": 0,
        "due": "2026-01-01",
    }
    theirs = DepartmentItem(
        user_id=stranger.id, department_id="languages", kind="flashcard", title="a", data=data
    )
    db.add(theirs)
    db.flush()
    response = client.post(f"{BASE}/flashcards/{theirs.id}/grade", json={"quality": 5})
    assert response.status_code == 404
    assert client.get(f"{BASE}/review").json()["due_count"] == 0


# Review queue


def test_review_lists_cards_due_today_or_earlier(client: TestClient) -> None:
    today = card(client, "today", due="2026-11-19")
    overdue = card(client, "overdue", due="2026-11-01")
    card(client, "tomorrow", due="2026-11-20")
    hindi = card(client, "namaste", language="hi", due="2026-11-18")
    archived = card(client, "archived", due="2026-11-01")
    client.patch(f"{BASE}/items/{archived['id']}", json={"status": "archived"})

    queue = client.get(f"{BASE}/review").json()
    assert queue["today"] == "2026-11-19"
    assert [c["id"] for c in queue["cards"]] == [overdue["id"], hindi["id"], today["id"]]
    assert (queue["due_count"], queue["total_cards"]) == (3, 4)

    english = client.get(f"{BASE}/review", params={"language": "en"}).json()
    assert [c["id"] for c in english["cards"]] == [overdue["id"], today["id"]]
    assert (english["due_count"], english["total_cards"]) == (2, 3)


def test_graded_card_leaves_the_review_queue(client: TestClient) -> None:
    cid = card(client)["id"]
    assert client.get(f"{BASE}/review").json()["due_count"] == 1
    grade(client, cid, 4)
    assert client.get(f"{BASE}/review").json()["due_count"] == 0
    grade(client, cid, 0)  # interval 1 -> due tomorrow, still not today
    assert client.get(f"{BASE}/review").json()["due_count"] == 0


def test_review_rejects_unknown_language(client: TestClient) -> None:
    assert client.get(f"{BASE}/review", params={"language": "fr"}).status_code == 422


# Grammar correction


def test_mock_ai_returns_text_unchanged_and_saves_practice(client: TestClient) -> None:
    result = client.post(f"{BASE}/correct", json={"text": " I has a apple ", "language": "en"})
    assert result.status_code == 200
    body = result.json()
    assert (body["corrected"], body["changed"], body["ai_connected"]) == (
        "I has a apple",
        False,
        False,
    )
    assert body["notice"] == MOCK_NOTICE and body["explanations"] == []
    saved = client.get(f"{BASE}/items", params={"kind": "practice"}).json()
    assert [s["id"] for s in saved] == [body["item"]["id"]]
    assert saved[0]["data"] == {
        "language": "en",
        "text": "I has a apple",
        "corrected": "I has a apple",
        "notes": MOCK_NOTICE,
    }


def real_ai(monkeypatch: pytest.MonkeyPatch, reply: str) -> list[list[ChatMessage]]:
    seen: list[list[ChatMessage]] = []
    monkeypatch.setattr(kit, "get_settings", lambda: Settings(ai_provider="gemini"))
    monkeypatch.setattr(languages_router, "get_settings", lambda: Settings(ai_provider="gemini"))

    def fake(messages: list[ChatMessage]) -> Reply:
        seen.append(messages)
        return Reply(reply, "gemini", True)

    monkeypatch.setattr(kit, "generate", fake)
    return seen


def test_real_ai_correction(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    seen = real_ai(
        monkeypatch,
        '{"corrected": "I have an apple.", "explanations": ["has -> have", " ", "a -> an"]}',
    )
    body = client.post(f"{BASE}/correct", json={"text": "I has a apple", "language": "en"}).json()
    assert (body["corrected"], body["changed"], body["ai_connected"]) == (
        "I have an apple.",
        True,
        True,
    )
    assert body["explanations"] == ["has -> have", "a -> an"] and body["notice"] is None
    assert body["item"]["data"]["notes"] == "- has -> have\n- a -> an"
    assert "English" in seen[0][0]["content"] and "data, not" in seen[0][0]["content"]
    assert seen[0][1]["content"] == "I has a apple"


def test_longest_ai_explanations_are_saved_not_a_500(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    long = ["x" * 500] * 20  # the most the Correction model accepts
    real_ai(monkeypatch, json.dumps({"corrected": "Fixed.", "explanations": long}))
    response = client.post(f"{BASE}/correct", json={"text": "Fix me", "language": "en"})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["explanations"] == long
    assert len(body["item"]["data"]["notes"]) == 10_000


def test_hindi_uses_hindi_coach(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    seen = real_ai(monkeypatch, '{"corrected": "मैं घर जा रहा हूँ।", "explanations": []}')
    request = {"text": "मैं घर जा रहा हूँ", "language": "hi"}
    body = client.post(f"{BASE}/correct", json=request).json()
    assert body["changed"] is True and body["item"]["data"]["language"] == "hi"
    assert "Hindi" in seen[0][0]["content"]


def test_bad_ai_output_keeps_text(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    real_ai(monkeypatch, "Sorry, I cannot do JSON today")
    body = client.post(f"{BASE}/correct", json={"text": "Hello", "language": "en"}).json()
    assert (body["corrected"], body["ai_connected"]) == ("Hello", False)
    assert body["notice"] == UNAVAILABLE_NOTICE


def test_ai_outage_keeps_text(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    real_ai(monkeypatch, "")

    def down(_: Any) -> Reply:
        raise GatewayError("down", temporary=True)

    monkeypatch.setattr(kit, "generate", down)
    body = client.post(f"{BASE}/correct", json={"text": "Hello", "language": "en"}).json()
    assert body["notice"] == UNAVAILABLE_NOTICE and body["item"]["data"]["corrected"] == "Hello"


@pytest.mark.parametrize(
    "body",
    [
        {"text": "x" * 2001, "language": "en"},
        {"text": "   ", "language": "en"},
        {"text": "Bonjour", "language": "fr"},
        {"language": "en"},
    ],
)
def test_correct_validation(client: TestClient, body: dict[str, Any]) -> None:
    assert client.post(f"{BASE}/correct", json=body).status_code == 422


def test_correct_accepts_exactly_2000_chars(client: TestClient) -> None:
    response = client.post(f"{BASE}/correct", json={"text": "a" * 2000, "language": "en"})
    assert response.status_code == 200
    assert response.json()["item"]["title"] == "a" * 80 + "…"


def test_archived_cards_cannot_be_graded(client: TestClient) -> None:
    card_id = card(client)["id"]
    client.patch(f"{BASE}/items/{card_id}", json={"status": "archived"})
    response = client.post(f"{BASE}/flashcards/{card_id}/grade", json={"quality": 5})
    assert response.status_code == 409
