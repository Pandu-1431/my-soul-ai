"""Daily Life department: tasks, habits (check-ins, streaks), reminders, today, plan-day.

"Today" is pinned to Thursday 2026-11-19 (India time); that week runs Mon 16 - Sun 22.
"""

import json
from datetime import UTC, date, datetime, tzinfo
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
TODAY = date(2026, 11, 19)
REAL_TODAY = logic.today  # kept before the autouse fixture replaces it


@pytest.fixture(autouse=True)
def pinned_today(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(logic, "today", lambda: TODAY)


def create(client: TestClient, **body: Any) -> dict[str, Any]:
    response = client.post(f"{BASE}/items", json=body)
    assert response.status_code == 201, response.text
    result: dict[str, Any] = response.json()
    return result


def d(text: str) -> date:
    return date.fromisoformat(text)


# Records


def test_task_habit_reminder_crud(client: TestClient) -> None:
    task = create(
        client,
        kind="task",
        title="File taxes",
        data={"priority": "high", "tags": [" money ", "admin"]},
        due_at="2026-11-20T10:00:00+05:30",
    )
    assert task["data"] == {"priority": "high", "tags": ["money", "admin"]}
    assert task["status"] == "open"
    bare = create(client, kind="task", title="Water plants")
    assert bare["data"] == {"priority": "medium", "tags": []}

    habit = create(client, kind="habit", title="Read", data={"target_per_week": 4})
    assert habit["data"] == {"target_per_week": 4, "checkins": []}
    reminder = create(client, kind="reminder", title="Call mom", due_at="2026-11-19T18:00:00Z")
    assert reminder["data"] == {}

    kinds = [i["kind"] for i in client.get(f"{BASE}/items").json()]
    assert sorted(kinds) == ["habit", "reminder", "task", "task"]

    path = f"{BASE}/items/{task['id']}"
    done = client.patch(path, json={"status": "done"}).json()
    assert (done["status"], done["data"]["priority"]) == ("done", "high")
    assert client.delete(path).status_code == 204
    assert client.get(path).status_code == 404


def test_habit_checkins_are_deduplicated_and_sorted(client: TestClient) -> None:
    data = {"target_per_week": 3, "checkins": ["2026-11-18", "2026-11-16", "2026-11-18"]}
    habit = create(client, kind="habit", title="Run", data=data)
    assert habit["data"]["checkins"] == ["2026-11-16", "2026-11-18"]


@pytest.mark.parametrize(
    "body",
    [
        {"kind": "task", "title": "x", "data": {"priority": "urgent"}},
        {"kind": "task", "title": "x", "data": {"tags": ["   "]}},
        {"kind": "task", "title": "x", "data": {"tags": ["t"] * 21}},
        {"kind": "task", "title": "x", "data": {"colour": "red"}},
        {"kind": "habit", "title": "x", "data": {"target_per_week": 0}},
        {"kind": "habit", "title": "x", "data": {"target_per_week": 8}},
        {"kind": "habit", "title": "x", "data": {}},
        {"kind": "habit", "title": "x", "data": {"target_per_week": 2, "checkins": ["soon"]}},
        {"kind": "reminder", "title": "x", "data": {"repeat": "daily"}},
        {"kind": "goal", "title": "x"},
        {"kind": "task", "title": "x", "status": "snoozed"},
    ],
)
def test_invalid_records_rejected(client: TestClient, body: dict[str, Any]) -> None:
    assert client.post(f"{BASE}/items", json=body).status_code == 422


# Streak arithmetic (pure)


@pytest.mark.parametrize(
    ("days", "on", "expected"),
    [
        ({"2026-11-17", "2026-11-18", "2026-11-19"}, "2026-11-19", 3),  # ends today
        ({"2026-11-17", "2026-11-18"}, "2026-11-19", 2),  # ends yesterday: still alive
        ({"2026-11-16", "2026-11-17"}, "2026-11-19", 0),  # missed yesterday: broken
        ({"2026-11-17", "2026-11-19"}, "2026-11-19", 1),  # gap on the 18th
        (set(), "2026-11-19", 0),
        ({"2026-11-20"}, "2026-11-19", 0),  # a future day does not count
        ({"2026-10-30", "2026-10-31", "2026-11-01"}, "2026-11-01", 3),  # across months
        ({"2024-02-28", "2024-02-29", "2024-03-01"}, "2024-03-01", 3),  # leap day
    ],
)
def test_current_streak(days: set[str], on: str, expected: int) -> None:
    assert logic.current_streak({d(x) for x in days}, d(on)) == expected


def test_week_is_monday_to_sunday() -> None:
    assert logic.week_bounds(d("2026-11-19")) == (d("2026-11-16"), d("2026-11-22"))
    assert logic.week_bounds(d("2026-11-16")) == (d("2026-11-16"), d("2026-11-22"))
    assert logic.week_bounds(d("2026-11-22")) == (d("2026-11-16"), d("2026-11-22"))
    days = {d("2026-11-15"), d("2026-11-16"), d("2026-11-22"), d("2026-11-23")}
    assert logic.checkins_in_week(days, d("2026-11-22")) == 2  # 15th and 23rd are outside
    assert logic.checkins_in_week(days, d("2026-11-19")) == 1  # the 22nd is still ahead
    # Future days inside the week never count (19th is "today"; 20th-22nd are ahead).
    ahead = {d("2026-11-17"), d("2026-11-19"), d("2026-11-20"), d("2026-11-22")}
    assert logic.checkins_in_week(ahead, d("2026-11-19")) == 2
    assert logic.checkins_in_week(ahead, d("2026-11-22")) == 4


def test_habit_check_ins_cannot_be_in_the_future(client: TestClient) -> None:
    data = {"target_per_week": 2, "checkins": ["2026-11-19", "2026-11-20"]}
    response = client.post(f"{BASE}/items", json={"kind": "habit", "title": "x", "data": data})
    assert response.status_code == 422
    assert "2026-11-20" in response.text

    habit = create(client, kind="habit", title="Read", data={"target_per_week": 2})
    path = f"{BASE}/items/{habit['id']}"
    future = {"data": {"checkins": ["2026-11-18", "2026-11-21", "2026-11-22"]}}
    assert client.patch(path, json=future).status_code == 422
    rows = client.get(f"{BASE}/habits/streaks").json()
    assert [(r["this_week"], r["target_met"]) for r in rows] == [(0, False)]
    # Today itself is allowed.
    ok = client.patch(path, json={"data": {"checkins": ["2026-11-18", "2026-11-19"]}})
    assert ok.status_code == 200
    [row] = client.get(f"{BASE}/habits/streaks").json()
    assert [row["this_week"], row["target_met"], row["current_streak"]] == [2, True, 2]


def test_plan_key_orders_priority_then_due() -> None:
    assert logic.parse_days(["2026-11-19", "junk", 5, "2026-11-19"]) == {d("2026-11-19")}
    assert logic.plan_key("high", None, 9) < logic.plan_key("medium", None, 1)
    assert logic.plan_key("low", None, 1) > logic.plan_key("medium", None, 9)


# Check-in and streak endpoints


def test_check_in_records_today_once(client: TestClient) -> None:
    habit = create(client, kind="habit", title="Meditate", data={"target_per_week": 2})
    url = f"{BASE}/habits/{habit['id']}/check-in"
    first = client.post(url)
    assert first.status_code == 200
    second = client.post(url).json()
    assert second["current_streak"] == 1
    assert second["checked_in_today"] is True
    assert second["this_week"] == 1
    assert second["target_met"] is False
    stored = client.get(f"{BASE}/items/{habit['id']}").json()
    assert stored["data"]["checkins"] == ["2026-11-19"]


def test_check_in_extends_a_streak_ending_yesterday(client: TestClient) -> None:
    data = {"target_per_week": 3, "checkins": ["2026-11-17", "2026-11-18"]}
    habit = create(client, kind="habit", title="Walk", data=data)
    result = client.post(f"{BASE}/habits/{habit['id']}/check-in").json()
    assert (result["current_streak"], result["this_week"], result["target_met"]) == (3, 3, True)
    assert result["last_checkin"] == "2026-11-19"


def test_today_and_local_dates_use_india_time(monkeypatch: pytest.MonkeyPatch) -> None:
    class Clock:
        @staticmethod
        def now(tz: tzinfo) -> datetime:
            # 2026-11-19 20:00 UTC is already 01:30 on the 20th in India.
            return datetime(2026, 11, 19, 20, 0, tzinfo=UTC).astimezone(tz)

    monkeypatch.setattr(logic, "datetime", Clock)
    assert REAL_TODAY() == date(2026, 11, 20)
    assert logic.local_date(datetime(2026, 11, 18, 18, 29, tzinfo=UTC)) == date(2026, 11, 18)
    assert logic.local_date(datetime(2026, 11, 18, 18, 30, tzinfo=UTC)) == date(2026, 11, 19)


def test_check_in_only_own_active_habits(client: TestClient, db: Session) -> None:
    task = create(client, kind="task", title="Not a habit")
    assert client.post(f"{BASE}/habits/{task['id']}/check-in").status_code == 404

    stranger = User(email="daily-stranger@example.com")
    db.add(stranger)
    db.flush()
    theirs = DepartmentItem(
        user_id=stranger.id,
        department_id="daily_life",
        kind="habit",
        title="Theirs",
        data={"target_per_week": 3, "checkins": []},
    )
    db.add(theirs)
    db.flush()
    assert client.post(f"{BASE}/habits/{theirs.id}/check-in").status_code == 404
    assert client.get(f"{BASE}/habits/streaks").json() == []

    archived = create(
        client, kind="habit", title="Old", data={"target_per_week": 1}, status="archived"
    )
    assert client.post(f"{BASE}/habits/{archived['id']}/check-in").status_code == 409


def test_streaks_endpoint(client: TestClient) -> None:
    create(
        client,
        kind="habit",
        title="Gym",
        data={"target_per_week": 3, "checkins": ["2026-11-14", "2026-11-17", "2026-11-18"]},
    )
    create(
        client,
        kind="habit",
        title="Sleep early",
        data={"target_per_week": 5, "checkins": ["2026-11-13", "2026-11-15", "2026-11-19"]},
    )
    create(client, kind="habit", title="Retired", data={"target_per_week": 1}, status="archived")
    rows = client.get(f"{BASE}/habits/streaks").json()
    assert [r["title"] for r in rows] == ["Gym", "Sleep early"]
    gym, sleep = rows
    # Gym: 17, 18 consecutive ending yesterday = 2; this week (16-22): 17, 18 = 2 of 3.
    assert gym["current_streak"] == 2
    assert gym["this_week"] == 2
    assert gym["target_met"] is False
    assert gym["checked_in_today"] is False
    assert [gym["week_start"], gym["week_end"]] == ["2026-11-16", "2026-11-22"]
    assert gym["last_checkin"] == "2026-11-18"
    # Sleep early: only today in a row = 1; this week: just the 19th = 1 of 5.
    assert sleep["current_streak"] == 1
    assert sleep["this_week"] == 1
    assert sleep["checked_in_today"] is True


# Today panel


def test_today_panel(client: TestClient, db: Session) -> None:
    def task(title: str, priority: str, due: str | None, status: str = "open") -> None:
        create(
            client,
            kind="task",
            title=title,
            data={"priority": priority},
            due_at=due,
            status=status,
        )

    task("Pay rent", "high", "2026-11-18T10:00:00+05:30")  # overdue
    task("Call bank", "low", "2026-11-19T20:00:00+05:30")  # today
    task("Midnight edge", "medium", "2026-11-18T18:30:00Z")  # 00:00 on the 19th in India
    task("Tomorrow edge", "high", "2026-11-19T18:45:00Z")  # 00:15 on the 20th in India
    task("Done already", "high", "2026-11-19T09:00:00+05:30", status="done")
    task("Someday", "high", None)

    create(client, kind="reminder", title="Pills", due_at="2026-11-19T21:00:00+05:30")
    create(client, kind="reminder", title="Standup", due_at="2026-11-19T09:00:00+05:30")
    create(client, kind="reminder", title="Yesterday", due_at="2026-11-18T09:00:00+05:30")
    create(client, kind="reminder", title="Tomorrow", due_at="2026-11-20T09:00:00+05:30")
    create(client, kind="reminder", title="No time")

    for title, day in [("Done today", "2026-11-19"), ("Pending", "2026-11-18")]:
        create(client, kind="habit", title=title, data={"target_per_week": 2, "checkins": [day]})

    stranger = User(email="today-stranger@example.com")
    db.add(stranger)
    db.flush()
    db.add(
        DepartmentItem(
            user_id=stranger.id,
            department_id="daily_life",
            kind="task",
            title="Stranger task",
            data={"priority": "high", "tags": []},
            due_at=datetime(2026, 11, 19, 5, 0, tzinfo=UTC),  # due today, but not ours
        )
    )
    db.flush()

    today = client.get(f"{BASE}/today").json()
    assert today["day"] == "2026-11-19"
    assert [(t["title"], t["overdue"]) for t in today["tasks"]] == [
        ("Pay rent", True),
        ("Midnight edge", False),
        ("Call bank", False),
    ]
    assert [r["title"] for r in today["reminders"]] == ["Standup", "Pills"]
    assert [h["title"] for h in today["habits"]] == ["Pending"]
    assert today["habits"][0]["current_streak"] == 1


# Plan my day


def make_plan_tasks(client: TestClient) -> dict[str, int]:
    specs = [
        ("Low job", "low", "2026-11-19T08:00:00+05:30"),
        ("High later", "high", "2026-11-19T18:00:00+05:30"),
        ("High early", "high", "2026-11-19T09:00:00+05:30"),
        ("Medium overdue", "medium", "2026-11-17T12:00:00+05:30"),
        ("Not today", "high", "2026-11-21T12:00:00+05:30"),
    ]
    ids: dict[str, int] = {}
    for title, priority, due in specs:
        item = create(client, kind="task", title=title, data={"priority": priority}, due_at=due)
        ids[title] = item["id"]
    return ids


def titles(plan: dict[str, Any]) -> list[str]:
    return [s["title"] for s in plan["steps"]]


def test_plan_day_with_mock_ai_is_deterministic_and_labelled(client: TestClient) -> None:
    make_plan_tasks(client)
    plan = client.post(f"{BASE}/plan-day").json()
    assert titles(plan) == ["High early", "High later", "Medium overdue", "Low job"]
    assert plan["ai"] is False
    assert "Mock AI" in plan["summary"] and "not an AI plan" in plan["summary"]


def test_plan_day_with_nothing_due(client: TestClient) -> None:
    create(client, kind="task", title="Someday", data={"priority": "high"})
    plan = client.post(f"{BASE}/plan-day").json()
    assert (plan["steps"], plan["ai"]) == ([], False)


@pytest.fixture
def real_ai(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Pretend a real provider is configured; returns the prompts the AI received."""
    gemini = Settings(ai_provider="gemini")
    monkeypatch.setattr(kit, "get_settings", lambda: gemini)
    monkeypatch.setattr(daily_router, "get_settings", lambda: gemini)
    return []


def test_plan_day_uses_a_valid_ai_order(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, real_ai: list[str]
) -> None:
    ids = make_plan_tasks(client)
    order = [ids["Low job"], ids["Medium overdue"], ids["High early"], ids["High later"]]
    reply = json.dumps({"order": order, "summary": "Quick win first."})

    def fake(messages: Any) -> Reply:
        real_ai.append(messages[-1]["content"])
        return Reply(reply, "gemini", True)

    monkeypatch.setattr(kit, "generate", fake)
    plan = client.post(f"{BASE}/plan-day").json()
    assert titles(plan) == ["Low job", "Medium overdue", "High early", "High later"]
    assert (plan["ai"], plan["summary"]) == (True, "Quick win first.")
    assert "OVERDUE" in real_ai[0] and "Not today" not in real_ai[0]


@pytest.mark.parametrize("problem", ["missing", "duplicate", "foreign", "not json"])
def test_plan_day_falls_back_on_unusable_ai_answers(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, real_ai: list[str], problem: str
) -> None:
    ids = make_plan_tasks(client)
    good = [ids["Low job"], ids["Medium overdue"], ids["High early"], ids["High later"]]
    replies = {
        "missing": json.dumps({"order": good[:3]}),
        "duplicate": json.dumps({"order": [*good[:3], good[0]]}),
        "foreign": json.dumps({"order": [*good[:3], ids["Not today"]]}),
        "not json": "Sure! Do the important things first.",
    }
    monkeypatch.setattr(kit, "generate", lambda m: Reply(replies[problem], "gemini", True))
    plan = client.post(f"{BASE}/plan-day").json()
    assert titles(plan) == ["High early", "High later", "Medium overdue", "Low job"]
    assert plan["ai"] is False
    assert "unavailable or its answer was unusable" in plan["summary"]
