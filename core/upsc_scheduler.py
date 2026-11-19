"""Offline daily UPSC scheduling for MY SOUL AI."""
from datetime import datetime, timedelta
from core.upsc_planner import build_study_plan


def build_daily_schedule(
    db_path=None,
    today=None,
    start_time="06:00",
    study_minutes=180,
    break_minutes=10
):
    if (
        not isinstance(study_minutes, int)
        or isinstance(study_minutes, bool)
        or not 30 <= study_minutes <= 720
    ):
        raise ValueError(
            "study_minutes must be 30 to 720"
        )

    if (
        not isinstance(break_minutes, int)
        or isinstance(break_minutes, bool)
        or not 0 <= break_minutes <= 60
    ):
        raise ValueError(
            "break_minutes must be 0 to 60"
        )

    try:
        start = datetime.strptime(
            start_time, "%H:%M"
        )
        if start.strftime("%H:%M") != start_time:
            raise ValueError()
    except (TypeError, ValueError):
        raise ValueError(
            "start_time must be HH:MM"
        )

    plan = build_study_plan(
        db_path=db_path,
        today=today
    )

    tasks = plan["tasks"]

    if not tasks:
        return {
            "date": plan["date"],
            "personalized": plan["personalized"],
            "sessions": [],
            "total_study_minutes": 0
        }

    weights = [
        max(1, 6 - int(task["priority"]))
        for task in tasks
    ]

    total_weight = sum(weights)

    allocation = [
        study_minutes * w // total_weight
        for w in weights
    ]

    remainder = study_minutes - sum(allocation)

    for i in range(remainder):
        allocation[i % len(allocation)] += 1

    sessions = []
    clock = start

    for index, (task, minutes) in enumerate(
        zip(tasks, allocation)
    ):
        if minutes == 0:
            continue

        end = clock + timedelta(minutes=minutes)

        sessions.append({
            "type": "study",
            "start": clock.strftime("%H:%M"),
            "end": end.strftime("%H:%M"),
            "minutes": minutes,
            "subject": task["subject"],
            "topic": task["topic"],
            "priority": task["priority"],
            "reason": task["reason"]
        })

        clock = end

        if (
            break_minutes
            and index < len(tasks) - 1
            and any(
                x > 0
                for x in allocation[index + 1:]
            )
        ):
            end = clock + timedelta(
                minutes=break_minutes
            )

            sessions.append({
                "type": "break",
                "start": clock.strftime("%H:%M"),
                "end": end.strftime("%H:%M"),
                "minutes": break_minutes
            })

            clock = end

    return {
        "date": plan["date"],
        "personalized": plan["personalized"],
        "sessions": sessions,
        "total_study_minutes": sum(
            s["minutes"]
            for s in sessions
            if s["type"] == "study"
        ),
        "total_break_minutes": sum(
            s["minutes"]
            for s in sessions
            if s["type"] == "break"
        )
    }
