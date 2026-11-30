"""Radar sources: RSS feeds (shared safe parser in app/depts/newspaper/feeds.py) and
free, keyless JSON APIs (Hacker News via Algolia, GitHub search, Hugging Face papers).

Every download goes through `feeds.http_client` (replaced in tests), is HTTPS-only on
every redirect hop and capped at 1 MB. Rate limits (spec, Risks): each source is called
at most once per pull, and a per-source minimum gap is enforced between pulls
(arXiv 3 s, GitHub search 6 s = 10/min). A source error never fails the whole pull.
Callers must not hold a DB transaction while calling these functions.
"""

import json
import time
from collections.abc import Callable
from typing import Any
from urllib.parse import urlsplit

import httpx

from app.depts.newspaper import feeds

RSS_FEEDS: dict[str, str] = {
    "bbc_world": feeds.FEEDS["bbc_world"],
    "arxiv_ai": feeds.FEEDS["arxiv_ai"],
    "pib": feeds.FEEDS["pib"],
    "the_hindu_intl": "https://www.thehindu.com/news/international/feeder/default.rss",
    "techcrunch": "https://techcrunch.com/feed/",
    "mit_tr": "https://www.technologyreview.com/feed/",
    "arxiv_cy": "https://rss.arxiv.org/rss/cs.CY",
}
JSON_URLS: dict[str, str] = {
    "hn": "https://hn.algolia.com/api/v1/search?query={query}&tags=story&hitsPerPage=20",
    "gh": (
        "https://api.github.com/search/repositories?q={query}+created:>{since}"
        "&sort=stars&order=desc&per_page=10"
    ),
    "hf_papers": "https://huggingface.co/api/daily_papers?limit=50",
}
LABELS: dict[str, str] = {
    **feeds.FEED_LABELS,
    "the_hindu_intl": "The Hindu: International",
    "techcrunch": "TechCrunch",
    "mit_tr": "MIT Technology Review",
    "arxiv_cy": "arXiv cs.CY",
    "hn": "Hacker News",
    "gh": "GitHub",
    "hf_papers": "Hugging Face papers",
}
MIN_GAP_SECONDS: dict[str, float] = {"arxiv_ai": 3, "arxiv_cy": 3, "gh": 6, "hn": 1, "hf_papers": 1}
MAX_JSON_BYTES = 1_000_000

clock: Callable[[], float] = time.monotonic  # replaced in tests
_last_call: dict[str, float] = {}


class SourceError(Exception):
    """A source could not be fetched or read; the message is safe to show."""


def label(key: str) -> str:
    return LABELS.get(key, key)


def throttle(key: str) -> None:
    """Raise SourceError if `key` was called less than its minimum gap ago."""
    gap = MIN_GAP_SECONDS.get(key, 0.0)
    now = clock()
    last = _last_call.get(key)
    if last is not None and now - last < gap:
        raise SourceError(f"rate limit: try again in {gap - (now - last):.0f} s")
    _last_call[key] = now


def _download(url: str, cap: int) -> bytes:
    try:
        with feeds.http_client() as http:
            with http.stream("GET", url, timeout=feeds.TIMEOUT_SECONDS) as response:
                if response.status_code != 200:
                    raise SourceError(f"HTTP {response.status_code}")
                hops = [*response.history, response]
                if any(urlsplit(str(hop.url)).scheme != "https" for hop in hops):
                    raise SourceError("redirected away from HTTPS")
                body = bytearray()
                for chunk in response.iter_bytes():
                    body.extend(chunk)
                    if len(body) > cap:
                        raise SourceError("response is larger than 1 MB")
                return bytes(body)
    except httpx.HTTPError as error:
        raise SourceError("could not be reached") from error


def fetch_rss(key: str) -> list[feeds.FeedItem]:
    url = RSS_FEEDS.get(key)
    if url is None:
        raise SourceError(f"unknown feed: {key}")
    if key in feeds.FEEDS:
        try:
            return feeds.fetch_feed(key)
        except feeds.FeedError as error:
            raise SourceError(str(error)) from error
    try:
        return feeds.parse_feed(_download(url, feeds.MAX_FEED_BYTES))
    except feeds.FeedError as error:
        raise SourceError(str(error)) from error


def fetch_json(url: str) -> Any:
    try:
        return json.loads(_download(url, MAX_JSON_BYTES))
    except ValueError as error:
        raise SourceError("response is not valid JSON") from error
