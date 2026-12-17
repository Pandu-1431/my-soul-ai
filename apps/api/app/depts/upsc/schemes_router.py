"""Scheme registry endpoints (/api/d/upsc/schemes)."""

from fastapi import APIRouter, HTTPException, status

from app.deps import CurrentUser, DbSession
from app.depts import kit
from app.depts.upsc import schemes
from app.depts.upsc.records import _item_of_kind, _items

router = APIRouter(prefix="/schemes")  # mounted under /api/d/upsc by the UPSC router
DRAFT_NOTE_AI = "Drafted by AI from your text only. Every fact is unverified until you check it."
DRAFT_NOTE_BLANK = "Built without AI: a blank template to fill in from the official source."


def _blank() -> schemes.Draft:
    return schemes.Draft(
        title="", data=schemes.Scheme(), made_by="blank_template", note=DRAFT_NOTE_BLANK
    )


def _load(session: DbSession, user: CurrentUser, item_id: int) -> tuple[str, schemes.Scheme]:
    item = _item_of_kind(session, user, item_id, "scheme")
    return item.title, schemes.Scheme.model_validate(item.data)


@router.get("/template")
def template() -> schemes.Scheme:
    """A blank scheme card."""
    return schemes.Scheme()


@router.post("/draft")
def draft(body: schemes.DraftIn, session: DbSession, user: CurrentUser) -> schemes.Draft:
    """Draft a card from pasted PIB text. Not saved. With no real AI, a blank template.
    AI facts are never marked verified."""
    card = kit.ask_ai_json(session, schemes.DRAFT_SYSTEM, f"Text:\n{body.text}", schemes.AiCard)
    if card is None:
        return _blank()
    try:
        data = schemes.Scheme.model_validate(card.model_dump(mode="json", exclude={"title"}))
    except ValueError:
        return _blank()
    source = body.source or "Pasted text (AI draft)"
    data.provenance = {
        key: schemes.Provenance(source=source, source_url=body.source_url, verified=False)
        for key in schemes.fact_values(data)
    }
    return schemes.Draft(title=card.title, data=data, made_by="ai", note=DRAFT_NOTE_AI)


@router.get("/registry")
def registry(session: DbSession, user: CurrentUser) -> schemes.Registry:
    """All scheme cards with completeness and how many facts are still unverified."""
    rows: list[schemes.RegistryRow] = []
    by_type: dict[str, int] = {}
    for item in _items(session, user, "scheme"):
        s = schemes.Scheme.model_validate(item.data)
        r = schemes.review(s)
        key = s.scheme_type or "unset"
        by_type[key] = by_type.get(key, 0) + 1
        rows.append(
            schemes.RegistryRow(
                id=item.id,
                name=item.title,
                scheme_type=s.scheme_type,
                ministry=s.ministry,
                launch_year=s.launch_year,
                score=r.score,
                unverified=len(r.unverified),
            )
        )
    return schemes.Registry(
        total=len(rows),
        by_type=by_type,
        fully_verified=sum(1 for r in rows if r.unverified == 0),
        rows=rows,
    )


@router.get("/{item_id}/review")
def review(item_id: int, session: DbSession, user: CurrentUser) -> schemes.SchemeReview:
    return schemes.review(_load(session, user, item_id)[1])


@router.get("/{item_id}/funding")
def funding(item_id: int, session: DbSession, user: CurrentUser) -> schemes.FundingSplit:
    """Centre/State split of the recorded outlay."""
    _, s = _load(session, user, item_id)
    if s.outlay_crore is None or s.funding_centre_pct is None:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Record the outlay and the Centre's share first"
        )
    centre, state = schemes.split_funding(s.outlay_crore, s.funding_centre_pct)
    checked = {f.field: f.verified for f in schemes.fact_statuses(s)}
    return schemes.FundingSplit(
        outlay_crore=s.outlay_crore,
        centre_pct=s.funding_centre_pct,
        state_pct=round(100 - s.funding_centre_pct, 4),
        centre_crore=centre,
        state_crore=state,
        verified=bool(checked.get("outlay_crore") and checked.get("funding_centre_pct")),
    )


@router.get("/{item_id}/links")
def links(item_id: int, session: DbSession, user: CurrentUser) -> list[schemes.SchemeLink]:
    """Suggested GS2/GS3 syllabus lines for this scheme."""
    title, s = _load(session, user, item_id)
    return schemes.suggest_links(s, title)


@router.post("/{item_id}/critique")
def critique(item_id: int, session: DbSession, user: CurrentUser) -> dict[str, str | None]:
    """An AI mentor's view of the card (None without a real AI). Nothing is saved."""
    title, s = _load(session, user, item_id)
    reply = kit.ask_ai(session, schemes.EXAMINER, f"Scheme {title} (JSON):\n{s.model_dump_json()}")
    return {"ai_feedback": reply.text if reply.connected else None}
