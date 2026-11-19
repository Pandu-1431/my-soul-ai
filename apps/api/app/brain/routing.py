"""Department routing, ported from legacy/core/routing_v2.py (the router the prototype used).

Multi-word phrases score 2, single words 1; matches are whole-word only (plurals allowed).
Ties break alphabetically; no match goes to the Central Brain.
"""

import re
from dataclasses import dataclass
from typing import Literal

DEFAULT_DEPARTMENT = "central_brain"

PHRASES: dict[str, tuple[str, ...]] = {
    "global_intelligence": (
        "artificial intelligence", "global news", "geopolitics", "robotics",
        "cybersecurity", "semiconductor", "quantum",
    ),
    "newspaper": (
        "newspaper", "current affairs", "the hindu", "indian express", "editorial",
        "news analysis",
    ),
    "upsc": (
        "upsc", "prelims", "mains", "csat", "sociology",
        "ethics", "answer writing", "syllabus", "mock test", "pyq",
        "panchayat", "panchayt", "panchayati raj", "panchayat raj",
        "gram sabha", "gram panchayat", "zilla parishad",
        "state election commission", "indian constitution",
        "fundamental rights", "directive principles",
        "polity", "parliament", "lok sabha", "rajya sabha",
        "constitutional amendment", "indian history",
        "indian geography", "public administration",
    ),
    "progress": ("my progress", "study hours", "test score", "learning progress"),
    "career": ("career", "resume", "job interview", "employment"),
    "languages": (
        "learn english", "learn hindi", "grammar", "pronunciation", "vocabulary",
        "speaking practice",
    ),
    "f9": ("f9", "business development", "project management", "digital marketing", "client"),
    "ngo": ("vizag volunteers", "ngo", "volunteer", "csr", "blood camp", "beach cleanup"),
    "finance": (
        "investment", "stock market", "shares", "financial statement", "company valuation",
        "personal finance", "mutual fund",
    ),
    "creative": (
        "poster", "certificate", "social media caption", "presentation", "image generation",
    ),
    "daily_life": ("daily plan", "reminder", "habit", "schedule", "personal task"),
    "voice": ("voice assistant", "speech to text", "text to speech", "voice interaction"),
    "security": (
        "security", "privacy", "permission", "approval", "audit log", "access control",
    ),
}  # fmt: skip

RoutingMethod = Literal["user_selected", "keyword_match", "ai_suggested", "default"]


@dataclass(frozen=True)
class Route:
    department_id: str
    method: RoutingMethod


def _normalize(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.casefold()))


_PATTERNS: dict[str, list[tuple[re.Pattern[str], int]]] = {
    department: [
        # Whole words only; a plural "s"/"es" also matches ("volunteers", "mutual funds").
        (re.compile(r"(?<!\w)" + re.escape(p) + r"(?:e?s)?(?!\w)"), 2 if " " in p else 1)
        for p in (_normalize(phrase) for phrase in phrases)
    ]
    for department, phrases in PHRASES.items()
}


def rank_departments(message: str) -> list[tuple[str, int]]:
    text = _normalize(message)
    scores = {
        department: score
        for department, patterns in _PATTERNS.items()
        if (score := sum(weight for pattern, weight in patterns if pattern.search(text)))
    }
    return sorted(scores.items(), key=lambda item: (-item[1], item[0]))


def route(message: str, selected: str | None = None) -> Route:
    """A department the user picked wins; the caller must check it exists."""
    if selected:
        return Route(selected, "user_selected")
    ranked = rank_departments(message)
    if not ranked:
        return Route(DEFAULT_DEPARTMENT, "default")
    return Route(ranked[0][0], "keyword_match")
