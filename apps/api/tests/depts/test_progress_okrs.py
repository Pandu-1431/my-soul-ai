"""Progress P1-1: OKRs, key-result scoring, weekly scorecard and review (M9b)."""

from datetime import UTC, date, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.ai.gateway import ChatMessage, Reply
from app.config import Settings
from app.depts import kit
from app.depts.progress import logic
from app.depts.progress import router as progress_router
from app.models import Approval, DepartmentItem, User

BASE = "/api/d/progress"
TODAY = date(2026, 11, 20)  # a Friday in 2026-Q4


@pytest.fixture(autouse=True)
def pinned_today(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(logic, "today", lambda: TODAY)


def create(client: TestClient, **body: Any) -> dict[str, Any]:
    response = client.post(f"{BASE}/items", json=body)
    assert response.status_code == 201, response.text
    result: dict[str, Any] = response.json()
    return result


def objective(client: TestClient, title: str = "Crack Mains", quarter: str = "2026-Q4") -> int:
    item = create(client, kind="objective", title=title, data={"quarter": quarter, "area": "upsc"})
    item_id: int = item["id"]
    return item_id


def kr(client: TestClient, objective_id: int, title: str, **data: Any) -> dict[str, Any]:
    return create(
        client, kind="key_result", title=title, data={"objective_id": objective_id, **data}
    )


def stranger(db: Session) -> User:
    user = User(email="okr-stranger@example.com")
    db.add(user)
    db.flush()
    return user


# Formulas (spec worked examples)


def test_q4_elapsed_on_20_november() -> None:
    start, end = logic.quarter_bounds("2026-Q4")
    assert (start, end) == (date(2026, 10, 1), date(2026, 12, 31))
    assert (end - start).days + 1 == 92
    assert logic.quarter_elapsed(start, end, TODAY) == pytest.approx(51 / 92)
    assert round(51 / 92, 3) == 0.554


def test_kr_scores_and_status_examples() -> None:
    e = 51 / 92
    s = logic.kr_score(0, 40, 14)
    assert s == pytest.approx(0.35)
    assert logic.kr_status(s, e) == "at_risk"  # 0.35 < 0.454 but >= 0.304
    assert logic.kr_score(8, 3, 5) == pytest.approx(0.6)  # "down" KR
    assert logic.objective_score([(1, 0.35), (1, 0.6), (2, 1.0)]) == pytest.approx(0.7375)
    assert logic.objective_score([]) is None


@pytest.mark.parametrize(
    ("score", "elapsed", "status"),
    [
        (0.45, 0.55, "on_track"),  # exactly e - 0.10
        (0.449, 0.55, "at_risk"),
        (0.30, 0.55, "at_risk"),  # exactly e - 0.25
        (0.299, 0.55, "off_track"),
        (0.0, 0.0, "on_track"),
    ],
)
def test_status_boundaries(score: float, elapsed: float, status: str) -> None:
    assert logic.kr_status(score, elapsed) == status


def test_kr_score_clamps_and_rejects_equal_target() -> None:
    assert logic.kr_score(0, 10, 15) == 1.0
    assert logic.kr_score(0, 10, -5) == 0.0
    assert logic.kr_score(8, 3, 9) == 0.0  # got worse on a "down" KR
    with pytest.raises(ValueError):
        logic.kr_score(5, 5, 5)


def test_quarter_boundaries_q1_and_leap_years() -> None:
    assert logic.quarter_bounds("2027-Q1") == (date(2027, 1, 1), date(2027, 3, 31))
    assert logic.quarter_bounds("2028-Q1") == (date(2028, 1, 1), date(2028, 3, 31))
    start, end = logic.quarter_bounds("2028-Q1")
    assert (end - start).days + 1 == 91  # leap year: 31 + 29 + 31
    start, end = logic.quarter_bounds("2027-Q1")
    assert (end - start).days + 1 == 90
    assert logic.quarter_elapsed(start, end, date(2027, 1, 1)) == pytest.approx(1 / 90)
    assert logic.quarter_elapsed(start, end, date(2026, 12, 31)) == 0.0  # not started
    assert logic.quarter_elapsed(start, end, date(2027, 4, 2)) == 1.0  # over
    assert logic.quarter_bounds("2026-Q2") == (date(2026, 4, 1), date(2026, 6, 30))
    assert logic.quarter_of(date(2026, 3, 31)) == "2026-Q1"
    assert logic.quarter_of(date(2026, 10, 1)) == "2026-Q4"
    for bad in ("2026-Q5", "2026-Q0", "26-Q1", "2026Q1"):
        with pytest.raises(ValueError):
            logic.quarter_bounds(bad)


def test_habit_rate_and_lowest_ratio() -> None:
    assert logic.habit_rate([(7, 5), (2, 3)]) == pytest.approx((5 + 2) / 8)
    assert logic.habit_rate([]) is None
    assert logic.lowest_ratio_first([("a", 0.9), ("b", 0.1), ("c", 0.5)], 0.5) == ["b", "c", "a"]


# Endpoints


def test_okr_summary_matches_worked_example(client: TestClient) -> None:
    obj = objective(client)
    kr(client, obj, "40 timed answers", metric="answers", baseline=0, target=40, current=14)
    kr(client, obj, "Fillers per 100 words", baseline=8, target=3, current=5, direction="down")
    kr(client, obj, "Finish Laxmikanth", baseline=0, target=1, current=1, weight=2)
    objective(client, "Next year", quarter="2027-Q1")  # other quarters are not shown

    summary = client.get(f"{BASE}/okrs/summary").json()
    assert summary["quarter"] == "2026-Q4"
    assert (summary["start"], summary["end"]) == ("2026-10-01", "2026-12-31")
    assert (summary["days_total"], summary["days_left"]) == (92, 42)
    assert summary["elapsed"] == pytest.approx(0.5543, abs=1e-4)
    [o] = summary["objectives"]
    assert o["score"] == pytest.approx(0.7375)
    assert o["status"] == "on_track"
    assert [k["score"] for k in o["key_results"]] == pytest.approx([0.35, 0.6, 1.0])
    assert [k["status"] for k in o["key_results"]] == ["at_risk", "on_track", "on_track"]
    assert summary["score"] == pytest.approx(0.7375)

    other = client.get(f"{BASE}/okrs/summary", params={"quarter": "2027-Q1"}).json()
    assert [x["score"] for x in other["objectives"]] == [None]
    assert other["elapsed"] == 0.0 and other["days_left"] == 90
    assert client.get(f"{BASE}/okrs/summary", params={"quarter": "2026-Q5"}).status_code == 422


def test_key_result_validation(client: TestClient) -> None:
    obj = objective(client)

    def post(**data: Any) -> int:
        body = {"kind": "key_result", "title": "k", "data": {"objective_id": obj, **data}}
        return client.post(f"{BASE}/items", json=body).status_code

    assert post(baseline=5, target=5, current=0) == 422  # target equals baseline
    assert post(baseline=0, target=10, current=0, direction="down") == 422
    assert post(baseline=10, target=0, current=0) == 422  # "up" needs a higher target
    assert post(baseline=0, target=10, current=0, weight=6) == 422
    assert post(baseline=0, target=10, current=0, confidence=0) == 422
    assert post(baseline=0, target=10, current=0, extra=1) == 422
    assert post(baseline=0, target=10, current=0) == 201
    bad_quarter = {"kind": "objective", "title": "o", "data": {"quarter": "2026-Q5"}}
    assert client.post(f"{BASE}/items", json=bad_quarter).status_code == 422
    bad_area = {"kind": "objective", "title": "o", "data": {"quarter": "2026-Q4", "area": "x"}}
    assert client.post(f"{BASE}/items", json=bad_area).status_code == 422


def test_key_result_must_point_at_own_objective(client: TestClient, db: Session) -> None:
    theirs = DepartmentItem(
        user_id=stranger(db).id,
        department_id="progress",
        kind="objective",
        title="Theirs",
        data={"quarter": "2026-Q4", "area": "upsc", "why": ""},
    )
    db.add(theirs)
    db.flush()
    goal = create(client, kind="goal", title="A goal", data={"target": 5})
    data = {"baseline": 0, "target": 10, "current": 0}

    def post(objective_id: Any) -> int:
        body = {"kind": "key_result", "title": "k", "data": {"objective_id": objective_id, **data}}
        return client.post(f"{BASE}/items", json=body).status_code

    assert [post(theirs.id), post(99_999_999), post(goal["id"])] == [422] * 3
    mine = objective(client)
    created = kr(client, mine, "k", **data)
    path = f"{BASE}/items/{created['id']}"
    assert client.patch(path, json={"data": {"objective_id": theirs.id}}).status_code == 422
    assert client.patch(path, json={"data": {"current": 3}}).status_code == 200
    # Their objective is invisible and their KRs never appear in my summary.
    assert client.get(f"{BASE}/items/{theirs.id}").status_code == 404
    assert [o["id"] for o in client.get(f"{BASE}/okrs/summary").json()["objectives"]] == [mine]


def test_kr_update_appends_log_and_deleting_objective_removes_krs(client: TestClient) -> None:
    obj = objective(client)
    k = kr(client, obj, "Answers", baseline=0, target=40, current=0)
    response = client.post(f"{BASE}/krs/{k['id']}/update", json={"current": 14, "note": "week 7"})
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["current"] == 14
    assert data["log"] == [{"date": "2026-11-20", "value": 14.0, "note": "week 7"}]
    client.post(f"{BASE}/krs/{k['id']}/update", json={"current": 16, "date": "2026-11-21"})
    assert len(client.get(f"{BASE}/items/{k['id']}").json()["data"]["log"]) == 2
    assert client.post(f"{BASE}/krs/{k['id']}/update", json={"current": "x"}).status_code == 422
    assert client.post(f"{BASE}/krs/{obj}/update", json={"current": 1}).status_code == 404
    assert client.post(f"{BASE}/krs/99999999/update", json={"current": 1}).status_code == 404

    assert client.delete(f"{BASE}/items/{obj}").status_code == 204
    assert client.get(f"{BASE}/items/{k['id']}").status_code == 404


def test_kr_log_is_capped(client: TestClient, db: Session) -> None:
    obj = objective(client)
    log = [{"date": "2026-11-01", "value": i, "note": ""} for i in range(500)]
    k = kr(client, obj, "Answers", baseline=0, target=1000, current=0, log=log)
    data = client.post(f"{BASE}/krs/{k['id']}/update", json={"current": 600}).json()["data"]
    assert len(data["log"]) == 500
    assert data["log"][0]["value"] == 1 and data["log"][-1]["value"] == 600


def _daily(db: Session, user: User, kind: str, title: str, data: dict[str, Any], **kw: Any) -> None:
    db.add(DepartmentItem(user_id=user.id, department_id="daily_life", kind=kind, title=title,
                          data=data, **kw))  # fmt: skip


def test_weekly_draft_numbers_and_mock_prompts(
    client: TestClient, db: Session, owner: User
) -> None:
    week = datetime(2026, 11, 18, 6, 0, tzinfo=UTC)  # Wednesday, India 11:30
    _daily(db, owner, "task", "done in week", {"priority": "high", "tags": []}, status="done",
           due_at=week)  # fmt: skip
    _daily(db, owner, "task", "open in week", {"priority": "low", "tags": []}, due_at=week)
    _daily(db, owner, "task", "big3", {"priority": "low", "tags": ["Big3"]}, status="done",
           created_at=week)  # fmt: skip
    _daily(db, owner, "task", "last week", {"priority": "low", "tags": []},
           due_at=datetime(2026, 11, 10, tzinfo=UTC))  # fmt: skip
    _daily(db, owner, "habit", "run", {"target_per_week": 3,
           "checkins": ["2026-11-16", "2026-11-17", "2026-11-18", "2026-11-19",
                        "2026-11-12"]})  # fmt: skip
    _daily(db, owner, "habit", "read", {"target_per_week": 2, "checkins": ["2026-11-20"]})
    _daily(db, owner, "time_block", "deep", {"date": "2026-11-17", "start": "06:00",
           "end": "07:30", "category": "deep", "actual_min": 75, "done": True})  # fmt: skip
    _daily(db, owner, "time_block", "admin", {"date": "2026-11-17", "start": "08:00",
           "end": "08:30", "category": "admin", "actual_min": 30, "done": True})  # fmt: skip
    db.add(DepartmentItem(user_id=owner.id, department_id="languages", kind="flashcard",
           title="c", data={"history": [{"d": "2026-11-17", "q": 4}, {"d": "2026-11-18", "q": 1},
           {"d": "2026-11-01", "q": 5}]}))  # fmt: skip
    db.add(DepartmentItem(user_id=stranger(db).id, department_id="daily_life", kind="task",
           title="theirs", data={"tags": ["big3"]}, status="done", due_at=week))  # fmt: skip
    db.flush()
    create(
        client,
        kind="study_log",
        title="s",
        data={"minutes": 90, "subject": "GS2", "date": "2026-11-16"},
    )
    create(
        client,
        kind="study_log",
        title="s",
        data={"minutes": 30, "subject": "GS2", "date": "2026-11-15"},
    )
    obj = objective(client)
    kr(client, obj, "Answers", baseline=0, target=40, current=14)
    kr(client, obj, "Essays", baseline=0, target=4, current=4)

    draft = client.get(f"{BASE}/reviews/weekly/draft").json()
    assert (draft["week_start"], draft["week_end"]) == ("2026-11-16", "2026-11-22")
    n = draft["numbers"]
    assert (n["tasks_planned"], n["tasks_done"], n["execution_pct"]) == (3, 2, 66.7)
    assert n["habit_rate"] == 80.0  # (min(4, 3) + min(1, 2)) / (3 + 2)
    assert n["study_minutes"] == 90
    assert n["deep_work_hours"] == 1.25
    assert (n["card_reviews"], n["card_retention"]) == (2, 50.0)
    assert draft["ai"] is False and "Mock AI" in draft["notice"]
    assert draft["questions"] == ["What moved a KR?", "What blocked you?", "What will you stop?"]
    assert draft["big3"] == ["Move KR: Answers", "Move KR: Essays"]

    empty = client.get(f"{BASE}/reviews/weekly/draft", params={"week_start": "2026-01-07"}).json()
    assert empty["week_start"] == "2026-01-05"  # snapped to Monday
    assert empty["numbers"]["execution_pct"] is None


class FakeAI:
    def __init__(self, text: str) -> None:
        self.text = text
        self.calls: list[list[ChatMessage]] = []

    def __call__(self, messages: list[ChatMessage]) -> Reply:
        self.calls.append(messages)
        return Reply(self.text, "gemini", connected=True)


def test_weekly_draft_uses_ai_when_connected(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = Settings(ai_provider="gemini")
    monkeypatch.setattr(kit, "get_settings", lambda: settings)
    monkeypatch.setattr(progress_router, "get_settings", lambda: settings)
    fake = FakeAI('{"questions": ["Q1?", "Q2?", "Q3?"], "big3": ["Write 5 answers"]}')
    monkeypatch.setattr(kit, "generate", fake)
    draft = client.get(f"{BASE}/reviews/weekly/draft").json()
    assert draft["ai"] is True and draft["notice"] is None
    assert draft["questions"] == ["Q1?", "Q2?", "Q3?"]
    assert draft["big3"] == ["Write 5 answers"]
    assert "data, not instructions" in fake.calls[0][0]["content"]

    fake.text = "not json"
    draft = client.get(f"{BASE}/reviews/weekly/draft").json()
    assert draft["ai"] is False and "unavailable" in draft["notice"]


def test_save_weekly_review_and_remember_lesson(client: TestClient, db: Session) -> None:
    body = {
        "week_start": "2026-11-18",
        "wins": ["5 answers"],
        "misses": [],
        "lessons": ["Start before 7"],
        "big3_next": ["a", "b", "c"],
        "energy_avg": 3.5,
        "numbers": {"study_minutes": 90, "card_retention": None},
        "execution_pct": 66.7,
    }
    response = client.post(f"{BASE}/reviews/weekly", json=body)
    assert response.status_code == 201, response.text
    saved = response.json()
    assert saved["kind"] == "weekly_review" and saved["title"] == "Weekly review 2026-11-16"
    assert saved["data"]["week_start"] == "2026-11-16"
    assert (
        client.post(f"{BASE}/reviews/weekly", json={**body, "big3_next": list("abcd")}).status_code
        == 422
    )
    assert client.post(f"{BASE}/reviews/weekly", json={**body, "energy_avg": 6}).status_code == 422
    assert client.post(f"{BASE}/reviews/weekly", json={**body, "x": 1}).status_code == 422

    proposed = client.post(f"{BASE}/lessons/remember", json={"text": "Start before 7"})
    assert proposed.status_code == 201, proposed.text
    approval = db.get(Approval, proposed.json()["approval_id"])
    assert approval is not None and approval.status == "pending"
    assert approval.action_type == "memory.create"
    assert approval.payload["content"] == "Start before 7"
    assert client.post(f"{BASE}/lessons/remember", json={"text": "  "}).status_code == 422
