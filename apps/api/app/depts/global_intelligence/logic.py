"""Pure helpers for the radar: keyword matching and the no-AI brief."""

import math
import re
from collections.abc import Iterable, Sequence
from datetime import date

from app.depts.global_intelligence.schemas import BriefSource
from app.depts.global_intelligence.sources import LABELS
from app.depts.newspaper.feeds import FeedItem

MAX_MATCHED = 12


_MARKDOWN_SPECIAL = re.compile(r"([\\`*_{}\[\]()<>#+!|~])")


def escape_markdown(text: str) -> str:
    """Show untrusted headline text literally (no links, images or formatting)."""
    return _MARKDOWN_SPECIAL.sub(r"\\\1", text)


def keyword_pattern(keywords: Sequence[str]) -> re.Pattern[str]:
    """Case-insensitive whole-word match for any keyword. Multi-word keywords match
    any run of whitespace between their words; 'AI' does not match 'said' or 'AIs'."""
    alternatives = [r"\s+".join(re.escape(part) for part in k.split()) for k in keywords]
    return re.compile(r"(?<!\w)(?:" + "|".join(alternatives) + r")(?!\w)", re.IGNORECASE)


def match_items(
    items: Iterable[tuple[str, FeedItem]], keywords: Sequence[str], limit: int = MAX_MATCHED
) -> list[tuple[str, FeedItem]]:
    """(feed, item) pairs whose title or description mentions a keyword; one per link."""
    pattern = keyword_pattern(keywords)
    found: list[tuple[str, FeedItem]] = []
    links: set[str] = set()
    for feed, item in items:
        if item.link in links:
            continue
        if pattern.search(item.title) or pattern.search(item.description):
            links.add(item.link)
            found.append((feed, item))
            if len(found) >= limit:
                break
    return found


def fallback_brief(sources: Sequence[BriefSource], matched: int, reason: str) -> str:
    """The brief written without AI: matched headlines as a bulleted list, clearly labelled."""
    lines = [f"**Not AI-written** ({reason}). Matched headlines, unanalysed:", ""]
    if matched == 0:
        lines.append("- No feed headline matched the keywords.")
    for index, source in enumerate(sources[:matched], 1):
        label = LABELS.get(source.origin, source.origin)
        lines.append(f"- [S{index}] {escape_markdown(source.title)} ({label})")
    background = sources[matched:]
    if background:
        lines += ["", "Background reading:"]
        for index, source in enumerate(background, matched + 1):
            lines.append(f"- [S{index}] {escape_markdown(source.title)} ({source.origin})")
    return "\n".join(lines)


# Signals, radar and forecasts (M9b P1-4)


def decay(age_hours: float, half_life_hours: float = 24.0) -> float:
    return float(0.5 ** (max(age_hours, 0.0) / half_life_hours))


def hn_score(points: int, comments: int, age_hours: float) -> float:
    """(log10(1 + points) + 0.5 * log10(1 + comments)) * 0.5 ** (age_h / 24)."""
    base = math.log10(1 + max(points, 0)) + 0.5 * math.log10(1 + max(comments, 0))
    return base * decay(age_hours)


def gh_score(stars: int, forks: int, age_hours: float) -> float:
    """Same shape as the HN score with a one-week half-life (repos rise slowly)."""
    base = math.log10(1 + max(stars, 0)) + 0.5 * math.log10(1 + max(forks, 0))
    return base * decay(age_hours, 24 * 7)


def hf_score(upvotes: int, age_hours: float) -> float:
    return math.log10(1 + max(upvotes, 0)) * decay(age_hours)


def rss_score(age_hours: float | None) -> float:
    """A matched headline scores 1, halving every day; undated headlines score 0.5."""
    return 0.5 if age_hours is None else decay(age_hours)


STALE_DAYS = 90


def is_stale(last_reviewed: date, today: date) -> bool:
    """A blip is stale when today - last_reviewed > 90 days."""
    return (today - last_reviewed).days > STALE_DAYS


def brier(pairs: Sequence[tuple[float, int]]) -> float | None:
    """mean((p - o) ** 2); None without resolved forecasts."""
    if not pairs:
        return None
    return sum((p - o) ** 2 for p, o in pairs) / len(pairs)


def calibration_bin(p: float) -> int:
    """10% bins: 0.0-0.1 -> 0 ... 0.9-1.0 -> 9."""
    return min(int(math.floor(p * 10 + 1e-9)), 9)
