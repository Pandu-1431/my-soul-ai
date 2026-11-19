
"""MY SOUL AI — Public source discovery v1."""

import json
import urllib.parse
import urllib.request
import urllib.error


class DiscoveryError(Exception):
    pass


def discover_sources(query, limit=3):
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Search query required")

    if len(query) > 300:
        raise ValueError("Search query too long")

    if not isinstance(limit, int) or not 1 <= limit <= 5:
        raise ValueError("Limit must be 1 to 5")

    params = urllib.parse.urlencode({
        "action": "query",
        "generator": "search",
        "gsrsearch": query,
        "gsrlimit": limit,
        "prop": "extracts",
        "exintro": "1",
        "explaintext": "1",
        "exchars": "1800",
        "format": "json",
        "formatversion": "2"
    })

    url = (
        "https://en.wikipedia.org/w/api.php?"
        + params
    )

    request = urllib.request.Request(
        url,
        headers={
            "User-Agent":
                "MySoulAI-Research/1.0 (personal learning project)",
            "Accept": "application/json"
        }
    )

    try:
        with urllib.request.urlopen(
            request, timeout=15
        ) as response:
            if response.status != 200:
                raise DiscoveryError(
                    "Source service unavailable"
                )
            raw = response.read(300000)

        data = json.loads(raw)

    except (
        urllib.error.URLError,
        TimeoutError,
        ValueError,
        OSError
    ) as error:
        raise DiscoveryError(
            "Public source discovery failed"
        ) from error

    pages = data.get("query", {}).get("pages", [])

    sources = []

    for page in pages:
        title = page.get("title", "")
        content = page.get("extract", "")
        page_id = page.get("pageid")

        if not title or not content or not isinstance(page_id, int):
            continue

        source_url = (
            "https://en.wikipedia.org/?curid="
            + str(page_id)
        )

        sources.append({
            "title": title[:200],
            "content": content[:6000],
            "url": source_url
        })

    return sources[:limit]


def discover_and_research(
    question,
    department_id=None,
    limit=3
):
    from core.research_engine import research

    sources = discover_sources(question, limit)

    if not sources:
        return {
            "status": "no_sources",
            "ai_connected": False,
            "answer": "No usable source text was found.",
            "sources": [],
            "independently_verified": False
        }

    result = research(
        question,
        sources,
        department_id=department_id
    )

    result["discovery"] = {
        "provider": "Wikipedia",
        "source_count": len(sources),
        "method": "public_api",
        "cross_checked": False
    }

    return result
