"""The bundled official CSE syllabus (syllabus_cse.json), flattened into nodes.

The JSON is transcribed from the UPSC CSE notice (Appendix I). Node codes are
`<prefix>.<unit>.<line>` (e.g. `GS2.3.1` = GS2, unit 3, first line) and are stable
across re-seeds as long as the notice does not change.
"""

import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

SYLLABUS_FILE = Path(__file__).with_name("syllabus_cse.json")
PAPERS = ("Prelims_GS", "CSAT", "Essay", "GS1", "GS2", "GS3", "GS4", "SOC1", "SOC2")


@dataclass(frozen=True)
class BundledNode:
    paper: str
    section: str
    unit: str
    code: str
    official_text: str
    keywords: tuple[str, ...]


@cache
def _raw() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(SYLLABUS_FILE.read_text(encoding="utf-8"))
    return data


def syllabus_year() -> int:
    return int(_raw()["syllabus_year"])


def source_url() -> str:
    return str(_raw()["source_url"])


@cache
def bundled_nodes() -> tuple[BundledNode, ...]:
    nodes: list[BundledNode] = []
    for paper in _raw()["papers"]:
        for u, unit in enumerate(paper["units"], start=1):
            for n, (text, keywords) in enumerate(unit["nodes"], start=1):
                nodes.append(
                    BundledNode(
                        paper=paper["paper"],
                        section=unit.get("section", paper["title"]),
                        unit=unit["unit"],
                        code=f"{paper['prefix']}.{u}.{n}",
                        official_text=text,
                        keywords=tuple(keywords),
                    )
                )
    return tuple(nodes)


@cache
def bundled_codes() -> frozenset[str]:
    return frozenset(n.code for n in bundled_nodes())


def by_code() -> dict[str, BundledNode]:
    return {n.code: n for n in bundled_nodes()}
