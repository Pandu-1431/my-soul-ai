"""Optional free-only OpenRouter fallback for MY SOUL AI."""
import json
import os
import urllib.error
import urllib.request


def generate_openrouter(messages, timeout=30):
    from core.ai_gateway import GatewayError

    key = os.getenv("MY_SOUL_AI_OPENROUTER_KEY", "").strip()
    if not key:
        raise GatewayError("OpenRouter key missing")

    model = "openrouter/free"
    payload = json.dumps({
        "model": model,
        "messages": messages,
        "stream": False
    }).encode("utf-8")

    request = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=payload,
        headers={
            "Authorization": "Bearer " + key,
            "Content-Type": "application/json",
            "X-Title": "MY SOUL AI"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read(2000001)
        if len(body) > 2000000:
            raise GatewayError("OpenRouter response too large")
        result = json.loads(body)
        answer = result["choices"][0]["message"]["content"]
        if not isinstance(answer, str) or not answer.strip():
            raise GatewayError("Empty OpenRouter response")
        return answer, True
    except (
        urllib.error.HTTPError,
        urllib.error.URLError,
        TimeoutError,
        ValueError,
        KeyError,
        IndexError,
        TypeError
    ) as error:
        raise GatewayError("OpenRouter request failed") from error
