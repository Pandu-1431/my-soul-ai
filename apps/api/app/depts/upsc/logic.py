"""Pure UPSC calculations (docs/professional/ias-officer.md, section 8). No database here."""

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal

# P1-1 Syllabus coverage and priority

COVERAGE_WEIGHT: dict[str, float] = {
    "not_started": 0.0,
    "read": 0.4,
    "notes": 0.7,
    "revised": 0.85,
    "tested": 1.0,
}
COVERAGE_ORDER = tuple(COVERAGE_WEIGHT)


@dataclass(frozen=True)
class NodeState:
    coverage: str
    confidence: int
    pyq_n: int


def paper_coverage(nodes: Iterable[NodeState]) -> float | None:
    """100 x sum(c_i x (pyq_n_i + 1)) / sum(pyq_n_i + 1), rounded to 1 place."""
    weighted = total = 0.0
    for n in nodes:
        weight = n.pyq_n + 1
        weighted += COVERAGE_WEIGHT[n.coverage] * weight
        total += weight
    return round(100 * weighted / total, 1) if total else None


def node_priority(node: NodeState) -> float:
    """(pyq_n + 1) x (1 - c) x (6 - confidence) / 5, rounded to 2 places."""
    c = COVERAGE_WEIGHT[node.coverage]
    return round((node.pyq_n + 1) * (1 - c) * (6 - node.confidence) / 5, 2)


def in_window(year: int, this_year: int, years: int) -> bool:
    """The last `years` exam years including this one (10 -> 2017..2026 in 2026)."""
    return this_year - years < year <= this_year


# P1-2 Answer-writing lab

MIN_PER_MARK = 0.72  # 180 min / 250 marks
ESTIMATE_CAP = 0.6
_PARAGRAPH_SPLIT = re.compile(r"\n\s*\n")
_BULLET = re.compile(r"^\s*(?:[-*•▪◦]|\d+[.)]|[a-z][.)]|#+)\s+", re.I)
_HEADING = re.compile(r"^\s*(?:\*\*[^*]+\*\*|[^.!?\n]{2,60}:)\s*$")
_DATA = re.compile(r"\d|\b(?:report|survey|index|census|commission|nfhs|niti)\b", re.I)
_EXAMPLE = re.compile(r"\b(?:e\.g\.|for example|for instance|such as|case of|like the)\b", re.I)
_DIAGRAM = re.compile(r"\b(?:diagram|flowchart|flow chart|map|figure|chart)\b", re.I)


@dataclass(frozen=True)
class AnswerChecks:
    word_count: int
    paragraphs: int
    intro: bool
    conclusion: bool
    subheadings: bool
    data_points: bool
    examples: bool
    diagram_noted: bool
    keywords_total: int
    keywords_hit: int
    keyword_rate: float  # 0..1
    length_ratio: float
    structure_score: int  # S, 0..10


def word_count(text: str) -> int:
    return len(text.split())


def paragraphs(text: str) -> list[str]:
    return [p for p in _PARAGRAPH_SPLIT.split(text.strip()) if p.strip()]


def check_answer(
    text: str, word_limit: int, keywords_hit: int, keywords_total: int
) -> AnswerChecks:
    """The deterministic structure score S (0-10), +2 for each of:
    >= 3 paragraphs; sub-headings or bullets; a number or named report;
    keyword hit-rate >= 40%; 0.8 <= length ratio <= 1.2."""
    words = word_count(text)
    paras = paragraphs(text)
    lines = text.splitlines()
    subheadings = any(_BULLET.match(line) or _HEADING.match(line) for line in lines)
    data_points = bool(_DATA.search(text))
    rate = keywords_hit / keywords_total if keywords_total else 0.0
    length = words / word_limit
    score = (
        2 * (len(paras) >= 3)
        + 2 * subheadings
        + 2 * data_points
        + 2 * (rate >= 0.4)
        + 2 * (0.8 <= length <= 1.2)
    )
    return AnswerChecks(
        word_count=words,
        paragraphs=len(paras),
        intro=len(paras) >= 2,
        conclusion=len(paras) >= 3,
        subheadings=subheadings,
        data_points=data_points,
        examples=bool(_EXAMPLE.search(text)),
        diagram_noted=bool(_DIAGRAM.search(text)),
        keywords_total=keywords_total,
        keywords_hit=keywords_hit,
        keyword_rate=round(rate, 2),
        length_ratio=round(length, 2),
        structure_score=score,
    )


def time_budget(marks: float) -> float:
    return round(marks * MIN_PER_MARK, 2)


def pace_ratio(time_taken_min: float, marks: float) -> float:
    return round(time_taken_min / (marks * MIN_PER_MARK), 2)


def score_estimate(marks: float, structure_score: int) -> float:
    """marks x (0.25 + 0.035 x S), capped at 0.6 x marks, rounded to 1 place."""
    raw = marks * (0.25 + 0.035 * structure_score)
    return round(min(raw, ESTIMATE_CAP * marks), 1)


def answer_flags(pace: float | None, length_ratio: float) -> list[str]:
    flags: list[str] = []
    if pace is not None and pace > 1.0:
        flags.append("over time")
    if length_ratio > 1.2:
        flags.append("too long")
    elif length_ratio < 0.8:
        flags.append("too short")
    return flags


def needs_rewrite(marks: float, estimate: float) -> bool:
    """Below 45% of the marks (S < 6) goes to the rewrite queue."""
    return estimate < 0.45 * marks


# P1-3 Prelims mocks

MARKS_PER_Q: dict[str, float] = {"GS": 2.0, "CSAT": 2.5}
CSAT_QUALIFYING_PERCENT = 33.0
BREAK_EVEN_ACCURACY = 0.25
SAFETY_MARGIN = 15.0
MISTAKE_TYPES = ("concept", "recall", "misread", "elimination", "silly", "time")
MISTAKE_TIPS: dict[str, str] = {
    "concept": "Re-read the topic from the standard text and make a one-page note before the "
    "next mock.",
    "recall": "Add the fact to spaced revision and test it with flashcards.",
    "misread": "Underline 'not', 'only', 'correct' and 'incorrect' in every statement before "
    "answering.",
    "elimination": "Guess only after eliminating at least one option; otherwise leave it.",
    "silly": "Slow down on easy questions and re-check the option you marked.",
    "time": "Do a first pass of sure questions in 60 minutes, then return to the rest.",
}


def mock_net(paper: str, correct: int, wrong: int) -> float:
    """net = m x correct - (m/3) x wrong, rounded to 2 places."""
    m = MARKS_PER_Q[paper]
    return round(m * correct - (m / 3) * wrong, 2)


def mock_accuracy(correct: int, attempted: int) -> float | None:
    return round(correct / attempted, 4) if attempted else None


def mock_percent(paper: str, net: float, total_q: int) -> float:
    return round(100 * net / (MARKS_PER_Q[paper] * total_q), 2)


def rolling_mean(values: Sequence[float], window: int = 5) -> float | None:
    """Mean of the last `window` values (or all of them when fewer)."""
    recent = list(values)[-window:]
    return round(sum(recent) / len(recent), 2) if recent else None


def margin_note(margin: float | None) -> str:
    if margin is None:
        return "Enter a cut-off reference to see your margin."
    if margin < 0:
        return "Below the cut-off reference."
    if margin < SAFETY_MARGIN:
        return "Above the cut-off but below the +15 safety margin."
    return "Above the +15 safety margin."


# P1-4 Countdown, phases and spaced revision

LADDER = (1, 3, 7, 21, 45, 90)
MAX_STEP = len(LADDER) - 1

PhaseKey = Literal["foundation", "prelims_focus", "mains_sprint", "mains", "interview"]


@dataclass(frozen=True)
class Phase:
    key: PhaseKey
    name: str
    mix: dict[str, int] | None  # static / ca / optional / practice percentages
    note: str


PHASES: dict[str, Phase] = {
    "foundation": Phase(
        "foundation",
        "Foundation + Mains integrated",
        {"static": 45, "ca": 15, "optional": 25, "practice": 15},
        "Build static depth and Sociology; one timed answer a day.",
    ),
    "prelims_focus": Phase(
        "prelims_focus",
        "Prelims focus",
        {"static": 35, "ca": 25, "optional": 10, "practice": 30},
        "Two full mocks a week plus mistake analysis.",
    ),
    "mains_sprint": Phase(
        "mains_sprint",
        "Mains sprint",
        {"static": 15, "ca": 15, "optional": 35, "practice": 35},
        "Daily timed answers; weekly full-length tests.",
    ),
    "mains": Phase("mains", "Mains examination", None, "Rest, revise short notes, no new topics."),
    "interview": Phase(
        "interview",
        "Interview (DAF, current issues)",
        None,
        "DAF questions, current issues and mock interviews.",
    ),
}
MAINS_DAYS = 5


def days_left(event: date, today: date) -> int:
    return (event - today).days


def event_status(left: int) -> str:
    return "done" if left < 0 else "today" if left == 0 else "upcoming"


def phase_for(today: date, prelims: date, mains: date) -> Phase:
    """Foundation until the end of January of the Prelims year, Prelims focus up to Prelims
    day, Mains sprint up to the day before Mains, then Mains (5 days), then Interview."""
    if today < date(prelims.year, 2, 1):
        return PHASES["foundation"]
    if today <= prelims:
        return PHASES["prelims_focus"]
    if today < mains:
        return PHASES["mains_sprint"]
    if today < mains + timedelta(days=MAINS_DAYS):
        return PHASES["mains"]
    return PHASES["interview"]


def next_revision(step: int | None, recall: int, today: date) -> tuple[int, date]:
    """Recall >= 4 moves up a step (capped at 5), 3 keeps it, <= 2 resets to 0.
    A node never revised counts as step 0. next_due = today + LADDER[step]."""
    current = step or 0
    if recall >= 4:
        new = min(current + 1, MAX_STEP)
    elif recall == 3:
        new = current
    else:
        new = 0
    return new, today + timedelta(days=LADDER[new])
