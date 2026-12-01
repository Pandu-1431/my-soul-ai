"""The daily brief: one planned run per day built from the owner's own facts."""

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Approval, OrchestrationRun, UpscRevision, User
from app.orchestrator import runner
from app.orchestrator.planner import PlannedStep

KIND = "daily_brief"
MAX_REVISIONS = 10


def get_or_create(session: Session, user: User, today: date) -> OrchestrationRun:
    existing = session.scalar(
        select(OrchestrationRun)
        .where(
            OrchestrationRun.user_id == user.id,
            OrchestrationRun.options["kind"].astext == KIND,
            OrchestrationRun.options["date"].astext == today.isoformat(),
        )
        .order_by(OrchestrationRun.id)
    )
    if existing is not None:
        return existing

    due = list(
        session.scalars(
            select(UpscRevision)
            .where(
                UpscRevision.user_id == user.id,
                UpscRevision.completed.is_(False),
                UpscRevision.due_date <= today,
            )
            .order_by(UpscRevision.due_date)
            .limit(MAX_REVISIONS)
        )
    )
    pending = (
        session.scalar(
            select(func.count())
            .select_from(Approval)
            .where(Approval.user_id == user.id, Approval.status == "pending")
        )
        or 0
    )
    facts = [f"Pending approvals waiting for the owner: {pending}."]
    if due:
        listing = "; ".join(f"{r.subject} - {r.topic} (due {r.due_date.isoformat()})" for r in due)
        facts.append(f"UPSC revisions due or overdue: {listing}.")
    else:
        facts.append("No UPSC revisions are due.")
    context = " ".join(facts)

    steps = [
        PlannedStep(
            "progress",
            "Today's priorities",
            f"Using only these facts, name the 3 most important things for today. {context}",
            False,
        )
    ]
    if due:
        steps.append(
            PlannedStep(
                "upsc",
                "Revision for today",
                f"Order today's due UPSC revisions and say how long each needs. {context}",
                False,
            )
        )
    steps.append(
        PlannedStep(
            "daily_life",
            "Time-blocked day",
            f"Turn the priorities into a realistic time-blocked day with breaks. {context}",
            False,
        )
    )
    options: dict[str, object] = {
        "kind": KIND,
        "date": today.isoformat(),
        "research": False,
        "priority": "normal",
        "deadline": None,
        "departments": [],
        "template": None,
        "pause_between_steps": False,
    }
    return runner.create_run(
        session,
        user,
        f"Daily brief for {today.strftime('%A %d %B %Y')}",
        steps,
        "template",
        options,
    )
