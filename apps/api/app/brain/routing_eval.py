"""Score a router against labelled questions (apps/api/evals/routing_cases.json).

Usage (from apps/api):  .venv/bin/python -m app.brain.routing_eval
"""

import json
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

CASES_FILE = Path(__file__).resolve().parents[2] / "evals" / "routing_cases.json"


@dataclass
class Report:
    total: int = 0
    correct: int = 0
    per_department: dict[str, tuple[int, int]] = field(default_factory=dict)  # (correct, total)
    mistakes: list[tuple[str, str, str]] = field(default_factory=list)  # (question, expected, got)

    @property
    def accuracy(self) -> float:
        return self.correct / self.total if self.total else 0.0


def load_cases(path: Path = CASES_FILE) -> list[tuple[str, str]]:
    return [(q, d) for q, d in json.loads(path.read_text())["cases"]]


def evaluate(router: Callable[[str], str], cases: list[tuple[str, str]]) -> Report:
    report = Report(total=len(cases))
    right: Counter[str] = Counter()
    seen: Counter[str] = Counter()
    for question, expected in cases:
        got = router(question)
        seen[expected] += 1
        if got == expected:
            right[expected] += 1
        else:
            report.mistakes.append((question, expected, got))
    report.correct = sum(right.values())
    report.per_department = {d: (right[d], seen[d]) for d in sorted(seen)}
    return report


def main() -> None:
    """--with-ai also tries the AI fallback (needs a real provider; uses ~1 AI call per miss)."""
    import sys

    from sqlalchemy import select

    from app.brain.ai_router import suggest_department
    from app.brain.routing import route
    from app.db import SessionLocal
    from app.models import Department

    with SessionLocal() as session:
        departments = list(session.scalars(select(Department).order_by(Department.sort_order)))

    def hybrid(question: str) -> str:
        routed = route(question)
        if routed.method == "default":
            return suggest_department(question, departments) or routed.department_id
        return routed.department_id

    with_ai = "--with-ai" in sys.argv
    router = hybrid if with_ai else (lambda q: route(q).department_id)
    report = evaluate(router, load_cases())
    label = "keywords + AI fallback" if with_ai else "keywords only"
    print(f"Routing accuracy ({label}): {report.correct}/{report.total} = {report.accuracy:.0%}\n")
    for department, (right, total) in report.per_department.items():
        print(f"  {department:20} {right:3}/{total:<3} {'#' * right}{'.' * (total - right)}")
    print("\nMistakes (expected -> got):")
    for question, expected, got in report.mistakes:
        print(f"  {expected:>19} -> {got:<19} {question}")


if __name__ == "__main__":
    main()
