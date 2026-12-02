"""GS4 case-study lab endpoints (/api/d/upsc/cases)."""

from fastapi import APIRouter, HTTPException, status

from app.deps import CurrentUser, DbSession
from app.depts import kit
from app.depts.upsc import cases
from app.depts.upsc.records import _item_of_kind

router = APIRouter(prefix="/cases")  # mounted under /api/d/upsc by the UPSC router


@router.get("/framework")
def framework() -> cases.Framework:
    return cases.FRAMEWORK


@router.post("/{item_id}/review")
def review(item_id: int, session: DbSession, user: CurrentUser) -> cases.CaseReview:
    """Rule checks always; plus an examiner's critique when a real AI is connected. The result
    is saved on the case so progress shows over time."""
    item = _item_of_kind(session, user, item_id, "case_study")
    case = cases.CaseStudy.model_validate(item.data)
    if not (case.scenario.strip() or case.dilemma.strip()):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Write the scenario or dilemma first"
        )
    checks = cases.rule_checks(case)
    score = round(sum(c.passed for c in checks) / len(checks), 3)
    body = case.model_dump(mode="json", exclude={"score", "passed", "ai_feedback", "reviewed_with"})
    reply = kit.ask_ai(session, cases.EXAMINER, f"Case and analysis (JSON):\n{body}")
    feedback = reply.text if reply.connected else None
    case.score = score
    case.passed = [c.name for c in checks if c.passed]
    case.ai_feedback = feedback
    case.reviewed_with = "rules+ai" if feedback else "rules"
    item.data = case.model_dump(mode="json")
    session.commit()
    return cases.CaseReview(
        score=score, checks=checks, ai_feedback=feedback, reviewed_with=case.reviewed_with
    )
