"""Content-calendar maths: IST weeks, cadence gaps, pillar mix, at-risk posts, back-planning."""

from collections import Counter
from collections.abc import Sequence
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from app.depts.creative.schemas import (
    AtRisk,
    BrandKit,
    CadenceGap,
    Channel,
    Consistency,
    ObservanceOut,
    PillarMix,
    Post,
    PostFormat,
    Stage,
)

IST = ZoneInfo("Asia/Kolkata")
AT_RISK_WINDOW = timedelta(hours=48)
AT_RISK_STAGES: frozenset[Stage] = frozenset({"idea", "brief", "draft"})
PILLAR_WINDOW = timedelta(days=30)
PILLAR_TOLERANCE = 10.0  # percentage points
LEAD_DAYS: dict[PostFormat, int] = {
    "poster": 5,
    "video": 10,
    "carousel": 4,
    "caption": 1,
    "certificate_batch": 3,
}

# Fixed-date observances (festivals move each year; the owner adds those from the DoPT list).
FIXED_OBSERVANCES: tuple[tuple[int, int, str], ...] = (
    (1, 12, "National Youth Day"),
    (1, 25, "National Voters' Day"),
    (1, 26, "Republic Day"),
    (3, 8, "International Women's Day"),
    (6, 5, "World Environment Day"),
    (8, 15, "Independence Day"),
    (9, 5, "Teachers' Day"),
    (10, 2, "Gandhi Jayanti"),
    (11, 14, "Children's Day"),
    (11, 26, "Constitution Day"),
    (12, 3, "International Day of Persons with Disabilities"),
    (12, 5, "International Volunteer Day"),
)

# One record = (item id, title, post data, publish time).
Entry = tuple[int, str, Post, datetime | None]


def local_date(moment: datetime) -> date:
    return moment.astimezone(IST).date()


def week_start(day: date) -> date:
    """Monday of the ISO week (weeks start Monday 00:00 IST)."""
    return day - timedelta(days=day.weekday())


def week_starts(start: date, end: date) -> list[date]:
    first, last = week_start(start), week_start(end)
    return [first + timedelta(weeks=i) for i in range((last - first).days // 7 + 1)]


def cadence_gap(target: int, posts: Sequence[Post]) -> int:
    """max(0, target − posts that are past the idea stage)."""
    return max(0, target - sum(1 for p in posts if p.stage != "idea"))


def cadence(
    entries: Sequence[Entry], weeks: Sequence[date], targets: dict[Channel, int]
) -> tuple[list[CadenceGap], Consistency]:
    gaps: list[CadenceGap] = []
    weeks_met = 0
    for week in weeks:
        in_week = [e for e in entries if e[3] is not None and week_start(local_date(e[3])) == week]
        met = True
        for channel, target in targets.items():
            posts = [e[2] for e in in_week if e[2].channel == channel]
            gap = cadence_gap(target, posts)
            if gap:
                met = False
                gaps.append(
                    CadenceGap(
                        week_start=week,
                        channel=channel,
                        target=target,
                        count=target - gap,
                        gap=gap,
                    )
                )
        weeks_met += met
    active = any(targets.values())
    share = round(weeks_met / len(weeks), 2) if active and weeks else None
    return gaps, Consistency(weeks_met=weeks_met if active else 0, weeks=len(weeks), share=share)


def pillar_mix(entries: Sequence[Entry], kit: BrandKit | None, now: datetime) -> list[PillarMix]:
    """Share of posts per pillar over the last 30 days; flagged when > 10 pp off target."""
    recent = [e[2] for e in entries if e[3] is not None and now - PILLAR_WINDOW <= e[3] <= now]
    counts = Counter(p.pillar or "(none)" for p in recent)
    targets = {p.name: p.target_share for p in kit.pillars} if kit else {}
    total = len(recent)
    mix: list[PillarMix] = []
    for name in [*targets, *sorted(set(counts) - set(targets))]:
        count = counts.get(name, 0)
        share = round(count / total * 100, 1) if total else 0.0
        target = targets.get(name)
        deviation = round(share - target, 1) if target is not None and total else None
        mix.append(
            PillarMix(
                pillar=name,
                target=target,
                count=count,
                share=share,
                deviation=deviation,
                flagged=deviation is not None and abs(deviation) > PILLAR_TOLERANCE,
            )
        )
    return mix


def is_at_risk(post: Post, due_at: datetime | None, now: datetime) -> bool:
    """Due within 48 h (or overdue) and still an idea, brief or draft."""
    return due_at is not None and post.stage in AT_RISK_STAGES and due_at - now <= AT_RISK_WINDOW


def at_risk(entries: Sequence[Entry], now: datetime) -> list[AtRisk]:
    return [
        AtRisk(id=i, title=title, stage=post.stage, due_at=due)
        for i, title, post, due in sorted(entries, key=lambda e: e[3] or now)
        if due is not None and is_at_risk(post, due, now)
    ]


def brief_due(publish_at: datetime, fmt: PostFormat) -> date:
    """Back-planned brief date = publish date − lead days."""
    return local_date(publish_at) - timedelta(days=LEAD_DAYS[fmt])


def observances(
    start: date, end: date, owner: Sequence[tuple[date, str]] = ()
) -> list[ObservanceOut]:
    found = [ObservanceOut(date=d, name=name, source="owner") for d, name in owner]
    for year in range(start.year, end.year + 1):
        for month, day, name in FIXED_OBSERVANCES:
            found.append(ObservanceOut(date=date(year, month, day), name=name, source="fixed"))
    return sorted((o for o in found if start <= o.date <= end), key=lambda o: (o.date, o.name))


def month_bounds(month: str) -> tuple[date, date]:
    year, mon = (int(x) for x in month.split("-"))
    first = date(year, mon, 1)
    nxt = date(year + mon // 12, mon % 12 + 1, 1)
    return first, nxt - timedelta(days=1)
