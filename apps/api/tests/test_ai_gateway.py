"""AI gateway tests.

Every provider is simulated with httpx.MockTransport; nothing leaves the machine.
"""

import json
from collections.abc import Callable
from typing import Any

import httpx
import pytest

from app.ai.gateway import (
    MOCK_PREFIX,
    OPENROUTER_FREE_MODEL,
    ChatMessage,
    GatewayError,
    Reply,
    generate,
)
from app.config import Settings

Handler = Callable[[httpx.Request], httpx.Response]
MESSAGES: list[ChatMessage] = [
    {"role": "system", "content": "Be brief."},
    {"role": "user", "content": "What is the Preamble?"},
    {"role": "assistant", "content": "An introduction."},
    {"role": "user", "content": "And its date?"},
]


def settings(**overrides: Any) -> Settings:
    base: dict[str, Any] = {"ai_provider": "gemini", "ai_api_key": "test-key"}
    return Settings(**{**base, **overrides})


def gemini_ok(text: str = "26 November 1949") -> httpx.Response:
    return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": text}]}}]})


def chat_ok(text: str) -> httpx.Response:
    return httpx.Response(200, json={"choices": [{"message": {"content": text}}]})


class Recorder:
    """Plays back scripted responses and records every request."""

    def __init__(self, *responses: httpx.Response | Exception) -> None:
        self.responses = list(responses)
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        result = self.responses.pop(0)
        if isinstance(result, Exception):
            raise result
        return result

    def client(self) -> httpx.Client:
        return httpx.Client(transport=httpx.MockTransport(self))


def run(recorder: Recorder, **overrides: Any) -> tuple[Reply, list[float]]:
    sleeps: list[float] = []
    reply = generate(MESSAGES, settings(**overrides), recorder.client(), sleeps.append)
    return reply, sleeps


# Mock provider


def test_mock_is_default_and_labelled_not_real() -> None:
    reply = generate(MESSAGES, Settings())
    assert reply == Reply(MOCK_PREFIX + "And its date?", "mock", connected=False)


@pytest.mark.parametrize(
    "messages",
    [[], [{"role": "robot", "content": "x"}], [{"role": "user", "content": 5}]],
)
def test_invalid_messages_rejected(messages: Any) -> None:
    with pytest.raises(GatewayError, match="Invalid messages"):
        generate(messages, Settings())


def test_tests_never_see_real_ai_settings() -> None:
    current = Settings()
    assert current.ai_provider == "mock"
    assert current.ai_api_key.get_secret_value() == ""
    assert current.ai_openrouter_key.get_secret_value() == ""


def test_prototype_provider_name_still_accepted() -> None:
    assert Settings(ai_provider="gemini_native").ai_provider == "gemini"


# Gemini


def test_gemini_request_shape_and_reply() -> None:
    recorder = Recorder(gemini_ok())
    reply, _ = run(recorder)

    assert reply == Reply("26 November 1949", "gemini", connected=True)
    request = recorder.requests[0]
    assert request.url.path.endswith("/models/gemini-3.5-flash-lite:generateContent")
    assert request.headers["x-goog-api-key"] == "test-key"
    body = json.loads(request.content)
    assert body["systemInstruction"] == {"parts": [{"text": "Be brief."}]}
    assert [c["role"] for c in body["contents"]] == ["user", "model", "user"]


@pytest.mark.parametrize("status", [429, 500, 502, 503])
def test_gemini_retries_busy_errors_with_backoff(status: int) -> None:
    recorder = Recorder(httpx.Response(status), httpx.Response(status), gemini_ok())
    reply, sleeps = run(recorder)
    assert reply.text == "26 November 1949"
    assert sleeps == [1, 2]


def test_gemini_gives_up_after_three_attempts() -> None:
    recorder = Recorder(*[httpx.Response(503)] * 3)
    with pytest.raises(GatewayError) as caught:
        run(recorder)
    assert (caught.value.status, caught.value.temporary) == (503, True)
    assert len(recorder.requests) == 3


def test_gemini_does_not_retry_permanent_errors() -> None:
    recorder = Recorder(httpx.Response(400))
    with pytest.raises(GatewayError) as caught:
        run(recorder)
    assert caught.value.temporary is False
    assert len(recorder.requests) == 1


@pytest.mark.parametrize(
    "overrides", [{"ai_api_key": ""}, {"ai_model": "../../etc"}, {"ai_model": ""}]
)
def test_gemini_config_errors_never_call_network(overrides: dict[str, Any]) -> None:
    recorder = Recorder()
    with pytest.raises(GatewayError):
        run(recorder, **overrides)
    assert recorder.requests == []


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, json={"candidates": []}),
        httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "  "}]}}]}),
        httpx.Response(200, content=b"not json"),
        httpx.Response(200, content=b"x" * 2_000_001),
    ],
)
def test_gemini_bad_responses_are_errors(response: httpx.Response) -> None:
    with pytest.raises(GatewayError):
        run(Recorder(response))


def test_error_messages_never_contain_the_key() -> None:
    with pytest.raises(GatewayError) as caught:
        run(Recorder(httpx.Response(401, json={"error": "bad key test-key"})))
    assert "test-key" not in str(caught.value)


# OpenRouter fallback

FALLBACK = {"ai_enable_fallback": True, "ai_openrouter_key": "or-key"}


def test_fallback_used_after_gemini_stays_busy() -> None:
    recorder = Recorder(*[httpx.Response(503)] * 3, chat_ok("from openrouter"))
    reply, _ = run(recorder, **FALLBACK)

    assert reply == Reply("from openrouter", "openrouter", connected=True)
    request = recorder.requests[-1]
    assert request.url == "https://openrouter.ai/api/v1/chat/completions"
    assert request.headers["authorization"] == "Bearer or-key"
    assert json.loads(request.content)["model"] == OPENROUTER_FREE_MODEL


def test_fallback_used_on_network_failure() -> None:
    recorder = Recorder(httpx.ConnectTimeout("slow"), chat_ok("backup"))
    reply, _ = run(recorder, **FALLBACK)
    assert reply.provider == "openrouter"


@pytest.mark.parametrize(
    "overrides",
    [{}, {"ai_enable_fallback": True}, {"ai_openrouter_key": "or-key"}],
)
def test_fallback_off_unless_enabled_and_keyed(overrides: dict[str, Any]) -> None:
    recorder = Recorder(*[httpx.Response(503)] * 3)
    with pytest.raises(GatewayError):
        run(recorder, **overrides)
    assert len(recorder.requests) == 3


def test_fallback_not_used_for_permanent_gemini_errors() -> None:
    recorder = Recorder(httpx.Response(403))
    with pytest.raises(GatewayError):
        run(recorder, **FALLBACK)
    assert len(recorder.requests) == 1


# OpenAI-compatible

COMPAT = {"ai_provider": "openai_compatible", "ai_api_base": "https://api.example.com/v1/"}


def test_openai_compatible_request_and_reply() -> None:
    recorder = Recorder(chat_ok("hello"))
    reply, _ = run(recorder, ai_model="some-model", **COMPAT)

    assert reply == Reply("hello", "openai_compatible", connected=True)
    request = recorder.requests[0]
    assert request.url == "https://api.example.com/v1/chat/completions"
    assert json.loads(request.content)["model"] == "some-model"


@pytest.mark.parametrize(
    "base",
    [
        "http://api.example.com",
        "https://user:pw@api.example.com",
        "https://api.example.com?x=1",
        "",
    ],
)
def test_openai_compatible_requires_clean_https_base(base: str) -> None:
    recorder = Recorder()
    with pytest.raises(GatewayError, match="HTTPS"):
        run(recorder, ai_provider="openai_compatible", ai_api_base=base)
    assert recorder.requests == []
