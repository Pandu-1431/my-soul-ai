"""Daily Life P1-2: time blocks, suggestions, the weekly time audit and energy log (M9b).

"Today" is pinned to Friday 2026-11-20 (India time); that week runs Mon 16 - Sun 22.
"""

import json
from datetime import UTC, date, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.ai.gateway import Reply
from app.config import Settings
from app.depts import kit
from app.depts.daily_life import logic
from app.depts.daily_life import router as daily_router
from app.models import DepartmentItem, User

BASE = "/api/d/daily_life"
TODAY = date(2026, 11, 20)
DAY = "2026-11-20"


@pytest.fixture(autouse=True)
def pinned_today(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(logic, "today", lambda: TODAY)


def post_block(client: TestClient, start: str, end: str, day: str = DAY, **data: Any) -> Any:
    body = {"date": day, "start": start, "end": end, "category": "deep", **data}
    return client.post(f"{BASE}/items", json={"kind": "time_block", "title": "b", "data": body})


def block(client: TestClient, start: str, end: str, **data: Any) -> dict[str, Any]:
    response = post_block(client, start, end, **data)
    assert response.status_code == 201, response.text
    result: dict[str, Any] = response.json()
    return result


def task(client: TestClient, title: str, priority: str, due: datetime | None = None) -> int:
    body = {"kind": "task", "title": title, "data": {"priority": priority}}
    if due is not None:
        body["due_at"] = due.isoformat()
    response = client.post(f"{BASE}/items", json=body)
    assert response.status_code == 201, response.text
    task_id: int = response.json()["id"]
    return task_id


# Formulas (spec worked examples)


def test_audit_example() -> None:
    assert logic.adherence([(90, 75), (60, 60), (30, 45)]) == pytest.approx(165 / 180)
    assert round(100 * 165 / 180, 1) == 91.7
    assert logic.deep_ratio({"deep": 90, "study": 60, "admin": 30}) == pytest.approx(150 / 180)
    assert logic.adherence([]) is None and logic.deep_ratio({}) is None


def test_activity_and_sleep_examples() -> None:
    assert logic.activity_minutes(100, 30) == 160
    assert logic.sleep_debt([6.5, 7, 8, 6, 7.5, 7, 6]) == pytest.approx(4.5)
    assert logic.sleep_debt([9, 9]) == 0.0
    assert logic.sleep_debt([]) == 0.0


def test_overlap_rule() -> None:
    assert logic.overlaps((600, 660), (630, 700))
    assert not logic.overlaps((600, 660), (660, 720))  # touching edges are allowed
    assert logic.overlaps((600, 720), (630, 640))


# Blocks


def test_blocks_overlap_touching_and_ordering(client: TestClient) -> None:
    b1 = block(client, "10:00", "11:00")
    block(client, "11:00", "12:00", category="admin")
    block(client, "09:00", "10:00", category="study")
    assert post_block(client, "10:30", "11:30").status_code == 422
    assert post_block(client, "09:30", "12:30").status_code == 422
    assert post_block(client, "10:30", "11:30", day="2026-11-21").status_code == 201
    day = client.get(f"{BASE}/blocks").json()
    assert [(b["start"], b["planned_min"]) for b in day] == [
        ("09:00", 60), ("10:00", 60), ("11:00", 60),
    ]  # fmt: skip
    # Editing a block may not create an overlap, but may keep its own time.
    path = f"{BASE}/items/{b1['id']}"
    assert client.patch(path, json={"data": {"end": "11:30"}}).status_code == 422
    assert client.patch(path, json={"data": {"actual_min": 50, "done": True}}).status_code == 200
    assert client.get(f"{BASE}/blocks", params={"date": "2026-11-21"}).json()[0]["start"] == "10:30"


@pytest.mark.parametrize(
    ("start", "end"),
    [
        ("11:00", "10:00"),
        ("10:00", "10:00"),
        ("23:00", "01:00"),
        ("24:00", "24:30"),
        ("9:00", "10:00"),
    ],
)
def test_bad_block_times(client: TestClient, start: str, end: str) -> None:
    assert post_block(client, start, end).status_code == 422


def test_block_validation(client: TestClient, db: Session) -> None:
    assert post_block(client, "06:00", "07:00", category="nap").status_code == 422
    assert post_block(client, "06:00", "07:00", actual_min=-1).status_code == 422
    assert post_block(client, "06:00", "07:00", extra=1).status_code == 422
    stranger = User(email="blocks-stranger@example.com")
    db.add(stranger)
    db.flush()
    theirs = DepartmentItem(user_id=stranger.id, department_id="daily_life", kind="task",
                            title="theirs", data={"priority": "high", "tags": []})  # fmt: skip
    db.add(theirs)
    # Their block at the same time neither blocks mine nor shows up.
    db.add(DepartmentItem(user_id=stranger.id, department_id="daily_life", kind="time_block",
           title="t", data={"date": DAY, "start": "06:00", "end": "07:00", "category": "deep",
           "task_id": None, "actual_min": None, "done": False}))  # fmt: skip
    db.flush()
    assert post_block(client, "06:00", "07:00", task_id=theirs.id).status_code == 422
    mine = task(client, "mine", "high")
    assert post_block(client, "06:00", "07:00", task_id=mine).status_code == 201
    assert len(client.get(f"{BASE}/blocks").json()) == 1


# Suggest


def test_suggest_logic_fills_free_time() -> None:
    slots, unscheduled = logic.suggest_blocks(
        busy=[(7 * 60, 8 * 60)], high=[1, 2, 3], other=[4], day_start=360, day_end=1320
    )
    assert [(logic.to_hhmm(s), logic.to_hhmm(e), c, t) for s, e, c, t in slots] == [
        ("08:00", "09:30", "deep", 1),
        ("09:30", "09:45", "break", None),
        ("09:45", "11:15", "deep", 2),
        ("11:15", "11:30", "break", None),
        ("14:00", "14:30", "shallow", 3),  # no deep time left before 12:00
        ("14:30", "15:00", "shallow", 4),
    ]
    assert unscheduled == []
    _, unscheduled = logic.suggest_blocks([], [], [1, 2, 3], day_start=360, day_end=15 * 60)
    assert unscheduled == [3]


def test_reorder_slots_validates() -> None:
    slots: list[logic.Slot] = [
        (0, 90, "deep", 1), (90, 105, "break", None), (840, 870, "shallow", 2),
        (870, 900, "shallow", 3),
    ]  # fmt: skip
    assert logic.reorder_slots(slots, [3, 1, 2]) == [
        (0, 90, "deep", 1), (90, 105, "break", None), (840, 870, "shallow", 3),
        (870, 900, "shallow", 2),
    ]  # fmt: skip
    assert logic.reorder_slots(slots, [1, 2]) is None
    assert logic.reorder_slots(slots, [1, 2, 2]) is None
    assert logic.reorder_slots(slots, [1, 2, 9]) is None


def test_suggest_endpoint_mock_and_ai(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    due = datetime(2026, 11, 20, 12, 0, tzinfo=UTC)
    a = task(client, "Essay", "high", due)
    b = task(client, "Email", "low", due)
    c = task(client, "Bills", "medium", due)
    task(client, "Later", "high", datetime(2026, 12, 1, tzinfo=UTC))
    block(client, "06:00", "07:00", category="health")
    draft = client.post(f"{BASE}/blocks/suggest", json={}).json()
    assert draft["ai"] is False and "Mock AI" in draft["summary"]
    assert [(x["start"], x["category"], x["task_id"]) for x in draft["blocks"]] == [
        ("07:00", "deep", a), ("08:30", "break", None), ("14:00", "shallow", c),
        ("14:30", "shallow", b),
    ]  # fmt: skip
    assert client.get(f"{BASE}/blocks").json()[0]["category"] == "health"  # nothing saved
    assert len(client.get(f"{BASE}/blocks").json()) == 1

    gemini = Settings(ai_provider="gemini")
    monkeypatch.setattr(kit, "get_settings", lambda: gemini)
    monkeypatch.setattr(daily_router, "get_settings", lambda: gemini)
    answer = {"order": [b, c, a]}
    monkeypatch.setattr(kit, "generate", lambda m: Reply(json.dumps(answer), "gemini", True))
    draft = client.post(f"{BASE}/blocks/suggest", json={}).json()
    assert draft["ai"] is True
    assert [x["task_id"] for x in draft["blocks"]] == [a, None, b, c]
    answer = {"order": [b, b, a]}  # invalid: falls back to the deterministic grid
    draft = client.post(f"{BASE}/blocks/suggest", json={}).json()
    assert draft["ai"] is False and "AI unavailable" in draft["summary"]
    assert [x["task_id"] for x in draft["blocks"]] == [a, None, c, b]

    bad = {"day_start": "22:00", "day_end": "06:00"}
    assert client.post(f"{BASE}/blocks/suggest", json=bad).status_code == 422


# Time audit and energy


def test_time_audit_worked_example(client: TestClient) -> None:
    block(client, "06:00", "07:30", day="2026-11-17", actual_min=75)
    block(client, "08:00", "09:00", day="2026-11-17", category="study", actual_min=60)
    block(client, "10:00", "10:30", day="2026-11-18", category="admin", actual_min=45)
    block(client, "10:00", "10:30", day="2026-11-23", category="admin", actual_min=45)  # next week
    audit = client.get(f"{BASE}/time-audit").json()
    assert (audit["week_start"], audit["week_end"]) == ("2026-11-16", "2026-11-22")
    assert audit["adherence"] == pytest.approx(0.9167, abs=1e-4)
    assert audit["deep_ratio"] == pytest.approx(0.8333, abs=1e-4)
    assert (audit["total_planned"], audit["total_actual"], audit["recorded_blocks"]) == (
        180,
        180,
        3,
    )
    cats = {c["category"]: (c["planned_min"], c["actual_min"]) for c in audit["categories"]}
    assert cats["deep"] == (90, 75) and cats["admin"] == (30, 45) and cats["break"] == (0, 0)
    assert [d["planned_min"] for d in audit["days"]] == [0, 150, 30, 0, 0, 0, 0]

    # A block without an actual time counts as planned but is left out of adherence.
    block(client, "11:00", "12:00", day="2026-11-18", category="shallow")
    audit = client.get(f"{BASE}/time-audit", params={"week_start": "2026-11-19"}).json()
    assert audit["week_start"] == "2026-11-16"
    assert audit["adherence"] == pytest.approx(0.9167, abs=1e-4)
    assert audit["deep_ratio"] == pytest.approx(150 / 240, abs=1e-4)
    empty = client.get(f"{BASE}/time-audit", params={"week_start": "2026-01-05"}).json()
    assert empty["adherence"] is None and empty["deep_ratio"] is None


def energy(client: TestClient, day: str, sleep: float, **data: Any) -> Any:
    body = {"date": day, "sleep_h": sleep, "sleep_quality": 3, "energy_am": 4, "energy_pm": 2,
            **data}  # fmt: skip
    return client.post(f"{BASE}/items", json={"kind": "energy_log", "title": day, "data": body})


def test_energy_weekly_worked_examples(client: TestClient) -> None:
    hours = [6.5, 7, 8, 6, 7.5, 7, 6]
    for i, h in enumerate(hours):
        extra = {"moderate_min": 100, "vigorous_min": 30} if i == 0 else {}
        assert energy(client, f"2026-11-{16 + i}", h, **extra).status_code == 201
    energy(client, "2026-11-23", 3)  # next week
    week = client.get(f"{BASE}/energy/weekly").json()
    assert week["logged_days"] == 7
    assert week["sleep_total"] == 48 and week["sleep_debt"] == 4.5
    assert (week["activity_min"], week["who_target_met"]) == (160, True)
    assert (week["energy_am_avg"], week["energy_pm_avg"]) == (4, 2)
    assert "Not medical advice" in week["disclaimer"]

    energy(client, "2026-11-16", 8.5)  # a newer log for the same day replaces it
    week = client.get(f"{BASE}/energy/weekly").json()
    assert week["sleep_debt"] == 2.5 and week["activity_min"] == 0
    assert week["who_target_met"] is False

    empty = client.get(f"{BASE}/energy/weekly", params={"week_start": "2026-01-05"}).json()
    assert (empty["logged_days"], empty["sleep_avg"], empty["sleep_debt"]) == (0, None, 0)


def test_energy_validation(client: TestClient) -> None:
    assert energy(client, DAY, 25).status_code == 422
    assert energy(client, DAY, 7, sleep_quality=6).status_code == 422
    assert energy(client, DAY, 7, vigorous_min=-1).status_code == 422
    assert energy(client, DAY, 7, mood="ok").status_code == 422
