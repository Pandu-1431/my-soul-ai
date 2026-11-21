"""/api/d/creative: drafts and AI writing, brand kits, briefs, designs and the content calendar."""

from datetime import UTC, date, datetime, timedelta
from typing import Annotated

from fastapi import HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import get_settings
from app.deps import CurrentUser, DbSession
from app.depts import kit
from app.depts.creative import brand, calendar, copy, logic, poster
from app.depts.creative.schemas import (
    BrandKit,
    BriefDue,
    CalendarOut,
    CheckOut,
    ContrastIn,
    ContrastOut,
    CreativeBrief,
    Design,
    Draft,
    FillIn,
    FillOut,
    GenerateIn,
    GenerateOut,
    IdeasAI,
    IdeasIn,
    IdeasOut,
    MatrixOut,
    Observance,
    Post,
    Template,
    VariantsAI,
    VariantsIn,
    VariantsOut,
    VoiceIn,
    VoiceOut,
    VoiceSuggestion,
    WeekOut,
)
from app.models import DepartmentItem, User

DEPT = "creative"
MAX_RANGE_DAYS = 366

router = kit.items_router(
    DEPT,
    {
        "draft": Draft,
        "template": Template,
        "brand_kit": BrandKit,
        "brief": CreativeBrief,
        "design": Design,
        "post": Post,
        "observance": Observance,
    },
)


def now() -> datetime:
    """Current time (replaceable in tests)."""
    return datetime.now(UTC)


def fallback_note() -> str:
    if get_settings().ai_provider == "mock":
        return "Mock AI is active, so this is a fill-in template."
    return "The AI is unavailable right now, so this is a fill-in template."


def load[M: BaseModel](
    session: Session, user: User, item_id: int, kind: str, model: type[M]
) -> tuple[DepartmentItem, M]:
    """The user's record of this kind, or 404."""
    item = kit.get_item(session, user, DEPT, item_id)
    if item.kind != kind:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"{kind.replace('_', ' ')} not found")
    return item, model.model_validate(item.data)


def optional_kit(session: Session, user: User, kit_id: int | None) -> BrandKit | None:
    """The user's brand kit, or None when unset, deleted or not theirs."""
    if kit_id is None:
        return None
    try:
        return load(session, user, kit_id, "brand_kit", BrandKit)[1]
    except HTTPException:
        return None


@router.post("/generate", name="creative_generate")
def generate(body: GenerateIn, session: DbSession, user: CurrentUser) -> GenerateOut:
    prompt = logic.prompt_for(body.format, body.tone, body.brief)
    answer = kit.ask_ai(session, logic.SYSTEM, prompt)
    connected = answer.connected and bool(answer.text.strip())
    if connected:
        text, note = answer.text.strip(), ""
    else:
        text = logic.mock_text(body.format, body.tone, body.brief)
        note = fallback_note()
    result = GenerateOut(text=text, connected=connected, note=note)
    if body.save:
        draft = Draft(format=body.format, tone=body.tone, brief=body.brief)
        item = DepartmentItem(
            user_id=user.id,
            department_id=DEPT,
            kind="draft",
            title=body.title or logic.default_title(body.format, body.brief),
            body=text,
            data=draft.model_dump(mode="json"),
            status="open",
        )
        session.add(item)
        session.commit()
        session.refresh(item)
        result.item = kit.ItemOut.model_validate(item)
    return result


# Brand kit


@router.post("/contrast", name="creative_contrast")
def contrast(body: ContrastIn) -> ContrastOut:
    return brand.contrast(body.fg, body.bg)


@router.get("/brand/{item_id}/matrix", name="creative_brand_matrix")
def brand_matrix(item_id: int, session: DbSession, user: CurrentUser) -> MatrixOut:
    _, kit_ = load(session, user, item_id, "brand_kit", BrandKit)
    return MatrixOut(
        cells=brand.matrix(kit_), type_scale=brand.type_scale(16, kit_.type_scale_ratio)
    )


@router.post("/brand/{item_id}/voice", name="creative_brand_voice")
def brand_voice(item_id: int, body: VoiceIn, session: DbSession, user: CurrentUser) -> VoiceOut:
    load(session, user, item_id, "brand_kit", BrandKit)
    found = kit.ask_ai_json(
        session, copy.VOICE_SYSTEM, copy.voice_prompt(body.samples), VoiceSuggestion
    )
    if found is None:
        return VoiceOut(connected=False, note="No suggestion: connect AI to analyse the voice.")
    return VoiceOut(**found.model_dump(), connected=True)


# Briefs


@router.post("/briefs/{item_id}/variants", name="creative_brief_variants")
def brief_variants(
    item_id: int, body: VariantsIn, session: DbSession, user: CurrentUser
) -> VariantsOut:
    item, brief = load(session, user, item_id, "brief", CreativeBrief)
    title = item.title
    kit_ = optional_kit(session, user, brief.brand_id)
    prompt = copy.variants_prompt(body.format, body.n, brief, kit_)
    found = kit.ask_ai_json(session, copy.BRIEF_SYSTEM, prompt, VariantsAI)
    if found is not None:
        result = VariantsOut(
            variants=[copy.finish(v, brief) for v in found.variants[: body.n]], connected=True
        )
    else:
        result = VariantsOut(
            variants=copy.mock_variants(brief, body.n), connected=False, note=fallback_note()
        )
    if body.save:
        for n, variant in enumerate(result.variants, 1):
            text = "\n\n".join(
                part
                for part in (
                    variant.headline,
                    variant.body,
                    variant.cta,
                    " ".join(variant.hashtags),
                )
                if part
            )
            draft = DepartmentItem(
                user_id=user.id,
                department_id=DEPT,
                kind="draft",
                title=f"{title} — variant {n}"[:300],
                body=text,
                data=Draft(
                    format=body.format, brief=brief.key_message, brief_id=item_id
                ).model_dump(mode="json"),
                status="open",
            )
            session.add(draft)
            session.flush()
            result.items.append(kit.ItemOut.model_validate(draft))
        session.commit()
    return result


# Designs


@router.post("/designs/fill", name="creative_design_fill")
def design_fill(body: FillIn, session: DbSession, user: CurrentUser) -> FillOut:
    _, brief = load(session, user, body.brief_id, "brief", CreativeBrief)
    kit_ = optional_kit(session, user, brief.brand_id)
    prompt = copy.fill_prompt(brief, body.template, kit_)
    found = kit.ask_ai_json(session, copy.BRIEF_SYSTEM, prompt, poster.FillAI)
    if found is not None:
        return FillOut(fields=poster.trim_fields(found), connected=True)
    return FillOut(fields=copy.mock_fill(brief), connected=False, note=fallback_note())


@router.post("/designs/{item_id}/check", name="creative_design_check")
def design_check(item_id: int, session: DbSession, user: CurrentUser) -> CheckOut:
    _, design = load(session, user, item_id, "design", Design)
    kit_ = optional_kit(session, user, design.brand_id)
    asset = None
    if design.image_asset_id is not None:
        try:
            asset_item = kit.get_item(session, user, DEPT, design.image_asset_id)
        except HTTPException:
            asset_item = None
        if asset_item is not None and asset_item.kind == "asset":
            asset = dict(asset_item.data)
    return poster.check(design, kit_, asset)


# Content calendar


@router.get("/calendar", name="creative_calendar")
def content_calendar(
    session: DbSession,
    user: CurrentUser,
    brand_id: int | None = None,
    start: Annotated[date | None, Query(alias="from")] = None,
    end: Annotated[date | None, Query(alias="to")] = None,
) -> CalendarOut:
    moment = now()
    start = start or calendar.week_start(calendar.local_date(moment))
    end = end or start + timedelta(days=27)
    if end < start or (end - start).days > MAX_RANGE_DAYS:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"'to' must be on or after 'from' and within {MAX_RANGE_DAYS} days",
        )
    kit_ = optional_kit(session, user, brand_id)
    if brand_id is not None and kit_ is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "brand kit not found")

    items: list[tuple[DepartmentItem, Post]] = []
    for row in kit.list_items(session, user, DEPT, "post", limit=5000):
        post = Post.model_validate(row.data)
        if brand_id is None or post.brand_id == brand_id:
            items.append((row, post))
    entries: list[calendar.Entry] = [(r.id, r.title, p, r.due_at) for r, p in items]
    open_entries = [e for (r, _), e in zip(items, entries, strict=True) if r.status == "open"]

    weeks = calendar.week_starts(start, end)
    by_week: dict[date, list[kit.ItemOut]] = {w: [] for w in weeks}
    in_range: list[calendar.Entry] = []
    for row, post in sorted(items, key=lambda i: i[0].due_at or moment):
        if row.due_at is None:
            continue
        day = calendar.local_date(row.due_at)
        if start <= day <= end:
            by_week[calendar.week_start(day)].append(kit.ItemOut.model_validate(row))
            in_range.append((row.id, row.title, post, row.due_at))
    gaps, consistency = calendar.cadence(in_range, weeks, kit_.cadence if kit_ else {})

    owner: list[tuple[date, str]] = []
    for row in kit.list_items(session, user, DEPT, "observance", limit=500):
        obs = Observance.model_validate(row.data)
        if kit_ is None or not obs.brands or kit_.brand in obs.brands:
            owner.append((obs.date, row.title))

    return CalendarOut(
        start=start,
        end=end,
        weeks=[WeekOut(week_start=w, posts=by_week[w]) for w in weeks],
        unscheduled=[kit.ItemOut.model_validate(r) for r, _ in items if r.due_at is None],
        cadence_gaps=gaps,
        consistency=consistency,
        pillar_mix=calendar.pillar_mix(entries, kit_, moment),
        at_risk=calendar.at_risk(open_entries, moment),
        observances=calendar.observances(start, end, owner),
        brief_due=[
            BriefDue(post_id=i, brief_due=calendar.brief_due(due, p.format))
            for i, _, p, due in in_range
            if due is not None
        ],
    )


@router.post("/calendar/ideas", name="creative_calendar_ideas")
def calendar_ideas(body: IdeasIn, session: DbSession, user: CurrentUser) -> IdeasOut:
    """Suggestions only: nothing is saved until the owner ticks ideas in the UI."""
    _, kit_ = load(session, user, body.brand_id, "brand_kit", BrandKit)
    first, last = calendar.month_bounds(body.month)
    owner = [
        (Observance.model_validate(r.data).date, r.title)
        for r in kit.list_items(session, user, DEPT, "observance", limit=500)
    ]
    found = calendar.observances(first, last, owner)
    prompt = copy.ideas_prompt(kit_, body.month, body.n, found)
    answer = kit.ask_ai_json(session, copy.IDEAS_SYSTEM, prompt, IdeasAI)
    ideas = copy.in_month(answer.ideas, body.month)[: body.n] if answer else []
    if ideas:
        return IdeasOut(ideas=ideas, connected=True)
    return IdeasOut(
        ideas=copy.mock_ideas(kit_, found, body.n), connected=False, note=fallback_note()
    )
