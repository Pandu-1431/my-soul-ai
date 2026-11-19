"""Public source discovery, ported from legacy/core/source_discovery.py and multi_source.py.

Wikipedia and OpenAlex are free public APIs that need no key.
"""

from dataclasses import dataclass
from typing import Any

import httpx

WIKIPEDIA_API = "https://en.wikipedia.org/w/api.php"
OPENALEX_API = "https://api.openalex.org/works"
WIKIPEDIA_MAX_BYTES = 300_000
OPENALEX_MAX_BYTES = 500_000
MAX_ABSTRACT_WORDS = 3000


class SourceProviderError(Exception):
    pass


@dataclass(frozen=True)
class Source:
    title: str
    content: str
    url: str = ""
    provider: str = "user"
    publication_year: int | None = None
    venue: str = ""
    source_type: str = "user_supplied"


def http_client() -> httpx.Client:
    """Separate function so tests can swap in a simulated network."""
    return httpx.Client()


def _get_json(url: str, params: dict[str, Any], headers: dict[str, str], timeout: float,
              max_bytes: int, name: str) -> Any:  # fmt: skip
    try:
        with http_client() as http:
            response = http.get(url, params=params, headers=headers, timeout=timeout)
    except httpx.HTTPError as exc:
        raise SourceProviderError(f"{name} retrieval failed") from exc
    if response.status_code != 200 or len(response.content) > max_bytes:
        raise SourceProviderError(f"{name} unavailable")
    try:
        return response.json()
    except ValueError as exc:
        raise SourceProviderError(f"{name} returned invalid JSON") from exc


def wikipedia_sources(query: str, limit: int = 3) -> list[Source]:
    data = _get_json(
        WIKIPEDIA_API,
        {
            "action": "query",
            "generator": "search",
            "gsrsearch": query,
            "gsrlimit": limit,
            "prop": "extracts",
            "exintro": "1",
            "explaintext": "1",
            "exchars": "1800",
            "format": "json",
            "formatversion": "2",
        },
        {
            "User-Agent": "MySoulAI-Research/1.0 (personal learning project)",
            "Accept": "application/json",
        },
        15,
        WIKIPEDIA_MAX_BYTES,
        "Wikipedia",
    )
    pages = data.get("query", {}).get("pages", []) if isinstance(data, dict) else []
    sources = []
    for page in pages:
        title, content, page_id = page.get("title", ""), page.get("extract", ""), page.get("pageid")
        if not title or not content or type(page_id) is not int:
            continue
        sources.append(
            Source(
                title=title[:200],
                content=content[:6000],
                url=f"https://en.wikipedia.org/?curid={page_id}",
                provider="Wikipedia",
                venue="Wikipedia",
                source_type="encyclopedia_extract",
            )
        )
    return sources[:limit]


def _abstract(inverted: dict[str, Any]) -> str:
    """OpenAlex stores abstracts as {word: [positions]}; rebuild the text."""
    positions: dict[int, str] = {}
    for word, indexes in inverted.items():
        if isinstance(indexes, list):
            for index in indexes:
                if type(index) is int and 0 <= index < MAX_ABSTRACT_WORDS:
                    positions[index] = word
    if not positions:
        return ""
    return " ".join(positions.get(i, "") for i in range(max(positions) + 1)).strip()


def openalex_sources(query: str, limit: int = 3) -> list[Source]:
    data = _get_json(
        OPENALEX_API,
        {
            "search": query,
            "per-page": limit,
            "select": "id,title,doi,publication_year,primary_location,abstract_inverted_index",
        },
        {"User-Agent": "MY-SOUL-AI/1.0 (personal research)", "Accept": "application/json"},
        20,
        OPENALEX_MAX_BYTES,
        "OpenAlex",
    )
    works = data.get("results", []) if isinstance(data, dict) else []
    sources = []
    for work in works:
        title = work.get("title") or ""
        inverted = work.get("abstract_inverted_index")
        if not title or not isinstance(inverted, dict):
            continue
        abstract = _abstract(inverted)
        if not abstract:
            continue
        journal = (work.get("primary_location") or {}).get("source") or {}
        year = work.get("publication_year")
        sources.append(
            Source(
                title=title[:200],
                content=abstract[:6000],
                url=work.get("doi") or work.get("id") or "",
                provider="OpenAlex",
                publication_year=year if type(year) is int else None,
                venue=journal.get("display_name") or "",
                source_type="scholarly_abstract",
            )
        )
    return sources[:limit]
