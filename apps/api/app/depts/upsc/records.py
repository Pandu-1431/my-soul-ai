"""Shared readers for UPSC records (department_items), used by the workspace and the mentor."""

from collections import Counter
from dataclasses import dataclass
from datetime import date

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.depts import kit
from app.depts.upsc import logic
from app.depts.upsc.syllabus import bundled_nodes
from app.models import DepartmentItem, User

DEPARTMENT = "upsc"
MAX_RECORDS = 5000
CALENDAR_URL = "https://www.upsc.gov.in/uploads/2026/06/Calendar-Year-2027-Engl-200526.pdf"
DEFAULT_EVENTS: tuple[tuple[str, str, date], ...] = (
    ("notification", "CSE 2027 notification", date(2027, 1, 13)),
    ("application_deadline", "Last date to apply", date(2027, 2, 2)),
    ("prelims", "Prelims", date(2027, 5, 23)),
    ("mains", "Mains begins", date(2027, 8, 20)),
)


def _items(session: Session, user: User, kind: str) -> list[DepartmentItem]:
    rows = kit.list_items(session, user, DEPARTMENT, kind, limit=MAX_RECORDS)
    return [r for r in rows if r.status != "archived"]


def _item_of_kind(session: Session, user: User, item_id: int, kind: str) -> DepartmentItem:
    item = kit.get_item(session, user, DEPARTMENT, item_id)
    if item.kind != kind:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No {kind.replace('_', ' ')} {item_id}")
    return item


def _code_key(code: str) -> tuple[str, tuple[int, ...]]:
    prefix, *numbers = code.split(".")
    return prefix, tuple(int(n) for n in numbers if n.isdigit())


@dataclass(frozen=True)
class _Node:
    id: int
    code: str
    paper: str
    section: str
    unit: str
    text: str
    keywords: tuple[str, ...]
    coverage: str
    confidence: int
    next_due: date | None
    rev_step: int | None


def _nodes(session: Session, user: User) -> list[_Node]:
    nodes = [
        _Node(
            id=r.id,
            code=str(r.data["code"]),
            paper=str(r.data["paper"]),
            section=str(r.data.get("section", "")),
            unit=str(r.data.get("unit", "")),
            text=str(r.data.get("official_text", r.title)),
            keywords=tuple(r.data.get("keywords") or ()),
            coverage=str(r.data.get("coverage", "not_started")),
            confidence=int(r.data.get("confidence", 0)),
            next_due=date.fromisoformat(r.data["next_due"]) if r.data.get("next_due") else None,
            rev_step=r.data.get("rev_step"),
        )
        for r in _items(session, user, "syllabus_node")
    ]
    nodes.sort(key=lambda n: _code_key(n.code))
    return nodes


def _tag_candidates(
    session: Session, user: User, paper: str
) -> list[tuple[str, str, tuple[str, ...]]]:
    """(code, text, keywords) for a paper: the owner's seeded nodes, else the bundled ones."""
    mine = [(n.code, n.text, n.keywords) for n in _nodes(session, user) if n.paper == paper]
    if mine:
        return mine
    return [(n.code, n.official_text, n.keywords) for n in bundled_nodes() if n.paper == paper]


def _pyq_counts(session: Session, user: User, years: int, this_year: int) -> Counter[str]:
    counts: Counter[str] = Counter()
    for q in _items(session, user, "pyq"):
        if logic.in_window(int(q.data["year"]), this_year, years):
            counts.update(set(q.data.get("node_codes") or ()))
    return counts
