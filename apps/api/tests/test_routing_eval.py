"""Routing quality gate: keyword routing must not get worse on the labelled questions."""

from app.brain.routing import DEFAULT_DEPARTMENT, PHRASES, route
from app.brain.routing_eval import evaluate, load_cases

# Raise this when routing improves; never lower it to make a change pass.
KEYWORD_ACCURACY_FLOOR = 79 / 94


def test_cases_cover_every_department() -> None:
    labelled = {department for _, department in load_cases()}
    assert labelled == set(PHRASES) | {DEFAULT_DEPARTMENT}


def test_keyword_routing_does_not_regress() -> None:
    report = evaluate(lambda q: route(q).department_id, load_cases())
    assert report.accuracy >= KEYWORD_ACCURACY_FLOOR, report.mistakes
