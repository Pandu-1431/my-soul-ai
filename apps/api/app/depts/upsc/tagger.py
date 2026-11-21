"""Deterministic keyword tagger: text -> official syllabus node codes.

Reusable by other departments (e.g. the newspaper's current-affairs notes):

    from app.depts.upsc.tagger import tag_text
    tag_text("RBI keeps the repo rate unchanged to fight inflation", papers=["GS3"])

Score of a node = number of its keywords found in the text (each keyword, single
word or phrase, counts once; matching is case-insensitive on whole words, with a
simple plural fold). The top `limit` nodes with score >= `min_score` are returned,
ties broken by code, so the same input always gives the same output.
"""

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from app.depts.upsc.syllabus import bundled_nodes

MIN_SCORE = 2
LIMIT = 3
_WORD = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")


@dataclass(frozen=True)
class NodeKeywords:
    code: str
    keywords: Sequence[str]


@dataclass(frozen=True)
class TagMatch:
    code: str
    score: int
    matched: tuple[str, ...]


def _fold(word: str) -> str:
    word = word.removesuffix("'s")
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def normalize(text: str) -> str:
    """Lower-case, folded words joined by single spaces (padded for phrase search)."""
    return " " + " ".join(_fold(w) for w in _WORD.findall(text.lower())) + " "


def keyword_hits(text: str, keywords: Iterable[str]) -> tuple[str, ...]:
    """The distinct keywords (as given) that occur in `text`."""
    haystack = normalize(text)
    hits: list[str] = []
    seen: set[str] = set()
    for keyword in keywords:
        needle = normalize(keyword)
        if needle.strip() and needle not in seen and needle in haystack:
            seen.add(needle)
            hits.append(keyword)
    return tuple(hits)


def score_nodes(
    text: str, nodes: Iterable[NodeKeywords], min_score: int = MIN_SCORE, limit: int = LIMIT
) -> list[TagMatch]:
    matches = [
        TagMatch(node.code, len(hits), hits)
        for node in nodes
        if len(hits := keyword_hits(text, node.keywords)) >= min_score
    ]
    matches.sort(key=lambda m: (-m.score, m.code))
    return matches[:limit]


def tag(
    text: str, nodes: Iterable[NodeKeywords], min_score: int = MIN_SCORE, limit: int = LIMIT
) -> list[str]:
    """Node codes for `text` (best first); empty when nothing scores >= min_score."""
    return [m.code for m in score_nodes(text, nodes, min_score, limit)]


def tag_text(
    text: str,
    papers: Iterable[str] | None = None,
    min_score: int = MIN_SCORE,
    limit: int = LIMIT,
) -> list[str]:
    """Tag against the bundled official syllabus, optionally limited to some papers."""
    wanted = set(papers) if papers is not None else None
    nodes = [
        NodeKeywords(n.code, n.keywords)
        for n in bundled_nodes()
        if wanted is None or n.paper in wanted
    ]
    return tag(text, nodes, min_score, limit)
