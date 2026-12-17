"""Fact and data bank endpoints (/api/d/upsc/facts)."""

from typing import Annotated

import httpx
from fastapi import APIRouter, Query

from app.deps import CurrentUser, DbSession
from app.depts.upsc import clock, facts
from app.depts.upsc.records import DEPARTMENT, _items
from app.models import DepartmentItem

router = APIRouter(prefix="/facts")  # mounted under /api/d/upsc by the UPSC router


@router.get("/changes")
def changes(
    session: DbSession,
    user: CurrentUser,
    indicator: Annotated[str | None, Query(max_length=200)] = None,
    geo: Annotated[str | None, Query(max_length=80)] = None,
) -> list[facts.Series]:
    """Per indicator and geography: each period's change from the one before."""
    groups: dict[tuple[str, str], list[facts.Fact]] = {}
    for row in _items(session, user, "fact"):
        fact = facts.Fact.model_validate(row.data)
        if indicator and fact.indicator.casefold() != indicator.casefold():
            continue
        if geo and fact.geo.casefold() != geo.casefold():
            continue
        groups.setdefault((fact.indicator.casefold(), fact.geo.casefold()), []).append(fact)
    out: list[facts.Series] = []
    for rows in groups.values():
        by_period = {f.period: f for f in rows}  # one value per period (last one wins)
        points = facts.build_series([(p, f.value) for p, f in by_period.items()])
        out.append(
            facts.Series(
                indicator=rows[0].indicator,
                geo=rows[0].geo,
                unit=rows[0].unit,
                verified=all(f.verified for f in by_period.values()),
                points=points,
            )
        )
    return sorted(out, key=lambda s: (s.indicator.casefold(), s.geo.casefold()))


@router.post("/refresh")
def refresh(session: DbSession, user: CurrentUser) -> facts.RefreshResult:
    """Pull World Bank indicators for India (keyless), at most once a day per indicator.

    MoSPI CPI/IIP/WPI are not pulled yet: their response shape is not verified, so nothing is
    guessed. Type those in by hand with their source.
    """
    today = clock.today()
    existing = [facts.Fact.model_validate(r.data) for r in _items(session, user, "fact")]
    created = skipped = 0
    already: list[str] = []
    errors: list[str] = []
    geo = "IND"
    geo_name = facts.GEO_NAMES[geo]
    session.commit()  # no transaction open across the network calls
    with facts.http_client() as client:
        for code, label, unit in facts.WORLD_BANK_INDICATORS:
            mine = [f for f in existing if f.origin == "world_bank" and f.indicator == label]
            if any(f.retrieved_on == today for f in mine):
                already.append(label)
                continue
            try:
                rows = facts.fetch_world_bank(client, code, geo)
            except (httpx.HTTPError, ValueError) as error:
                errors.append(f"{label}: could not be fetched ({type(error).__name__})")
                continue
            have = {f.period for f in mine if f.geo == geo_name}
            for period, value in rows:
                if period in have:
                    skipped += 1
                    continue
                fact = facts.Fact(
                    indicator=label,
                    value=value,
                    unit=unit,
                    period=period,
                    geo=geo_name,
                    source=facts.WORLD_BANK_SOURCE,
                    source_url=facts.WORLD_BANK_URL.format(geo=geo, code=code),
                    retrieved_on=today,
                    verified=True,
                    origin="world_bank",
                )
                session.add(
                    DepartmentItem(
                        user_id=user.id,
                        department_id=DEPARTMENT,
                        kind="fact",
                        title=f"{label} {period} ({geo_name})"[:300],
                        data=fact.model_dump(mode="json"),
                        status="open",
                    )
                )
                created += 1
    session.commit()
    return facts.RefreshResult(
        created=created,
        skipped=skipped,
        already_today=already,
        errors=errors,
        note="World Bank indicators only. MoSPI is not pulled yet; add those by hand with source.",
    )
