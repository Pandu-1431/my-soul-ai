"""Pure calculations for the career department (no database, no AI)."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from app.depts.career.schemas import SECTIONS, STAGES, Pipeline

RESPONDED = ("interview", "offer", "rejected")

SECTION_HEADINGS = {
    "summary": "Summary",
    "experience": "Experience",
    "education": "Education",
    "skills": "Skills",
    "projects": "Projects",
    "achievements": "Achievements",
}

# Asked when real AI is not connected; general enough for most roles.
QUESTION_BANK = (
    "Tell me about yourself and why you want this {role} role.",
    "Describe a difficult problem you solved. What was your approach and the result?",
    "Tell me about a time you disagreed with a teammate. How did you handle it?",
    "What is one mistake you made at work or in study, and what did you learn from it?",
    "Where do you see yourself in five years, and how does this {role} role fit in?",
    "Which of your achievements are you most proud of, and why?",
    "How do you prioritise when several deadlines land at the same time?",
    "What would you do in your first 90 days as a {role}?",
)


def pipeline(stages: Iterable[str]) -> Pipeline:
    """Counts per stage and the response rate.

    response rate = (interview + offer + rejected) / (applied + interview + offer + rejected):
    of everything actually applied for, how much got any answer. Wishlist is excluded.
    """
    counts: dict[str, int] = {stage: 0 for stage in STAGES}
    for stage in stages:
        if stage in counts:
            counts[stage] += 1
    applied_or_later = sum(counts[s] for s in STAGES if s != "wishlist")
    responses = sum(counts[s] for s in RESPONDED)
    rate = round(responses / applied_or_later, 4) if applied_or_later else None
    return Pipeline(
        counts=counts,
        total=sum(counts.values()),
        applied_or_later=applied_or_later,
        responses=responses,
        response_rate=rate,
    )


@dataclass(frozen=True)
class SectionEntry:
    id: int
    section: str
    order: int
    title: str
    body: str


def assemble_resume(entries: Sequence[SectionEntry]) -> str:
    """Markdown resume: sections in the fixed SECTIONS order, entries by `order` then id."""
    parts: list[str] = []
    for section in SECTIONS:
        chosen = sorted((e for e in entries if e.section == section), key=lambda e: (e.order, e.id))
        if not chosen:
            continue
        parts.append(f"## {SECTION_HEADINGS[section]}")
        for entry in chosen:
            block = f"### {entry.title.strip()}"
            if entry.body.strip():
                block += "\n\n" + entry.body.strip()
            parts.append(block)
    return "\n\n".join(parts) + "\n" if parts else ""


def bank_question(role: str, index: int) -> str:
    return QUESTION_BANK[index % len(QUESTION_BANK)].format(role=role)
