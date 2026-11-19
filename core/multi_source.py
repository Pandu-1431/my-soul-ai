
"""MY SOUL AI — Multi-provider research v1."""

import json
import urllib.parse
import urllib.request
from core.source_discovery import discover_sources
from core.evidence_verifier import compare_evidence


class SourceProviderError(Exception):
    pass


def openalex_sources(query, limit=3):
    params = urllib.parse.urlencode({
        "search": query,
        "per-page": limit,
        "select": (
            "id,title,doi,publication_year,"
            "primary_location,abstract_inverted_index"
        )
    })

    url = "https://api.openalex.org/works?" + params

    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "MY-SOUL-AI/1.0 (personal research)",
            "Accept": "application/json"
        }
    )

    try:
        with urllib.request.urlopen(
            request, timeout=20
        ) as response:
            raw = response.read(500000)

        data = json.loads(raw)

    except Exception as error:
        raise SourceProviderError(
            "OpenAlex retrieval failed"
        ) from error

    sources = []

    for work in data.get("results", []):
        title = work.get("title") or ""
        inverted = work.get("abstract_inverted_index")

        if not title or not isinstance(inverted, dict):
            continue

        positions = {}

        for word, indexes in inverted.items():
            if not isinstance(indexes, list):
                continue

            for index in indexes:
                if type(index) is int and 0 <= index < 3000:
                    positions[index] = word

        if not positions:
            continue

        abstract = " ".join(
            positions.get(i, "")
            for i in range(max(positions) + 1)
        ).strip()

        if not abstract:
            continue

        location = work.get("primary_location") or {}
        journal = location.get("source") or {}

        publisher_name = journal.get("display_name") or ""
        doi = work.get("doi") or ""
        record_url = work.get("id") or ""

        sources.append({
            "title": title[:200],
            "content": abstract[:6000],
            "url": doi or record_url,
            "provider": "OpenAlex",
            "publication_year": work.get("publication_year"),
            "venue": publisher_name,
            "source_type": "scholarly_abstract",
            "independently_verified": False
        })

    return sources[:limit]


def multi_source_verify(question, department_id=None, limit=3):
    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question required")

    if len(question) > 300:
        raise ValueError("Question too long")

    if type(limit) is not int or not 1 <= limit <= 5:
        raise ValueError("Invalid source limit")

    if department_id is not None and (
        not isinstance(department_id, str)
        or len(department_id) > 100
    ):
        raise ValueError("Invalid department")

    sources = []
    errors = []
    provider_counts = {
        "Wikipedia": 0,
        "OpenAlex": 0
    }

    try:
        wiki = discover_sources(question, limit)
        for item in wiki:
            sources.append({
                **item,
                "provider": "Wikipedia",
                "publication_year": None,
                "venue": "Wikipedia",
                "source_type": "encyclopedia_extract",
                "independently_verified": False
            })
        provider_counts["Wikipedia"] = len(wiki)
    except Exception:
        errors.append("Wikipedia unavailable")

    try:
        scholarly = openalex_sources(question, limit)
        sources.extend(scholarly)
        provider_counts["OpenAlex"] = len(scholarly)
    except SourceProviderError:
        errors.append("OpenAlex unavailable")

    # Existing comparison engine supports at most five sources.
    # Preserve representation from both providers when available.
    selected = []
    wiki = [s for s in sources if s["provider"] == "Wikipedia"]
    academic = [s for s in sources if s["provider"] == "OpenAlex"]

    if wiki:
        selected.append(wiki.pop(0))

    if academic:
        selected.append(academic.pop(0))

    for source in wiki + academic:
        if len(selected) >= 5:
            break
        selected.append(source)

    if not selected:
        return {
            "status": "no_sources",
            "ai_connected": False,
            "answer": "No usable source evidence retrieved.",
            "sources": [],
            "discovery": {
                "providers": provider_counts,
                "errors": errors
            },
            "verification": {
                "independently_verified": False,
                "human_review_required": True
            }
        }

    result = compare_evidence(
        question,
        selected,
        department_id=department_id
    )

    for ref, source in zip(result["sources"], selected):
        ref["provider"] = source["provider"]
        ref["publication_year"] = source["publication_year"]
        ref["venue"] = source["venue"]
        ref["source_type"] = source["source_type"]

    represented = sorted({
        source["provider"] for source in selected
    })

    result["discovery"] = {
        "providers": provider_counts,
        "providers_represented": represented,
        "errors": errors,
        "source_count_compared": len(selected)
    }

    result["verification"] = {
        "method": "ai_assisted_cross_source_comparison",
        "comparison_performed": bool(result["ai_connected"]),
        "multiple_providers_represented": len(represented) >= 2,
        "independent_publishers_verified": False,
        "independently_verified": False,
        "human_review_required": True
    }

    return result
