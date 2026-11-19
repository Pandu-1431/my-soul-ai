"""Rule-based study plan and daily timetable, ported from legacy upsc_planner.py and
upsc_scheduler.py.

Priorities: 1 overdue revisions, 2 low-confidence topics, 3 weak subjects,
4 pending revisions, 5 "record your first activity".
"""

from datetime import date, datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.upsc.analytics import WEAK_PERCENT, analytics_summary, today


def build_study_plan(
    session: Session, user_id: int, on: date | None = None, limit: int = 10
) -> dict[str, Any]:
    on = on or today()
    data = analytics_summary(session, user_id, on)
    tasks: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()

    def add(priority: int, kind: str, subject: str, topic: str, reason: str) -> None:
        if (kind, subject, topic) in seen:
            return
        seen.add((kind, subject, topic))
        tasks.append(
            {"priority": priority, "type": kind, "subject": subject, "topic": topic,
             "reason": reason}
        )  # fmt: skip

    for item in data["low_confidence_topics"]:
        add(
            2, "focused_study", item["subject"], item["topic"],
            f"Low confidence: {item['confidence']}/5",
        )  # fmt: skip
    for item in data["subjects"]:
        accuracy = item["accuracy_percent"]
        if accuracy is not None and accuracy < WEAK_PERCENT:
            add(3, "subject_practice", item["subject"], "Targeted practice",
                "Recorded accuracy below 60%")  # fmt: skip

    revisions = data["revisions"]
    if revisions["overdue"]:
        add(1, "revision", "All subjects", "Overdue revisions",
            f"{revisions['overdue']} overdue revisions need attention")  # fmt: skip
    elif revisions["pending"]:
        add(4, "revision", "All subjects", "Scheduled revisions",
            f"{revisions['pending']} pending revisions")  # fmt: skip

    if not tasks:
        add(5, "setup", "UPSC", "Record your first study activity",
            "Not enough recorded learning data for personalized recommendations")  # fmt: skip

    tasks.sort(key=lambda t: (t["priority"], t["subject"], t["topic"]))
    return {
        "date": on.isoformat(),
        "tasks": tasks[:limit],
        "personalized": bool(
            data["practice"]["attempts"]
            or data["topics"]["total"]
            or revisions["pending"]
            or revisions["completed"]
        ),
        "summary": {
            "practice_attempts": data["practice"]["attempts"],
            "topics_tracked": data["topics"]["total"],
            "pending_revisions": revisions["pending"],
            "overdue_revisions": revisions["overdue"],
        },
    }


def build_daily_schedule(
    session: Session,
    user_id: int,
    on: date | None = None,
    start_time: str = "06:00",
    study_minutes: int = 180,
    break_minutes: int = 10,
) -> dict[str, Any]:
    """Split study time across plan tasks, weighted by priority (higher priority = more time)."""
    start = datetime.strptime(start_time, "%H:%M")
    plan = build_study_plan(session, user_id, on)
    tasks = plan["tasks"]

    weights = [max(1, 6 - int(t["priority"])) for t in tasks]
    allocation = [study_minutes * w // sum(weights) for w in weights]
    for i in range(study_minutes - sum(allocation)):
        allocation[i % len(allocation)] += 1

    sessions: list[dict[str, Any]] = []
    clock = start
    for index, (task, minutes) in enumerate(zip(tasks, allocation, strict=True)):
        if minutes == 0:
            continue
        end = clock + timedelta(minutes=minutes)
        sessions.append(
            {
                "type": "study",
                "start": clock.strftime("%H:%M"),
                "end": end.strftime("%H:%M"),
                "minutes": minutes,
                "subject": task["subject"],
                "topic": task["topic"],
                "priority": task["priority"],
                "reason": task["reason"],
            }
        )
        clock = end
        if break_minutes and any(m > 0 for m in allocation[index + 1 :]):
            end = clock + timedelta(minutes=break_minutes)
            sessions.append(
                {
                    "type": "break",
                    "start": clock.strftime("%H:%M"),
                    "end": end.strftime("%H:%M"),
                    "minutes": break_minutes,
                }
            )
            clock = end

    return {
        "date": plan["date"],
        "personalized": plan["personalized"],
        "sessions": sessions,
        "total_study_minutes": sum(s["minutes"] for s in sessions if s["type"] == "study"),
        "total_break_minutes": sum(s["minutes"] for s in sessions if s["type"] == "break"),
    }
