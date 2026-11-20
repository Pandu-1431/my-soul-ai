"""Simulated RSS feeds and AI shared by the newspaper and global_intelligence tests."""

from collections.abc import Callable, Sequence

import httpx
import pytest

from app.ai.gateway import ChatMessage, Reply
from app.config import Settings
from app.depts import kit
from app.depts.global_intelligence import router as radar_router
from app.depts.newspaper import feeds
from app.depts.newspaper import router as newspaper_router


def rss_item(title: str, link: str, description: str = "", pub: str = "") -> str:
    parts = [f"<title>{title}</title>", f"<link>{link}</link>"]
    if description:
        parts.append(f"<description>{description}</description>")
    if pub:
        parts.append(f"<pubDate>{pub}</pubDate>")
    return "<item>" + "".join(parts) + "</item>"


def rss(*items: str) -> bytes:
    return (
        '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
        "<title>Feed</title>" + "".join(items) + "</channel></rss>"
    ).encode()


class Network:
    """Routes each request to a scripted response by feed key; records requests."""

    def __init__(self) -> None:
        self.responses: dict[str, httpx.Response | Exception] = {}
        self.requests: list[httpx.Request] = []
        self.on_request: Callable[[], None] = lambda: None

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        self.on_request()
        for key, url in feeds.FEEDS.items():
            if str(request.url) == url:
                result = self.responses.get(key, httpx.Response(200, content=rss()))
                if isinstance(result, Exception):
                    raise result
                return result
        return httpx.Response(404)

    def keys_requested(self) -> list[str]:
        by_url = {url: key for key, url in feeds.FEEDS.items()}
        return [by_url.get(str(r.url), str(r.url)) for r in self.requests]


def install_network(monkeypatch: pytest.MonkeyPatch) -> Network:
    """Route every feed request through a scripted Network (no real network)."""
    net = Network()

    def factory() -> httpx.Client:
        return httpx.Client(transport=httpx.MockTransport(net), follow_redirects=True)

    monkeypatch.setattr(feeds, "http_client", factory)
    return net


class FakeAI:
    def __init__(self, text: str) -> None:
        self.text = text
        self.calls: list[Sequence[ChatMessage]] = []

    def __call__(self, messages: Sequence[ChatMessage]) -> Reply:
        self.calls.append(messages)
        return Reply(self.text, "gemini", connected=True)


def real_ai(monkeypatch: pytest.MonkeyPatch, text: str) -> FakeAI:
    """Pretend a real provider is configured and answers `text`."""
    fake = FakeAI(text)
    settings = Settings(ai_provider="gemini")
    for module in (kit, newspaper_router, radar_router):
        monkeypatch.setattr(module, "get_settings", lambda: settings)
    monkeypatch.setattr(kit, "generate", fake)
    return fake
