"""Sociology optional studio endpoints (/api/d/upsc/sociology)."""

from fastapi import APIRouter, HTTPException, status

from app.deps import CurrentUser, DbSession
from app.depts import kit
from app.depts.upsc import sociology as soc
from app.depts.upsc.records import DEPARTMENT
from app.models import DepartmentItem

router = APIRouter(prefix="/sociology")  # mounted under /api/d/upsc by the UPSC router


@router.post("/seed")
def seed(session: DbSession, user: CurrentUser) -> soc.SeedOut:
    """Add the starter thinkers you don't have yet. Never changes a thinker you already have."""
    have = {str(r.data.get("name", "")).casefold() for r in soc.thinkers_of(session, user)}
    created = 0
    for thinker in soc.seed_thinkers():
        if thinker.name.casefold() in have:
            continue
        session.add(
            DepartmentItem(
                user_id=user.id,
                department_id=DEPARTMENT,
                kind="thinker",
                title=thinker.name,
                data=thinker.model_dump(mode="json"),
                status="open",
            )
        )
        created += 1
    session.commit()
    return soc.SeedOut(created=created, existing=len(have), note=soc.seed_note())


@router.get("/overlap")
def overlap(session: DbSession, user: CurrentUser) -> list[soc.OverlapRow]:
    """Where each thinker appears in the Sociology papers and in GS1 (overlap credit)."""
    return soc.overlap(session, user)


@router.post("/drill")
def drill(body: soc.DrillIn, session: DbSession, user: CurrentUser) -> soc.DrillCard:
    """A concept-to-Indian-example question: the one you ask for, else your least-practised."""
    if body.thinker_id is not None:
        row, thinker = soc.get_thinker(session, user, body.thinker_id)
        concept = body.concept or (thinker.concepts[0] if thinker.concepts else "")
        if concept not in thinker.concepts:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Concept not found")
        chosen = (row, thinker, concept)
    else:
        pairs = [(r, soc.Thinker.model_validate(r.data)) for r in soc.thinkers_of(session, user)]
        found = soc.pick(pairs, soc.drill_counts(session, user))
        if found is None:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND, "No thinkers yet: load the starter set first"
            )
        chosen = found
    row, thinker, concept = chosen
    asked = soc.ai_question(session, thinker, concept)
    return soc.DrillCard(
        thinker_id=row.id,
        thinker=thinker.name,
        concept=concept,
        question=asked or soc.default_question(thinker, concept),
        hints=thinker.indian_examples,
        made_by="ai" if asked else "rule_based",
    )


@router.post("/check")
def check(body: soc.DrillAnswer, session: DbSession, user: CurrentUser) -> soc.DrillResult:
    """Check an answer: four rule checks always, plus an examiner's view with a real AI."""
    row, thinker = soc.get_thinker(session, user, body.thinker_id)
    if body.concept not in thinker.concepts:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Concept not found")
    checks = soc.rule_checks(thinker, body.concept, body.answer)
    score = round(sum(c.passed for c in checks) / len(checks), 3)
    reply = kit.ask_ai(
        session,
        soc.EXAMINER,
        f"Thinker: {thinker.name}\nConcept: {body.concept}\nLearner's answer:\n{body.answer}",
    )
    feedback = reply.text if reply.connected else None
    record = soc.DrillRecord(
        thinker_id=row.id,
        concept=body.concept,
        answer=body.answer,
        score=score,
        passed=[c.name for c in checks if c.passed],
        ai_feedback=feedback,
    )
    item = DepartmentItem(
        user_id=user.id,
        department_id=DEPARTMENT,
        kind="sociology_drill",
        title=f"{thinker.name}: {body.concept}"[:300],
        data=record.model_dump(mode="json"),
        status="done",
    )
    session.add(item)
    session.commit()
    return soc.DrillResult(item_id=item.id, score=score, checks=checks, ai_feedback=feedback)
