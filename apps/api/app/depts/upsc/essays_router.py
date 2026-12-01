"""Essay planner endpoints (/api/d/upsc/essays)."""

from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.deps import CurrentUser, DbSession
from app.depts import kit
from app.depts.upsc import clock, essays, logic
from app.depts.upsc.mentor_router import _exam_dates
from app.depts.upsc.records import _item_of_kind, _items

router = APIRouter(prefix="/essays")  # mounted under /api/d/upsc by the UPSC router
TARGET_PER_WEEK = {"mains_sprint": 1}  # the spec: one essay a week in the Mains sprint
MAX_SUGGESTIONS = 3


@router.get("/weekly")
def weekly(session: DbSession, user: CurrentUser) -> essays.Weekly:
    """This week's essay target, how many you planned, and unplanned PYQ essay topics."""
    today = clock.today()
    prelims, mains = _exam_dates(session, user)
    phase = logic.phase_for(today, prelims, mains)
    week_start = today - timedelta(days=today.weekday())  # Monday
    plans = _items(session, user, "essay_plan")
    planned = sum(1 for p in plans if clock.today(p.created_at) >= week_start)
    target = TARGET_PER_WEEK.get(phase.key, 0)
    done_topics = {str(p.data.get("topic", "")).casefold() for p in plans} | {
        p.title.casefold() for p in plans
    }
    topics = [
        essays.SuggestedTopic(pyq_id=q.id, topic=q.title, year=q.data.get("year"))
        for q in sorted(_items(session, user, "pyq"), key=lambda q: -int(q.data.get("year", 0)))
        if q.data.get("paper") == "Essay" and q.title.casefold() not in done_topics
    ][:MAX_SUGGESTIONS]
    note = (
        f"One essay a week in the {phase.name} phase."
        if target
        else f"No weekly target in the {phase.name} phase; plan essays whenever you like."
    )
    return essays.Weekly(
        phase=phase.key,
        phase_name=phase.name,
        target_per_week=target,
        planned_this_week=planned,
        due=planned < target,
        week_start=week_start.isoformat(),
        suggested_topics=topics,
        note=note,
    )


@router.get("/{item_id}/budget")
def budget(
    item_id: int,
    session: DbSession,
    user: CurrentUser,
    words: Annotated[int, Query(ge=800, le=1500)] = 1100,
    minutes: Annotated[int, Query(ge=60, le=120)] = 90,
) -> essays.Budget:
    """Words per section and minutes for the plan (Mains: 2 essays in 3 hours, 1000-1200 words)."""
    plan = essays.EssayPlan.model_validate(_item_of_kind(session, user, item_id, "essay_plan").data)
    return essays.budget(plan, words, minutes)


@router.post("/{item_id}/review")
def review(item_id: int, session: DbSession, user: CurrentUser) -> essays.EssayReview:
    """Rule checks, unused dimensions, and (with a real AI) an examiner's critique."""
    item = _item_of_kind(session, user, item_id, "essay_plan")
    plan = essays.EssayPlan.model_validate(item.data)
    if not (plan.topic.strip() or plan.thesis.strip()):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Write the topic or thesis first"
        )
    checks = essays.rule_checks(plan)
    score = round(sum(c.passed for c in checks) / len(checks), 3)
    body = plan.model_dump(mode="json", exclude={"score", "passed", "ai_feedback", "reviewed_with"})
    reply = kit.ask_ai(session, essays.EXAMINER, f"Essay plan (JSON):\n{body}")
    feedback = reply.text if reply.connected else None
    plan.score = score
    plan.passed = [c.name for c in checks if c.passed]
    plan.ai_feedback = feedback
    plan.reviewed_with = "rules+ai" if feedback else "rules"
    item.data = plan.model_dump(mode="json")
    session.commit()
    return essays.EssayReview(
        score=score,
        checks=checks,
        unused_dimensions=essays.unused_dimensions(plan),
        ai_feedback=feedback,
        reviewed_with=plan.reviewed_with,
    )
