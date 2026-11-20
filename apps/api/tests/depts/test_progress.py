"""Progress department: goals with check-ins, goal summary maths, study log and weekly view."""

from datetime import UTC, date, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.depts.progress import logic
from app.models import DepartmentItem, UpscPractice, User

BASE = "/api/d/progress"
TODAY = date(2026, 11, 19)


@pytest.fixture(autouse=True)
def pinned_today(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(logic, "today", lambda: TODAY)


def create(client: TestClient, **body: Any) -> dict[str, Any]:
    response = client.post(f"{BASE}/items", json=body)
    assert response.status_code == 201, response.text
    result: dict[str, Any] = response.json()
    return result


def stranger(db: Session) -> User:
    user = User(email="progress-stranger@example.com")
    db.add(user)
    db.flush()
    return user


# Records


def test_goal_checkin_and_study_log_crud(client: TestClient) -> None:
    goal = create(
        client, kind="goal", title="Read", data={"target": 12, "unit": "books", "deadline": None}
    )
    assert goal["data"] == {"target": 12.0, "unit": "books", "deadline": None}
    checkin = create(
        client,
        kind="checkin",
        title="Read: 2",
        data={"goal_id": goal["id"], "value": 2, "date": "2026-11-18"},
    )
    assert checkin["data"] == {"goal_id": goal["id"], "value": 2.0, "date": "2026-11-18"}
    log = create(
        client,
        kind="study_log",
        title="Polity",
        data={"minutes": 90, "subject": " Polity ", "date": "2026-11-19"},
    )
    assert log["data"] == {"minutes": 90, "subject": "Polity", "date": "2026-11-19"}

    path = f"{BASE}/items/{goal['id']}"
    edited = client.patch(path, json={"data": {"target": 20}}).json()
    assert edited["data"] == {"target": 20.0, "unit": "books", "deadline": None}
    assert client.delete(path).status_code == 204
    assert client.get(path).status_code == 404


DAY = "2026-11-19"


@pytest.mark.parametrize(
    ("kind", "data"),
    [
        ("goal", {"target": 0}),
        ("goal", {"target": -5}),
        ("goal", {}),
        ("goal", {"target": 5, "unit": "u" * 31}),
        ("goal", {"target": 5, "deadline": "tomorrow"}),
        ("goal", {"target": 5, "why": "fun"}),
        ("checkin", {"goal_id": 1, "value": -1, "date": DAY}),
        ("checkin", {"goal_id": 0, "value": 1, "date": DAY}),
        ("checkin", {"goal_id": 1, "value": 1}),
        ("study_log", {"minutes": 0, "subject": "a", "date": DAY}),
        ("study_log", {"minutes": 721, "subject": "a", "date": DAY}),
        ("study_log", {"minutes": 30.5, "subject": "a", "date": DAY}),
        ("study_log", {"minutes": 30, "subject": "  ", "date": DAY}),
        ("study_log", {"minutes": 30, "subject": "a"}),
        ("habit", {"target_per_week": 3}),
    ],
)
def test_invalid_records_rejected(client: TestClient, kind: str, data: dict[str, Any]) -> None:
    body = {"kind": kind, "title": "x", "data": data}
    assert client.post(f"{BASE}/items", json=body).status_code == 422


def test_study_minutes_boundaries_accepted(client: TestClient) -> None:
    for minutes in (1, 720):
        data = {"minutes": minutes, "subject": "Maths", "date": DAY}
        item = create(client, kind="study_log", title="Maths", data=data)
        assert item["data"]["minutes"] == minutes


# Goal maths (pure). Example: target 100 from 10 Nov to 19 Nov (10 days), today 14 Nov.
# "Expected" counts whole days before today (10..13 = 4 days): today is still in progress.


def progress(target: float, total: float, start: str, deadline: str | None) -> Any:
    """Goal progress on 14 Nov 2026 (the "today" of these examples)."""
    return logic.goal_progress(
        target,
        total,
        date.fromisoformat(start),
        date.fromisoformat(deadline) if deadline else None,
        date(2026, 11, 14),
    )


def pace(p: Any) -> list[Any]:
    """[days_left, required_per_day, expected_by_today, on_track]"""
    return [p.days_left, p.required_per_day, p.expected_by_today, p.on_track]


def test_goal_behind_pace() -> None:
    p = progress(100, 30, "2026-11-10", "2026-11-19")
    # 4 of 10 days elapsed -> 40 expected; 70 left over 6 days (14..19) -> 11.67/day.
    assert [p.percent, p.display_percent, p.remaining, p.complete] == [30, 30, 70, False]
    assert pace(p) == [6, 11.67, 40.0, False]


def test_goal_exactly_on_pace_is_on_track() -> None:
    p = progress(100, 40, "2026-11-10", "2026-11-19")
    assert pace(p) == [6, 10.0, 40.0, True]  # 60 left / 6 days = 10
    just_under = progress(100, 39.99, "2026-11-10", "2026-11-19")
    assert just_under.on_track is False


def test_goal_deadline_today_leaves_one_day() -> None:
    # 10..14 = 5 days, 4 elapsed -> 80 expected; 30 left, all due today.
    p = progress(100, 70, "2026-11-10", "2026-11-14")
    assert pace(p) == [1, 30.0, 80.0, False]
    assert pace(progress(100, 80, "2026-11-10", "2026-11-14")) == [1, 20.0, 80.0, True]


def test_goal_deadline_passed() -> None:
    assert pace(progress(100, 90, "2026-11-10", "2026-11-13")) == [0, None, 100.0, False]
    made = progress(100, 100, "2026-11-10", "2026-11-13")
    assert pace(made) == [0, 0.0, 100.0, True]
    assert made.percent == 100.0


def test_goal_without_deadline() -> None:
    p = progress(100, 0, "2026-11-10", None)
    assert pace(p) == [None, None, None, True]
    assert p.percent == 0.0


def test_goal_exceeded_reports_real_percent_but_caps_display() -> None:
    p = progress(10, 12, "2026-11-10", None)
    assert [p.percent, p.display_percent, p.remaining, p.complete] == [120, 100, 0, True]


def test_goal_rounding_and_float_sums() -> None:
    p = progress(3, 1, "2026-11-14", "2026-11-16")
    # 1/3 = 33.3%; 2 left over 3 days = 0.67/day; first day, so nothing expected yet.
    assert p.percent == 33.3
    assert pace(p) == [3, 0.67, 0.0, True]
    tiny = progress(0.3, 0.1 + 0.2, "2026-11-14", None)
    assert [tiny.total, tiny.complete, tiny.percent] == [0.3, True, 100.0]


def test_goal_is_not_behind_on_its_first_day() -> None:
    # Created today with nothing logged: 10 days (14..23), nothing expected yet.
    assert pace(progress(100, 0, "2026-11-14", "2026-11-23")) == [10, 10.0, 0.0, True]
    # A one-day goal (deadline today) is not behind before the day is over either.
    assert pace(progress(5, 0, "2026-11-14", "2026-11-14")) == [1, 5.0, 0.0, True]
    # From the second day, a full day is expected: 13..22 = 10 days, 1 elapsed -> 10.
    assert pace(progress(100, 0, "2026-11-13", "2026-11-22")) == [9, 11.11, 10.0, False]
    assert pace(progress(100, 10, "2026-11-13", "2026-11-22")) == [9, 10.0, 10.0, True]


def test_goal_before_its_start_day() -> None:
    p = progress(100, 0, "2026-11-15", "2026-11-20")
    # Nothing expected yet; 7 days left (14..20) -> 100/7 = 14.29/day.
    assert pace(p) == [7, 14.29, 0.0, True]


# Goal check-in endpoint and summary


def make_goal(client: TestClient, db: Session, title: str, data: dict[str, Any]) -> int:
    goal = create(client, kind="goal", title=title, data=data)
    started = datetime(2026, 11, 10, 6, 0, tzinfo=UTC)  # 11:30 on 10 Nov in India
    stmt = update(DepartmentItem).where(DepartmentItem.id == goal["id"])
    db.execute(stmt.values(created_at=started))
    db.expire_all()
    goal_id: int = goal["id"]
    return goal_id


def check_in(client: TestClient, goal_id: int, **body: Any) -> dict[str, Any]:
    response = client.post(f"{BASE}/goals/{goal_id}/check-in", json=body)
    assert response.status_code == 201, response.text
    result: dict[str, Any] = response.json()
    return result


def test_goals_summary(
    client: TestClient, db: Session, owner: User, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(logic, "today", lambda: date(2026, 11, 14))
    pages = make_goal(client, db, "Pages", {"target": 100, "unit": "pages", "deadline": DAY})
    km = make_goal(client, db, "Run", {"target": 10, "unit": "km"})
    old = make_goal(client, db, "Old", {"target": 5})
    client.patch(f"{BASE}/items/{old}", json={"status": "archived"})

    first = check_in(client, pages, value=15, date="2026-11-11", note="slow start")
    assert [first["kind"], first["title"], first["body"]] == ["checkin", "Pages: 15", "slow start"]
    check_in(client, pages, value=25)  # defaults to today
    check_in(client, km, value=7.5, date="2026-11-12")
    check_in(client, km, value=4.5, date="2026-11-13")
    # Ignored: an archived check-in, and one pointing at a goal that does not exist.
    data = {"goal_id": pages, "value": 100, "date": "2026-11-12"}
    create(client, kind="checkin", title="mistake", data=data, status="archived")
    orphan = {**data, "goal_id": 99_999_999}  # the API refuses these; older rows may exist
    db.add(
        DepartmentItem(
            user_id=owner.id, department_id="progress", kind="checkin", title="o", data=orphan
        )
    )
    db.flush()

    rows = client.get(f"{BASE}/goals/summary").json()
    assert [r["title"] for r in rows] == ["Pages", "Run"]
    p, r = rows
    # Pages: 15 + 25 = 40 of 100; 4 of 10 days gone (10..13) -> 40 expected: just on
    # track; 60 left over 6 days (14..19) -> 10/day.
    assert [p["total"], p["percent"], p["display_percent"], p["remaining"]] == [40, 40, 40, 60]
    assert [p["start"], p["deadline"], p["days_left"], p["checkins"]] == ["2026-11-10", DAY, 6, 2]
    assert [p["required_per_day"], p["expected_by_today"], p["on_track"]] == [10, 40, True]
    # Run: 7.5 + 4.5 = 12 of 10 km, no deadline.
    assert [r["total"], r["percent"], r["display_percent"], r["complete"]] == [12, 120, 100, True]
    assert [r["required_per_day"], r["on_track"], r["unit"]] == [None, True, "km"]

    items = client.get(f"{BASE}/items", params={"kind": "checkin"}).json()
    assert "2026-11-14" in [i["data"]["date"] for i in items if i["data"]["goal_id"] == pages]


def test_goal_check_in_only_for_own_goals(client: TestClient, db: Session) -> None:
    def status_of(goal_id: int, body: dict[str, Any]) -> int:
        return client.post(f"{BASE}/goals/{goal_id}/check-in", json=body).status_code

    data = {"minutes": 5, "subject": "a", "date": DAY}
    log = create(client, kind="study_log", title="x", data=data)
    assert status_of(log["id"], {"value": 1}) == 404
    assert status_of(99_999_999, {"value": 1}) == 404

    theirs = DepartmentItem(
        user_id=stranger(db).id,
        department_id="progress",
        kind="goal",
        title="Theirs",
        data={"target": 5, "unit": "", "deadline": None},
    )
    db.add(theirs)
    db.flush()
    assert status_of(theirs.id, {"value": 1}) == 404
    assert client.get(f"{BASE}/goals/summary").json() == []

    goal = create(client, kind="goal", title="Mine", data={"target": 5})
    assert status_of(goal["id"], {"value": -1}) == 422
    assert status_of(goal["id"], {"value": 1, "extra": True}) == 422
    assert status_of(goal["id"], {"value": 1, "date": "2026-02-30"}) == 422
    assert status_of(goal["id"], {"value": 0}) == 201  # zero progress is allowed


def test_generic_checkins_must_point_at_own_goals(client: TestClient, db: Session) -> None:
    theirs = DepartmentItem(
        user_id=stranger(db).id,
        department_id="progress",
        kind="goal",
        title="Theirs",
        data={"target": 5, "unit": "", "deadline": None},
    )
    db.add(theirs)
    db.flush()
    mine = create(client, kind="goal", title="Mine", data={"target": 5})
    other = create(client, kind="goal", title="Other", data={"target": 5})
    log = create(
        client, kind="study_log", title="x", data={"minutes": 5, "subject": "a", "date": DAY}
    )

    def post(goal_id: Any) -> int:
        data = {"goal_id": goal_id, "value": 1, "date": DAY}
        body = {"kind": "checkin", "title": "c", "data": data}
        return client.post(f"{BASE}/items", json=body).status_code

    assert [post(theirs.id), post(99_999_999), post(log["id"]), post(str(theirs.id))] == [422] * 4
    assert post(mine["id"]) == 201

    [checkin] = client.get(f"{BASE}/items", params={"kind": "checkin"}).json()
    path = f"{BASE}/items/{checkin['id']}"
    assert client.patch(path, json={"data": {"goal_id": theirs.id}}).status_code == 422
    assert client.patch(path, json={"data": {"value": 3}}).status_code == 200
    assert client.patch(path, json={"data": {"goal_id": other["id"]}}).status_code == 200
    assert client.get(path).json()["data"]["goal_id"] == other["id"]


def test_goal_created_today_without_check_ins_is_on_track(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Created "now"; pin today to the goal's own India creation day.
    goal = create(client, kind="goal", title="New", data={"target": 30, "deadline": None})
    created = logic.local_date(datetime.fromisoformat(goal["created_at"]))
    deadline = date.fromordinal(created.toordinal() + 9)  # 10 days including today
    client.patch(f"{BASE}/items/{goal['id']}", json={"data": {"deadline": str(deadline)}})
    monkeypatch.setattr(logic, "today", lambda: created)
    [row] = client.get(f"{BASE}/goals/summary").json()
    assert [row["days_left"], row["required_per_day"]] == [10, 3.0]
    assert [row["expected_by_today"], row["on_track"]] == [0.0, True]


def test_check_in_rejected_on_archived_goal(client: TestClient) -> None:
    goal = create(client, kind="goal", title="Paused", data={"target": 5}, status="archived")
    response = client.post(f"{BASE}/goals/{goal['id']}/check-in", json={"value": 1})
    assert response.status_code == 409
    assert client.get(f"{BASE}/items", params={"kind": "checkin"}).json() == []
    # Reopened, it accepts check-ins again.
    client.patch(f"{BASE}/items/{goal['id']}", json={"status": "open"})
    assert client.post(f"{BASE}/goals/{goal['id']}/check-in", json={"value": 1}).status_code == 201


def test_deleting_a_goal_deletes_only_its_check_ins(client: TestClient, db: Session) -> None:
    keep = create(client, kind="goal", title="Keep", data={"target": 10})
    drop = create(client, kind="goal", title="Drop", data={"target": 10})
    check_in(client, drop["id"], value=2)
    check_in(client, drop["id"], value=3)
    kept = check_in(client, keep["id"], value=4)
    log = create(
        client, kind="study_log", title="x", data={"minutes": 5, "subject": "a", "date": DAY}
    )
    # Another user's check-in that happens to point at the same goal id is not touched.
    theirs = DepartmentItem(
        user_id=stranger(db).id,
        department_id="progress",
        kind="checkin",
        title="Theirs",
        data={"goal_id": drop["id"], "value": 1, "date": DAY},
    )
    db.add(theirs)
    db.flush()
    theirs_id = theirs.id

    assert client.delete(f"{BASE}/items/{drop['id']}").status_code == 204
    left = client.get(f"{BASE}/items").json()
    assert sorted(i["id"] for i in left) == sorted([keep["id"], kept["id"], log["id"]])
    db.expire_all()
    assert db.get(DepartmentItem, theirs_id) is not None
    [row] = client.get(f"{BASE}/goals/summary").json()
    assert [row["title"], row["total"], row["checkins"]] == ["Keep", 4, 1]

    # Deleting a single check-in or a study log removes just that record.
    assert client.delete(f"{BASE}/items/{kept['id']}").status_code == 204
    assert client.get(f"{BASE}/items/{keep['id']}").status_code == 200
    assert client.delete(f"{BASE}/items/{log['id']}").status_code == 204
    assert client.delete(f"{BASE}/items/{log['id']}").status_code == 404
    assert client.delete(f"{BASE}/items/{theirs_id}").status_code == 404


# Weekly study view


def test_window_is_last_seven_days() -> None:
    days = logic.window(date(2026, 12, 3))
    assert (len(days), days[0], days[-1]) == (7, date(2026, 11, 27), date(2026, 12, 3))


def practice(db: Session, user: User, subject: str, score: float, at: datetime) -> None:
    db.add(
        UpscPractice(
            user_id=user.id,
            subject=subject,
            topic="t",
            exam_type="Prelims",
            score=score,
            max_score=10,
            created_at=at,
        )
    )
    db.flush()


def test_weekly_study(client: TestClient, db: Session, owner: User) -> None:
    logs = [
        ("2026-11-13", 30, "Polity", "open"),
        ("2026-11-19", 45, "Polity", "open"),
        ("2026-11-19", 20, "History", "open"),
        ("2026-11-12", 60, "Polity", "open"),  # 8 days ago: outside
        ("2026-11-20", 15, "History", "open"),  # tomorrow: outside
        ("2026-11-15", 50, "Ethics", "archived"),  # archived: ignored
    ]
    for day, minutes, subject, status in logs:
        data = {"minutes": minutes, "subject": subject, "date": day}
        create(client, kind="study_log", title=subject, data=data, status=status)

    # India midnight is 18:30 UTC the day before.
    practice(db, owner, "Polity", 8, datetime(2026, 11, 12, 18, 30, tzinfo=UTC))  # 13th 00:00
    practice(db, owner, "Polity", 9, datetime(2026, 11, 12, 18, 29, tzinfo=UTC))  # 12th: out
    practice(db, owner, "History", 3, datetime(2026, 11, 19, 18, 29, tzinfo=UTC))  # 19th 23:59
    practice(db, owner, "History", 9, datetime(2026, 11, 19, 18, 30, tzinfo=UTC))  # 20th: out
    practice(db, stranger(db), "Polity", 10, datetime(2026, 11, 15, 6, 0, tzinfo=UTC))

    week = client.get(f"{BASE}/study/weekly").json()
    assert (week["start"], week["end"]) == ("2026-11-13", "2026-11-19")
    assert [d["day"] for d in week["days"]] == [f"2026-11-{n}" for n in range(13, 20)]
    assert [d["minutes"] for d in week["days"]] == [30, 0, 0, 0, 0, 0, 65]
    assert [d["upsc_attempts"] for d in week["days"]] == [1, 0, 0, 0, 0, 0, 1]
    assert week["total_minutes"] == 95
    assert week["subjects"] == [
        {"subject": "Polity", "minutes": 75},
        {"subject": "History", "minutes": 20},
    ]
    assert week["upsc"] == {
        "attempts": 2,
        "total_score": 11.0,
        "total_max_score": 20.0,
        "accuracy_percent": 55.0,
        "subjects": [{"subject": "History", "attempts": 1}, {"subject": "Polity", "attempts": 1}],
    }


def test_weekly_study_empty(client: TestClient) -> None:
    week = client.get(f"{BASE}/study/weekly").json()
    assert week["total_minutes"] == 0 and week["subjects"] == []
    assert [d["minutes"] for d in week["days"]] == [0] * 7
    assert week["upsc"]["attempts"] == 0 and week["upsc"]["accuracy_percent"] is None
