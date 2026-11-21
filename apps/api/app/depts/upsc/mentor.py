"""UPSC mentor: pure learner-model and recommendation maths (docs/professional/upsc-mentor.md).

No database here. Mastery is *replayed* from evidence in time order, so it is always
consistent with the records it comes from (placement/practice evidence, evaluated
answers, mistakes).
"""

import hashlib
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

from app.depts.upsc import logic
from app.depts.upsc.syllabus import BundledNode, bundled_nodes
from app.depts.upsc.tagger import keyword_hits

ALPHA = 0.3
BEGINNER_BELOW = 0.4
INTERMEDIATE_BELOW = 0.75
ANSWER_FULL_MARKS_SHARE = 0.6  # 60% of the marks is already an excellent UPSC answer
DUE_BONUS = 3.0
MISTAKE_BONUS = 2.0
MISTAKE_CAP = 2
RECENT_MISTAKE_DAYS = 14
TOP_ACTIONS = 5
MCQ_PAPERS = frozenset({"Prelims_GS", "CSAT"})

Level = Literal["beginner", "intermediate", "advanced"]
LEVELS: tuple[Level, ...] = ("beginner", "intermediate", "advanced")
EvidenceMode = Literal["set", "update"]
ActionKind = Literal["revise", "fix_mistake", "placement", "learn", "practice"]


@dataclass(frozen=True)
class Evidence:
    node_code: str
    score: float  # 0..1
    mode: EvidenceMode  # "set" (placement) or "update" (everything else)
    order: tuple[str, int]  # (ISO timestamp, record id): replay order


@dataclass(frozen=True)
class NodeMastery:
    mastery: float  # 0..1, rounded to 3 places
    evidence_n: int


def update(m: float, score: float, alpha: float = ALPHA) -> float:
    """m <- m + alpha (score - m)."""
    return m + alpha * (score - m)


def replay(evidence: Iterable[Evidence]) -> dict[str, NodeMastery]:
    """Mastery per node: placement sets m; any other evidence moves m 30% of the way to the
    score; a node with no evidence starts at 0."""
    raw: dict[str, float] = {}
    counts: dict[str, int] = {}
    for e in sorted(evidence, key=lambda e: e.order):
        score = min(1.0, max(0.0, e.score))
        raw[e.node_code] = score if e.mode == "set" else update(raw.get(e.node_code, 0.0), score)
        counts[e.node_code] = counts.get(e.node_code, 0) + 1
    return {code: NodeMastery(round(m, 3), counts[code]) for code, m in raw.items()}


def mastery_of(masteries: Mapping[str, NodeMastery], code: str) -> float:
    found = masteries.get(code)
    return found.mastery if found else 0.0


def mean_mastery(codes: Sequence[str], masteries: Mapping[str, NodeMastery]) -> float:
    """Mean over all nodes; nodes with no evidence count as 0. Rounded to 3 places."""
    if not codes:
        return 0.0
    return round(sum(mastery_of(masteries, c) for c in codes) / len(codes), 3)


def level_for(mean: float) -> Level:
    if mean < BEGINNER_BELOW:
        return "beginner"
    if mean < INTERMEDIATE_BELOW:
        return "intermediate"
    return "advanced"


def next_threshold(level: Level) -> float | None:
    return {"beginner": BEGINNER_BELOW, "intermediate": INTERMEDIATE_BELOW}.get(level)


def answer_score(score: float, marks: float) -> float:
    """An answer's evidence: score / (0.6 x marks), capped at 1."""
    return round(min(1.0, score / (ANSWER_FULL_MARKS_SHARE * marks)), 3) if marks else 0.0


def short_answer_score(text: str, keywords: Sequence[str], word_limit: int) -> tuple[float, int]:
    """Rule-based practice score without AI: 0.5 x keyword hit-rate + 0.05 x S, capped at 1.
    Returns (score, S)."""
    hits = len(keyword_hits(text, keywords))
    rate = hits / len(keywords) if keywords else 0.0
    checks = logic.check_answer(text, word_limit, hits, len(keywords))
    return round(min(1.0, 0.5 * rate + 0.05 * checks.structure_score), 3), checks.structure_score


# Daily recommendation

PHASE_WEIGHTS: dict[str, dict[str, float]] = {
    "foundation": {"prelims": 1.0, "csat": 0.8, "mains": 1.2, "optional": 1.2},
    "prelims_focus": {"prelims": 1.5, "csat": 1.2, "mains": 0.6, "optional": 0.5},
    "mains_sprint": {"prelims": 0.2, "csat": 0.2, "mains": 1.5, "optional": 1.5},
    "mains": {"prelims": 0.5, "csat": 0.5, "mains": 1.0, "optional": 1.0},
    "interview": {"prelims": 0.5, "csat": 0.5, "mains": 1.0, "optional": 1.0},
}


def paper_group(paper: str) -> str:
    if paper == "Prelims_GS":
        return "prelims"
    if paper == "CSAT":
        return "csat"
    if paper in ("SOC1", "SOC2"):
        return "optional"
    return "mains"


def phase_weight(phase: str, paper: str) -> float:
    return PHASE_WEIGHTS[phase][paper_group(paper)]


@dataclass(frozen=True)
class NodeSignal:
    code: str
    paper: str
    unit_key: str  # paper|section|unit
    pyq_n: int
    coverage: str
    confidence: int
    mastery: float | None  # None: no evidence
    due: bool
    recent_mistakes: int


def next_score(s: NodeSignal, phase: str) -> float:
    """w_phase x (P + need) + 3 x due + 2 x min(recent mistakes, 2), rounded to 2 places,
    where P = (pyq_n+1)(1-c)(6-conf)/5 and need = (pyq_n+1)(1-m)."""
    priority = logic.node_priority(logic.NodeState(s.coverage, s.confidence, s.pyq_n))
    need = (s.pyq_n + 1) * (1 - (s.mastery or 0.0))
    score = (
        phase_weight(phase, s.paper) * (priority + need)
        + DUE_BONUS * s.due
        + MISTAKE_BONUS * min(s.recent_mistakes, MISTAKE_CAP)
    )
    return round(score, 2)


def action_for(s: NodeSignal, unit_assessed: bool) -> ActionKind:
    if s.due:
        return "revise"
    if s.recent_mistakes:
        return "fix_mistake"
    if not unit_assessed:
        return "placement"
    if (s.mastery or 0.0) < BEGINNER_BELOW:
        return "learn"
    return "practice"


def reasons(s: NodeSignal, phase_name: str, phase: str) -> list[str]:
    out = [f"Asked {s.pyq_n} time(s) in your 10-year PYQ register"]
    out.append("Not assessed yet" if s.mastery is None else f"Mastery {round(100 * s.mastery)}%")
    if s.due:
        out.append("Spaced revision is due")
    if s.recent_mistakes:
        out.append(f"{s.recent_mistakes} mistake(s) in the last {RECENT_MISTAKE_DAYS} days")
    out.append(f"{phase_name} phase weight x{phase_weight(phase, s.paper)}")
    return out


@dataclass(frozen=True)
class Recommendation:
    signal: NodeSignal
    action: ActionKind
    score: float


def recommend(
    signals: Sequence[NodeSignal], phase: str, limit: int = TOP_ACTIONS
) -> list[Recommendation]:
    """Top `limit` nodes by score (ties by code); at most one placement check per unit."""
    assessed_units = {s.unit_key for s in signals if s.mastery is not None}
    ranked = sorted(
        ((next_score(s, phase), s) for s in signals), key=lambda p: (-p[0], _code_key(p[1].code))
    )
    out: list[Recommendation] = []
    placement_units: set[str] = set()
    for score, s in ranked:
        action = action_for(s, s.unit_key in assessed_units)
        if action == "placement":
            if s.unit_key in placement_units:
                continue
            placement_units.add(s.unit_key)
        out.append(Recommendation(s, action, score))
        if len(out) == limit:
            break
    return out


def _code_key(code: str) -> tuple[str, tuple[int, ...]]:
    prefix, *numbers = code.split(".")
    return prefix, tuple(int(n) for n in numbers if n.isdigit())


# Deterministic questions (no AI): map a term to its official syllabus line


def _rank(seed: str, value: str) -> str:
    return hashlib.sha256(f"{seed}|{value}".encode()).hexdigest()


@dataclass(frozen=True)
class McqDraft:
    node_code: str
    question: str
    options: list[str]
    answer_index: int
    explanation: str
    trap: str
    tests: str


def _clip(text: str, limit: int = 160) -> str:
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def keyword_mcq(target: BundledNode, pool: Sequence[BundledNode], variant: int = 0) -> McqDraft:
    """ "Which official syllabus line covers <term>?" The term is one of the target's keywords
    (preferably one no other option shares); three other lines are the distractors. Same
    input, same question."""
    others = [n for n in pool if n.code != target.code]
    if len(others) < 3:  # small papers (Essay) borrow distractors from the whole syllabus
        others += [n for n in bundled_nodes() if n.code != target.code and n not in others]
    seed = f"{target.code}#{variant}"
    unique = [k for k in target.keywords if not any(k in n.keywords for n in others)] or list(
        target.keywords
    )
    term = sorted(unique, key=lambda k: _rank(seed, k))[variant % len(unique)]
    distractors = sorted(
        (n for n in others if term not in n.keywords), key=lambda n: _rank(seed, n.code)
    )[:3]
    options_nodes = sorted([target, *distractors], key=lambda n: _rank(seed + "o", n.code))
    return McqDraft(
        node_code=target.code,
        question=f"In the official {target.paper} syllabus, which line covers “{term}”?",
        options=[_clip(n.official_text) for n in options_nodes],
        answer_index=options_nodes.index(target),
        explanation=(
            f"“{term}” is a keyword of {target.code}: {target.official_text} "
            "Filing every fact under its syllabus line is how toppers see what a question "
            "really tests."
        ),
        trap="Distractor lines from the same paper share vocabulary; look for the exact scope.",
        tests="Syllabus mapping (built without AI from the official keywords)",
    )


def mcq_format(paper: str) -> bool:
    return paper in MCQ_PAPERS
