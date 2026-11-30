"""Provider-independent AI gateway, ported from legacy/core/ai_gateway.py.

Providers: "mock" (no network, clearly labelled), "gemini" (native API with
retries) and "openai_compatible". Gemini failures that look temporary can fall
back to OpenRouter's free model when enabled. Keys are never logged or returned.
"""

import hashlib
import math
import re
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Literal, TypedDict
from urllib.parse import urlparse

import httpx

from app.config import Settings, get_settings

Role = Literal["system", "user", "assistant"]
ROLES: frozenset[str] = frozenset({"system", "user", "assistant"})
MAX_RESPONSE_BYTES = 2_000_000
TEMPORARY_STATUSES = frozenset({429, 500, 502, 503, 504})
GEMINI_RETRY_STATUSES = frozenset({429, 500, 502, 503})
GEMINI_ATTEMPTS = 3
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_FREE_MODEL = "openrouter/free"
MOCK_PREFIX = "[MOCK RESPONSE — NOT REAL AI] Received: "
EMBEDDING_DIMS = 768
EMBED_BATCH = 50
GEMINI_EMBED_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/{model}:batchEmbedContents"
)
MOCK_EMBEDDING_MODEL = "mock-hash-v1"
EmbedTask = Literal["document", "query"]
_GEMINI_TASKS: dict[str, str] = {"document": "RETRIEVAL_DOCUMENT", "query": "RETRIEVAL_QUERY"}
_EMBED_WORD = re.compile(r"[a-z0-9]+")
_STOP_WORDS = frozenset(
    "a an and are as at be by for from has have in is it its of on or that the this to was "
    "were what which who why how with".split()
)


class ChatMessage(TypedDict):
    role: Role
    content: str


@dataclass(frozen=True)
class Reply:
    text: str
    provider: str
    connected: bool  # False only for the mock provider


class GatewayError(Exception):
    def __init__(self, message: str, *, temporary: bool = False, status: int | None = None) -> None:
        super().__init__(message)
        self.temporary = temporary
        self.status = status  # provider HTTP status, when there was one


def generate(
    messages: Sequence[ChatMessage],
    settings: Settings | None = None,
    client: httpx.Client | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> Reply:
    settings = settings or get_settings()
    _validate(messages)
    if settings.ai_provider == "mock":
        latest = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        return Reply(MOCK_PREFIX + latest[:200], "mock", connected=False)

    owns_client = client is None
    http = client or httpx.Client(timeout=settings.ai_timeout_seconds)
    try:
        if settings.ai_provider == "openai_compatible":
            return _openai_compatible(messages, settings, http)
        try:
            return _gemini(messages, settings, http, sleep)
        except GatewayError as error:
            fallback_ready = settings.ai_enable_fallback and bool(
                settings.ai_openrouter_key.get_secret_value().strip()
            )
            if not (error.temporary and fallback_ready):
                raise
            return _openrouter(messages, settings, http)
    finally:
        if owns_client:
            http.close()


def _validate(messages: Sequence[ChatMessage]) -> None:
    if not messages or any(
        not isinstance(m, dict)
        or m.get("role") not in ROLES
        or not isinstance(m.get("content"), str)
        for m in messages
    ):
        raise GatewayError("Invalid messages")


def _post_json(
    http: httpx.Client,
    url: str,
    payload: dict[str, Any],
    headers: dict[str, str],
    name: str,
    timeout: float | None = None,
) -> Any:
    try:
        response = http.post(url, json=payload, headers=headers, timeout=timeout or http.timeout)
    except httpx.TransportError as exc:  # connection failures and timeouts
        raise GatewayError(f"{name} request failed", temporary=True) from exc
    if response.status_code >= 400:
        raise GatewayError(
            f"{name} request failed ({response.status_code})",
            temporary=response.status_code in TEMPORARY_STATUSES,
            status=response.status_code,
        )
    if len(response.content) > MAX_RESPONSE_BYTES:
        raise GatewayError(f"{name} response too large")
    try:
        return response.json()
    except ValueError as exc:
        raise GatewayError(f"{name} returned invalid JSON") from exc


def _chat_completion_text(body: Any, name: str) -> str:
    try:
        text = body["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise GatewayError(f"{name} response had an unexpected shape") from exc
    if not isinstance(text, str) or not text.strip():
        raise GatewayError(f"Empty {name} response")
    return text


def _openai_compatible(
    messages: Sequence[ChatMessage], settings: Settings, http: httpx.Client
) -> Reply:
    base = settings.ai_api_base.rstrip("/")
    parsed = urlparse(base)
    if (
        parsed.scheme != "https"
        or not parsed.netloc
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
    ):
        raise GatewayError("API base must be a valid HTTPS URL")
    key = settings.ai_api_key.get_secret_value()
    if not key or not settings.ai_model:
        raise GatewayError("Missing AI API key or model")
    body = _post_json(
        http,
        base + "/chat/completions",
        {"model": settings.ai_model, "messages": list(messages), "stream": False},
        {"Authorization": "Bearer " + key},
        "AI provider",
    )
    return Reply(_chat_completion_text(body, "AI provider"), "openai_compatible", connected=True)


def _gemini(
    messages: Sequence[ChatMessage],
    settings: Settings,
    http: httpx.Client,
    sleep: Callable[[float], None],
) -> Reply:
    key = settings.ai_api_key.get_secret_value().strip()
    model = settings.ai_model.strip()
    if not key or not model:
        raise GatewayError("Missing Gemini key or model")
    if not model.replace("-", "").replace(".", "").replace("_", "").isalnum():
        raise GatewayError("Invalid Gemini model")

    system = [m["content"] for m in messages if m["role"] == "system"]
    contents = [
        {"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
        for m in messages
        if m["role"] != "system"
    ]
    if not contents:
        raise GatewayError("No conversation messages")
    payload: dict[str, Any] = {"contents": contents}
    if system:
        payload["systemInstruction"] = {"parts": [{"text": "\n".join(system)}]}

    url = GEMINI_URL.format(model=model)
    for attempt in range(GEMINI_ATTEMPTS):
        try:
            body = _post_json(http, url, payload, {"x-goog-api-key": key}, "Gemini")
            break
        except GatewayError as error:
            if error.status not in GEMINI_RETRY_STATUSES or attempt == GEMINI_ATTEMPTS - 1:
                raise
            sleep(2**attempt)

    try:
        parts = body["candidates"][0]["content"]["parts"]
        text = "\n".join(p["text"] for p in parts if isinstance(p.get("text"), str)).strip()
    except (KeyError, IndexError, TypeError, AttributeError) as exc:
        raise GatewayError("Gemini response had an unexpected shape") from exc
    if not text:
        raise GatewayError("Empty Gemini response")
    return Reply(text, "gemini", connected=True)


def _openrouter(messages: Sequence[ChatMessage], settings: Settings, http: httpx.Client) -> Reply:
    body = _post_json(
        http,
        OPENROUTER_URL,
        {"model": OPENROUTER_FREE_MODEL, "messages": list(messages), "stream": False},
        {
            "Authorization": "Bearer " + settings.ai_openrouter_key.get_secret_value().strip(),
            "X-Title": "MY SOUL AI",
        },
        "OpenRouter",
        # The free model is slower; the prototype allowed it at least 30 seconds.
        timeout=max(settings.ai_timeout_seconds, 30.0),
    )
    return Reply(_chat_completion_text(body, "OpenRouter"), "openrouter", connected=True)


# Embeddings (knowledge base retrieval)


@dataclass(frozen=True)
class Embeddings:
    vectors: list[list[float]]  # one L2-normalised EMBEDDING_DIMS vector per input text
    model: str  # vectors are only comparable with vectors from the same model


def embedding_model(settings: Settings | None = None) -> str | None:
    """The model `embed` would use with the current settings (None: no embeddings)."""
    settings = settings or get_settings()
    if settings.ai_provider == "mock":
        return MOCK_EMBEDDING_MODEL
    if settings.ai_provider == "gemini":
        return settings.ai_embedding_model.strip() or None
    return None


def embed(
    texts: Sequence[str],
    task: EmbedTask = "document",
    settings: Settings | None = None,
    client: httpx.Client | None = None,
) -> Embeddings:
    """Embed texts as 768-dim unit vectors. Mock: hashed bag of words (deterministic,
    no network, not semantic). Gemini: the free batchEmbedContents endpoint.
    Raises GatewayError when the provider cannot embed (callers fall back to keywords)."""
    settings = settings or get_settings()
    if not texts:
        return Embeddings([], MOCK_EMBEDDING_MODEL if settings.ai_provider == "mock" else "")
    if settings.ai_provider == "mock":
        return Embeddings([mock_vector(t) for t in texts], MOCK_EMBEDDING_MODEL)
    if settings.ai_provider != "gemini":
        raise GatewayError("Embeddings are not supported for this AI provider")
    owns_client = client is None
    http = client or httpx.Client(timeout=settings.ai_timeout_seconds)
    try:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), EMBED_BATCH):
            vectors += _gemini_embed(texts[start : start + EMBED_BATCH], task, settings, http)
        return Embeddings(vectors, settings.ai_embedding_model.strip())
    finally:
        if owns_client:
            http.close()


def _fold(word: str) -> str:
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def mock_vector(text: str) -> list[float]:
    """Hashed bag of words: each content word adds 1 at sha256(word) mod 768; normalised."""
    vector = [0.0] * EMBEDDING_DIMS
    for word in _EMBED_WORD.findall(text.lower()):
        if word in _STOP_WORDS:
            continue
        digest = hashlib.sha256(_fold(word).encode()).digest()
        vector[int.from_bytes(digest[:4], "big") % EMBEDDING_DIMS] += 1.0
    return _normalise(vector)


def _normalise(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vector))
    return [v / norm for v in vector] if norm else vector


def _gemini_embed(
    texts: Sequence[str], task: EmbedTask, settings: Settings, http: httpx.Client
) -> list[list[float]]:
    key = settings.ai_api_key.get_secret_value().strip()
    model = settings.ai_embedding_model.strip()
    if not key or not model:
        raise GatewayError("Missing Gemini key or embedding model")
    if not model.replace("-", "").replace(".", "").replace("_", "").isalnum():
        raise GatewayError("Invalid Gemini embedding model")
    payload = {
        "requests": [
            {
                "model": f"models/{model}",
                "content": {"parts": [{"text": text[:8000]}]},
                "taskType": _GEMINI_TASKS[task],
                "outputDimensionality": EMBEDDING_DIMS,
            }
            for text in texts
        ]
    }
    body = _post_json(
        http, GEMINI_EMBED_URL.format(model=model), payload, {"x-goog-api-key": key}, "Gemini"
    )
    try:
        raw = [item["values"] for item in body["embeddings"]]
    except (KeyError, TypeError) as exc:
        raise GatewayError("Gemini embedding response had an unexpected shape") from exc
    if len(raw) != len(texts) or any(
        not isinstance(v, list)
        or len(v) != EMBEDDING_DIMS
        or not all(isinstance(x, int | float) for x in v)
        for v in raw
    ):
        raise GatewayError("Gemini returned embeddings of the wrong size")
    # Truncated (768-dim) Gemini embeddings are not normalised by the API.
    return [_normalise([float(x) for x in v]) for v in raw]
