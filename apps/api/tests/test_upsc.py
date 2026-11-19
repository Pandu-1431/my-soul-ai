"""UPSC records, analytics, study plan and daily schedule.

Expected numbers are worked out by hand from the prototype's rules.
"""

from datetime import date
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import User
from app.upsc import records
from app.upsc.analytics import analytics_summary, progress_summary
from app.upsc.planner import build_daily_schedule, build_study_plan

ON = date(2026, 11, 20)
PRACTICE = {
    "subject": "Polity",
    "topic": "Preamble",
    "exam_type": "Prelims",
    "score": 7,
    "max_score": 10,
}


@pytest.fixture
def student(db: Session) -> User:
    user = User(email="student@example.com")
    db.add(user)
    db.flush()
    return user


@pytest.fixture
def studied(db: Session, student: User) -> User:
    """Polity 7/20 (35%), Economy 9/10; four topics; three revisions."""
    for subject, score in (("Polity", 3), ("Polity", 4), ("Economy", 9)):
        records.record_practice(db, student.id, subject, "t", "Prelims", score, 10)
    for subject, topic, status, confidence in (
        ("Polity", "Preamble", "in_progress", 1),
        ("Economy", "Budget", "completed", 1),
        ("History", "Harappa", "not_started", 2),
        ("Geography", "Rivers", "in_progress", 4),
    ):
        records.update_topic(db, student.id, subject, topic, status, confidence)
    records.schedule_revision(db, student.id, "Polity", "Preamble", date(2026, 11, 10))
    records.schedule_revision(db, student.id, "Economy", "Budget", date(2026, 12, 1))
    done = records.schedule_revision(db, student.id, "History", "Harappa", date(2026, 11, 1))
    records.complete_revision(db, student.id, done)
    return student


# Records via the API


def test_record_practice(client: TestClient) -> None:
    response = client.post("/api/upsc/practice", json=PRACTICE)
    assert response.status_code == 201
    assert response.json()["saved"] is True


@pytest.mark.parametrize(
    "change",
    [
        {"exam_type": "Interview"},
        {"score": 11},
        {"score": -1},
        {"max_score": 0},
        {"score": "7"},
        {"score": True},
        {"subject": "   "},
        {"topic": "x" * 201},
        {"feedback": "x" * 2001},
        {"score": 1, "max_score": 10**400},
    ],
)
def test_practice_validation(client: TestClient, change: dict[str, Any]) -> None:
    assert client.post("/api/upsc/practice", json={**PRACTICE, **change}).status_code == 422


def test_topic_update_is_an_upsert(client: TestClient) -> None:
    topic = {"subject": "Polity", "topic": "Preamble", "status": "in_progress", "confidence": 2}
    assert client.post("/api/upsc/topics", json=topic).json() == {"saved": True}
    client.post("/api/upsc/topics", json={**topic, "status": "completed", "confidence": 5})
    analytics = client.get("/api/upsc/analytics").json()
    assert analytics["topics"]["total"] == 1
    assert (analytics["topics"]["completed"], analytics["topics"]["average_confidence"]) == (1, 5)


@pytest.mark.parametrize(
    "change", [{"status": "done"}, {"confidence": 6}, {"confidence": 2.5}, {"confidence": True}]
)
def test_topic_validation(client: TestClient, change: dict[str, Any]) -> None:
    topic = {"subject": "Polity", "topic": "Preamble", "status": "in_progress", **change}
    assert client.post("/api/upsc/topics", json=topic).status_code == 422


@pytest.mark.parametrize("due", ["2026-2-1", "2026-02-30", "01/02/2026", 20260201, None])
def test_revision_needs_exact_iso_date(client: TestClient, due: Any) -> None:
    body = {"subject": "Polity", "topic": "Preamble", "due_date": due}
    assert client.post("/api/upsc/revisions", json=body).status_code == 422


def test_complete_revision_only_once(client: TestClient) -> None:
    body = {"subject": "Polity", "topic": "Preamble", "due_date": "2026-12-01"}
    revision_id = client.post("/api/upsc/revisions", json=body).json()["id"]
    assert client.post(f"/api/upsc/revisions/{revision_id}/complete").json() == {"completed": True}
    assert client.post(f"/api/upsc/revisions/{revision_id}/complete").status_code == 404
    assert client.post("/api/upsc/revisions/999999/complete").status_code == 404


# Analytics


def test_progress_summary(db: Session, studied: User) -> None:
    progress = progress_summary(db, studied.id, ON)
    assert progress["subjects"] == [
        {"subject": "Polity", "attempts": 2, "percentage": 35.0},
        {"subject": "Economy", "attempts": 1, "percentage": 90.0},
    ]
    assert [s["subject"] for s in progress["weak_subjects"]] == ["Polity"]
    assert progress["topic_status"] == [
        {"status": "completed", "total": 1},
        {"status": "in_progress", "total": 2},
        {"status": "not_started", "total": 1},
    ]
    assert [(r["topic"], r["overdue"]) for r in progress["pending_revisions"]] == [
        ("Preamble", True),
        ("Budget", False),
    ]
    assert progress["practice_attempts"] == 3


def test_analytics_summary(db: Session, studied: User) -> None:
    analytics = analytics_summary(db, studied.id, ON)
    assert analytics["practice"] == {
        "attempts": 3,
        "total_score": 16,
        "total_max_score": 30,
        "accuracy_percent": 53.33,
    }
    assert analytics["topics"]["average_confidence"] == 2.0
    assert analytics["revisions"] == {"pending": 2, "overdue": 1, "completed": 1}
    assert analytics["low_confidence_topics"] == [
        {"subject": "Polity", "topic": "Preamble", "confidence": 1},
        {"subject": "History", "topic": "Harappa", "confidence": 2},
    ]


def test_analytics_empty_for_new_user(db: Session, student: User) -> None:
    analytics = analytics_summary(db, student.id, ON)
    assert analytics["practice"]["accuracy_percent"] is None
    assert analytics["topics"]["average_confidence"] is None


def test_other_users_data_never_counted(db: Session, studied: User) -> None:
    other = User(email="other-student@example.com")
    db.add(other)
    db.flush()
    assert analytics_summary(db, other.id, ON)["practice"]["attempts"] == 0


# Study plan and schedule


def test_study_plan_priorities(db: Session, studied: User) -> None:
    plan = build_study_plan(db, studied.id, ON)
    assert [(t["priority"], t["subject"], t["topic"]) for t in plan["tasks"]] == [
        (1, "All subjects", "Overdue revisions"),
        (2, "History", "Harappa"),
        (2, "Polity", "Preamble"),
        (3, "Polity", "Targeted practice"),
    ]
    assert plan["tasks"][2]["reason"] == "Low confidence: 1/5"
    assert plan["personalized"] is True


def test_study_plan_for_new_user_suggests_setup(db: Session, student: User) -> None:
    plan = build_study_plan(db, student.id, ON)
    assert [t["type"] for t in plan["tasks"]] == ["setup"]
    assert plan["personalized"] is False


def test_daily_schedule_splits_time_by_priority(db: Session, studied: User) -> None:
    schedule = build_daily_schedule(db, studied.id, ON)
    # weights 5,4,4,3 of 180 minutes -> 56(+1 remainder),45,45,33 with 10-minute breaks
    assert [(s["type"], s["start"], s["end"]) for s in schedule["sessions"]] == [
        ("study", "06:00", "06:57"),
        ("break", "06:57", "07:07"),
        ("study", "07:07", "07:52"),
        ("break", "07:52", "08:02"),
        ("study", "08:02", "08:47"),
        ("break", "08:47", "08:57"),
        ("study", "08:57", "09:30"),
    ]
    assert (schedule["total_study_minutes"], schedule["total_break_minutes"]) == (180, 30)


@pytest.mark.parametrize(
    "params",
    [
        {"start_time": "6:00"},
        {"start_time": "24:00"},
        {"study_minutes": 29},
        {"study_minutes": 721},
        {"break_minutes": 61},
    ],
)
def test_schedule_parameter_limits(client: TestClient, params: dict[str, Any]) -> None:
    assert client.get("/api/upsc/daily-schedule", params=params).status_code == 422


@pytest.mark.parametrize("limit", [0, 51])
def test_study_plan_limit(client: TestClient, limit: int) -> None:
    assert client.get("/api/upsc/study-plan", params={"limit": limit}).status_code == 422


def test_upsc_read_endpoints_respond(client: TestClient) -> None:
    for path in ("progress", "analytics", "study-plan", "daily-schedule"):
        assert client.get(f"/api/upsc/{path}").status_code == 200
