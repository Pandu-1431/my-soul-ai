"""Pure helpers for the newspaper department (no DB, no network)."""

import re
from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from app.config import get_settings
from app.depts.newspaper.schemas import AiAnalysis, GsPaper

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
