"""Free public RSS feeds (HTTPS, no key), shared by the newspaper and
global_intelligence departments.

Safety: every response is capped at 1 MB, documents with a DOCTYPE or ENTITY
declaration are refused outright (entity-expansion protection), and feed text
is plain data: HTML tags are stripped and lengths are capped. Callers must not
hold a DB transaction while calling `fetch_feed` (commit first).
"""

import html
import re
import xml.etree.ElementTree as ET  # noqa: S405 (DOCTYPE/ENTITY documents are rejected first)
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit

import httpx

FEEDS: dict[str, str] = {
    # PIB serves Hindi unless "reg" is given; reg=3 is the English national feed.
    "pib": "https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3&reg=3",
    "pib_hindi": "https://www.pib.gov.in/RssMain.aspx?ModId=6&Lang=2&Regid=3&reg=48",
    "the_hindu_national": "https://www.thehindu.com/news/national/feeder/default.rss",
    # UPSC current-affairs sources (docs/professional/ias-officer.md, section 6, sources 2-7).
    "pib_features": "https://pib.gov.in/RssMain.aspx?ModId=18&Lang=1&Regid=3&reg=3",
    "the_hindu_editorial": "https://www.thehindu.com/opinion/editorial/feeder/default.rss",
    "the_hindu_lead": "https://www.thehindu.com/opinion/lead/feeder/default.rss",
    "the_hindu_ap": "https://www.thehindu.com/news/national/andhra-pradesh/feeder/default.rss",
    "ie_explained": "https://indianexpress.com/section/explained/feed/",
    "rbi": "https://www.rbi.org.in/pressreleases_rss.xml",
    "bbc_world": "https://feeds.bbci.co.uk/news/world/rss.xml",
    "arxiv_ai": "https://rss.arxiv.org/rss/cs.AI",
}
FEED_LABELS: dict[str, str] = {
    "pib": "Press Information Bureau (English)",
    "pib_hindi": "Press Information Bureau (Hindi)",
    "the_hindu_national": "The Hindu: National",
    "pib_features": "PIB Features (explainers)",
    "the_hindu_editorial": "The Hindu: Editorial",
    "the_hindu_lead": "The Hindu: Lead (op-ed)",
    "the_hindu_ap": "The Hindu: Andhra Pradesh",
    "ie_explained": "Indian Express: Explained",
    "rbi": "RBI press releases",
    "bbc_world": "BBC World",
    "arxiv_ai": "arXiv cs.AI",
}
TIMEOUT_SECONDS = 15.0
MAX_FEED_BYTES = 1_000_000
MAX_DESCRIPTION_CHARS = 2000
MAX_TITLE_CHARS = 300
MAX_ITEMS_PER_FEED = 100
USER_AGENT = "MySoulAI-News/1.0 (personal learning project)"

_TAG = re.compile(r"<[^>]*>")
_SPACE = re.compile(r"\s+")


class FeedError(Exception):
    """A feed could not be fetched or parsed; the message is safe to show."""


@dataclass(frozen=True)
class FeedItem:
    title: str
    link: str
    published_at: datetime | None
    description: str


def http_client() -> httpx.Client:
    """Separate function so tests can swap in a simulated network."""
    return httpx.Client(follow_redirects=True, headers={"User-Agent": USER_AGENT})


def clean_text(text: str | None, limit: int) -> str:
    """Strip HTML tags (including escaped ones), decode entities, collapse whitespace."""
    if not text:
        return ""
    plain = _TAG.sub(" ", text)
    plain = html.unescape(plain)
    plain = _TAG.sub(" ", plain)  # tags that were entity-escaped in the feed
    return _SPACE.sub(" ", plain).strip()[:limit]


def parse_date(value: str | None) -> datetime | None:
    """RFC 822 pubDate -> aware datetime (UTC assumed when no zone); None if unreadable."""
    if not value or not value.strip():
        return None
    try:
        parsed = parsedate_to_datetime(value.strip())
    except (TypeError, ValueError, IndexError):
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _text(node: ET.Element, tag: str) -> str:
    """All text inside a child element, including text in nested (unescaped) HTML tags."""
    child = node.find(tag)
    return "" if child is None else "".join(child.itertext())


def _is_web_link(link: str) -> bool:
    """An absolute http(s) URL without whitespace (as Article.url requires); a link like
    'HTTPS://x' or 'https://x/a b' is skipped instead of failing the whole fetch."""
    if not link.startswith(("http://", "https://")) or any(c.isspace() for c in link):
        return False
    try:
        return bool(urlsplit(link).hostname)
    except ValueError:  # e.g. an invalid IPv6 host
        return False


def parse_feed(content: bytes) -> list[FeedItem]:
    """RSS 2.0 <item>s with a title and an http(s) link; others are skipped."""
    # NUL bytes removed so a UTF-16 document cannot hide its declarations from this check.
    upper = content.replace(b"\x00", b"").upper()
    if b"<!DOCTYPE" in upper or b"<!ENTITY" in upper:
        raise FeedError("feed refused: it declares a DOCTYPE or entities")
    try:
        root = ET.fromstring(content)  # noqa: S314 (DOCTYPE/ENTITY rejected above)
    except ET.ParseError as error:
        raise FeedError("feed is not valid XML") from error
    items: list[FeedItem] = []
    for node in root.iter("item"):
        title = clean_text(_text(node, "title"), MAX_TITLE_CHARS)
        link = (node.findtext("link") or "").strip()
        if not title or not _is_web_link(link):
            continue
        items.append(
            FeedItem(
                title=title,
                link=link[:2000],
                published_at=parse_date(node.findtext("pubDate")),
                description=clean_text(_text(node, "description"), MAX_DESCRIPTION_CHARS),
            )
        )
        if len(items) >= MAX_ITEMS_PER_FEED:
            break
    return items


def _download(url: str) -> bytes:
    try:
        with http_client() as http:
            with http.stream("GET", url, timeout=TIMEOUT_SECONDS) as response:
                if response.status_code != 200:
                    raise FeedError(f"feed returned HTTP {response.status_code}")
                # Every hop of a redirect chain must stay on HTTPS, not just the last one.
                hops = [*response.history, response]
                if any(urlsplit(str(hop.url)).scheme != "https" for hop in hops):
                    raise FeedError("feed redirected away from HTTPS")
                body = bytearray()
                for chunk in response.iter_bytes():
                    body.extend(chunk)
                    if len(body) > MAX_FEED_BYTES:
                        raise FeedError("feed is larger than 1 MB")
                return bytes(body)
    except httpx.HTTPError as error:
        raise FeedError("feed could not be reached") from error


def fetch_feed(key: str) -> list[FeedItem]:
    """Download and parse one of FEEDS. Raises FeedError (never other network errors)."""
    url = FEEDS.get(key)
    if url is None:
        raise FeedError(f"unknown feed: {key}")
    return parse_feed(_download(url))
