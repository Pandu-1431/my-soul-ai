"""Pure helpers for the newspaper department (no DB, no network)."""

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from app.config import get_settings
from app.depts.newspaper.schemas import (
    MAX_NOTE_POINTS,
    NODE_CODE_PATTERN,
    AiAnalysis,
    AiNote,
    GsPaper,
)

_PAPERS: dict[str, GsPaper] = {
    "GS1": "GS1",
    "GSI": "GS1",
    "GS2": "GS2",
    "GSII": "GS2",
    "GS3": "GS3",
    "GSIII": "GS3",
    "GS4": "GS4",
    "GSIV": "GS4",
    "ESSAY": "Essay",
    "PRELIMS": "Prelims",
    "PRELIMINARY": "Prelims",
}
MAX_KEY_TERMS = 10


def india_zone() -> ZoneInfo:
    return ZoneInfo(get_settings().timezone)


def today() -> date:
    """Today's date in India (the app's timezone)."""
    return datetime.now(india_zone()).date()


def day_window(day: date) -> tuple[datetime, datetime]:
    """[start, end) of a calendar day in India, as aware datetimes."""
    start = datetime.combine(day, time.min, tzinfo=india_zone())
    return start, start + timedelta(days=1)


def normalise_paper(raw: str) -> GsPaper | None:
    """'GS-II', 'gs 2', 'GS Paper 3', 'essay' -> canonical names; anything else -> None."""
    key = re.sub(r"[\s\-_.:]", "", raw).upper().replace("PAPER", "")
    return _PAPERS.get(key)


def normalise_analysis(answer: AiAnalysis) -> dict[str, Any]:
    """Clean the AI's analysis into Article fields (caps lengths, drops unknown papers)."""
    papers = [p for p in (normalise_paper(r) for r in answer.gs_papers) if p is not None]
    terms: list[str] = []
    seen: set[str] = set()
    for term in answer.key_terms:
        cleaned = " ".join(term.split())[:80]
        if cleaned and cleaned.lower() not in seen:
            seen.add(cleaned.lower())
            terms.append(cleaned)
    relevance = (answer.upsc_relevance or "").strip().lower()
    return {
        "summary": answer.summary.strip()[:1500],
        "gs_papers": list(dict.fromkeys(papers)),
        "upsc_question": answer.upsc_question.strip()[:1000],
        "key_terms": terms[:MAX_KEY_TERMS],
        "upsc_relevance": relevance if relevance in ("high", "medium", "low") else None,
    }


def sort_key(published_at: Any, item_id: int) -> tuple[float, int]:
    """Newest published first, undated last; ties by newest id. For use with reverse=True."""
    stamp = -1.0
    if isinstance(published_at, str):
        try:
            parsed = datetime.fromisoformat(published_at)
            stamp = (parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)).timestamp()
        except ValueError:
            stamp = -1.0
    return stamp, item_id


# Current-affairs notes (docs/professional/ias-officer.md, P1-5)

TAG_MIN_SCORE = 2
TAG_LIMIT = 3
MAIN_PAPERS: tuple[GsPaper, ...] = ("GS1", "GS2", "GS3", "GS4")
PAPER_ORDER: tuple[str, ...] = ("GS1", "GS2", "GS3", "GS4", "Essay", "Prelims", "Unmapped")
LOW_SHARE = 0.10
_WORD = re.compile(r"[a-z0-9]+")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])")
_NODE_CODE = re.compile(NODE_CODE_PATTERN)


def is_node_code(code: str) -> bool:
    return bool(_NODE_CODE.fullmatch(code))


def _words(text: str) -> list[str]:
    return _WORD.findall(text.lower())


def tag_nodes(
    text: str, candidates: Iterable[tuple[str, Sequence[str]]], limit: int = TAG_LIMIT
) -> list[str]:
    """Keyword tagger (the mock fallback of P1-1): a node's score is how many of its
    keywords occur in the text (whole words; a multi-word keyword must appear as a
    phrase). The top `limit` nodes with score >= 2 are returned, ties by code."""
    words = _words(text)
    vocabulary = set(words)
    padded = f" {' '.join(words)} "
    scored: list[tuple[int, str]] = []
    for code, keywords in candidates:
        if not is_node_code(code):
            continue
        hits = set()
        for keyword in keywords:
            parts = _words(keyword)
            if not parts:
                continue
            if len(parts) == 1:
                found = parts[0] in vocabulary
            else:
                found = f" {' '.join(parts)} " in padded
            if found:
                hits.add(" ".join(parts))
        if len(hits) >= TAG_MIN_SCORE:
            scored.append((len(hits), code))
    scored.sort(key=lambda pair: (-pair[0], pair[1]))
    return list(dict.fromkeys(code for _, code in scored))[:limit]


def sentences(text: str) -> list[str]:
    """Split plain text into sentences (simple rule: ., ! or ? then a space and a capital)."""
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    return [part.strip() for part in _SENTENCE_END.split(cleaned) if part.strip()]


@dataclass(frozen=True)
class NoteDraft:
    points: list[str]
    data_point: str
    probable_question: str
    gs_papers: list[GsPaper]
    node_codes: list[str]


def _point(text: str) -> str:
    return " ".join(text.split())[:500]


def rule_based_note(
    headline: str,
    body: str,
    article: dict[str, Any],
    candidates: Sequence[tuple[str, Sequence[str]]],
) -> NoteDraft:
    """The note without AI: the first 3 sentences of the article (its saved summary if
    the feed had no text, else the headline), the first sentence with a number as the
    data point, GS papers and question from an earlier analysis, nodes by keyword."""
    summary = str(article.get("summary") or "")
    lines = sentences(body) or sentences(summary) or [headline]
    points = [_point(line) for line in lines[:3]]
    data_point = next((_point(line) for line in lines if re.search(r"\d", line)), "")
    papers = [p for p in (normalise_paper(str(r)) for r in article.get("gs_papers") or []) if p]
    terms = " ".join(str(t) for t in article.get("key_terms") or [])
    return NoteDraft(
        points=points,
        data_point=data_point,
        probable_question=str(article.get("upsc_question") or "")[:1000],
        gs_papers=list(dict.fromkeys(papers)),
        node_codes=tag_nodes(f"{headline} {body} {summary} {terms}", candidates),
    )


def ai_note(answer: AiNote, article: dict[str, Any], allowed_codes: set[str]) -> NoteDraft:
    """Clean the AI's note: at most 5 points, known GS papers (plus the article's own
    analysis), and only node codes that exist in the owner's syllabus."""
    points = [_point(p) for p in answer.points if p.strip()][:MAX_NOTE_POINTS]
    raw_papers = [*answer.gs_papers, *(str(r) for r in article.get("gs_papers") or [])]
    papers = [p for p in (normalise_paper(r) for r in raw_papers) if p is not None]
    codes = [c.strip().upper() for c in answer.node_codes]
    return NoteDraft(
        points=points,
        data_point=_point(answer.data_point),
        probable_question=(
            answer.probable_question.strip() or str(article.get("upsc_question") or "")
        )[:1000],
        gs_papers=list(dict.fromkeys(papers)),
        node_codes=list(dict.fromkeys(c for c in codes if c in allowed_codes))[:10],
    )


def month_window(month: str) -> tuple[datetime, datetime]:
    """[start, end) of a calendar month ("2026-11") in India, as aware datetimes."""
    year, number = (int(part) for part in month.split("-"))
    first = date(year, number, 1)
    following = date(year + number // 12, number % 12 + 1, 1)
    return day_window(first)[0], day_window(following)[0]


@dataclass(frozen=True)
class NoteRow:
    id: int
    date: str
    gs_papers: list[str]
    node_codes: list[str]


def ca_coverage(notes: int, days_fetched: int) -> float | None:
    """Notes per distinct day on which news was fetched (2 decimals); None with no days."""
    return round(notes / days_fetched, 2) if days_fetched else None


def _codes_under(row: NoteRow, paper: str) -> list[str]:
    prefixes = {code: code.split(".")[0] for code in row.node_codes}
    own = [code for code, prefix in prefixes.items() if prefix == paper]
    loose = [code for code, prefix in prefixes.items() if prefix not in row.gs_papers]
    return own + loose


def group_monthly(
    rows: Sequence[NoteRow],
) -> list[tuple[str, int, float, list[tuple[str, list[int]]]]]:
    """Group notes by GS paper, then by syllabus node.

    A note counts once for each of its papers. Under a paper it is listed by its
    nodes of that paper (codes starting "GS2." for GS2); codes of no paper of the
    note (e.g. Prelims or optional codes) are listed under every paper. Notes with
    no paper go under "Unmapped" and notes with no node there under "".
    `share` = notes for the paper / all notes (2 decimals). GS1-GS4 are always
    listed so a paper with no notes is visible; other groups only when non-empty.
    Returns (paper, count, share, [(node_code, note ids)]).
    """
    total = len(rows)
    ordered = sorted(rows, key=lambda r: (r.date, r.id))
    result: list[tuple[str, int, float, list[tuple[str, list[int]]]]] = []
    for paper in PAPER_ORDER:
        if paper == "Unmapped":
            members = [r for r in ordered if not r.gs_papers]
        else:
            members = [r for r in ordered if paper in r.gs_papers]
        if not members and paper not in MAIN_PAPERS:
            continue
        nodes: dict[str, list[int]] = {}
        for row in members:
            for code in _codes_under(row, paper) or [""]:
                nodes.setdefault(code, []).append(row.id)
        node_list = sorted(nodes.items(), key=lambda pair: (pair[0] == "", pair[0]))
        share = round(len(members) / total, 2) if total else 0.0
        result.append((paper, len(members), share, node_list))
    return result


def monthly_warnings(papers: Sequence[tuple[str, int, float]], total: int) -> list[str]:
    """Warn when a main GS paper (GS1-GS4) has under 10% of the month's notes."""
    if total == 0:
        return []
    return [
        f"{paper} has only {count} of {total} notes ({round(100 * count / total)}%): "
        "add current affairs for this paper."
        for paper, count, _share in papers
        if paper in MAIN_PAPERS and count / total < LOW_SHARE
    ]
