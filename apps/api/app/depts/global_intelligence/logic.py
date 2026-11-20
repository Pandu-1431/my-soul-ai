"""Pure helpers for the radar: keyword matching and the no-AI brief."""

import re
from collections.abc import Iterable, Sequence

from app.depts.global_intelligence.schemas import BriefSource
from app.depts.newspaper.feeds import FEED_LABELS, FeedItem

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
        label = FEED_LABELS.get(source.origin, source.origin)
        lines.append(f"- [S{index}] {escape_markdown(source.title)} ({label})")
    background = sources[matched:]
    if background:
        lines += ["", "Background reading:"]
        for index, source in enumerate(background, matched + 1):
            lines.append(f"- [S{index}] {escape_markdown(source.title)} ({source.origin})")
    return "\n".join(lines)
