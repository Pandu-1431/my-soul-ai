"""MY SOUL AI provider-independent, standard-library AI gateway."""
import json
import os
import urllib.error
import urllib.parse
import urllib.request


class GatewayError(Exception):
    pass


def _original_generate(messages, provider=None, timeout=20):
    """Return (text, connected). No secrets are logged or returned."""
    provider = (provider or os.getenv('MY_SOUL_AI_PROVIDER', 'mock')).lower()
    if not isinstance(messages, list) or not messages or any(
        not isinstance(m, dict) or m.get('role') not in ('system', 'user', 'assistant')
        or not isinstance(m.get('content'), str) for m in messages
    ):
        raise GatewayError('Invalid messages')
    if provider == 'mock':
        latest = next((m['content'] for m in reversed(messages) if m['role'] == 'user'), '')
        return '[MOCK RESPONSE — NOT REAL AI] Received: ' + latest[:200], False
    if provider == 'gemini_native':
        return _generate_gemini_native(messages, timeout)
    if provider != 'openai_compatible':
        raise GatewayError('Unsupported provider')
    base = os.getenv('MY_SOUL_AI_API_BASE', '').rstrip('/')
    key = os.getenv('MY_SOUL_AI_API_KEY', '')
    model = os.getenv('MY_SOUL_AI_MODEL', '')
    parsed = urllib.parse.urlparse(base)
    if parsed.scheme != 'https' or not parsed.netloc or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise GatewayError('API base must be a valid HTTPS URL')
    if not key or not model:
        raise GatewayError('Missing AI API key or model')
    payload = json.dumps({'model': model, 'messages': messages, 'stream': False}).encode()
    req = urllib.request.Request(base + '/chat/completions', data=payload,
        headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read(2_000_001)
        if len(body) > 2_000_000:
            raise GatewayError('AI response too large')
        obj = json.loads(body)
        text = obj['choices'][0]['message']['content']
        if not isinstance(text, str) or not text.strip():
            raise GatewayError('Empty AI response')
        return text, True
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, ValueError, KeyError, IndexError, TypeError) as exc:
        raise GatewayError('AI provider request failed') from exc

def _generate_gemini_native(messages, timeout):
    key = os.getenv('MY_SOUL_AI_API_KEY', '').strip()
    model = os.getenv('MY_SOUL_AI_MODEL', 'gemini-3.5-flash-lite').strip()

    if not key or not model:
        raise GatewayError('Missing Gemini key or model')
    if not model.replace('-', '').replace('.', '').replace('_', '').isalnum():
        raise GatewayError('Invalid Gemini model')

    system = []
    contents = []
    for item in messages:
        role = item['role']
        if role == 'system':
            system.append(item['content'])
        else:
            contents.append({
                'role': 'model' if role == 'assistant' else 'user',
                'parts': [{'text': item['content']}]
            })

    if not contents:
        raise GatewayError('No conversation messages')

    payload = {'contents': contents}
    if system:
        payload['systemInstruction'] = {
            'parts': [{'text': chr(10).join(system)}]
        }

    url = (
        'https://generativelanguage.googleapis.com'
        '/v1beta/models/' + model + ':generateContent'
    )
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode('utf-8'),
        headers={
            'Content-Type': 'application/json',
            'x-goog-api-key': key
        },
        method='POST'
    )

    try:
        import time
        for attempt in range(3):
            try:
                with urllib.request.urlopen(request, timeout=timeout) as response:
                    body = response.read(2000001)
                break
            except urllib.error.HTTPError as error:
                if error.code not in (429, 500, 502, 503) or attempt == 2:
                    raise
                time.sleep(2 ** attempt)
        if len(body) > 2000000:
            raise GatewayError('Gemini response too large')

        data = json.loads(body)
        parts = data['candidates'][0]['content']['parts']
        answer = chr(10).join(
            part['text'] for part in parts
            if isinstance(part.get('text'), str)
        ).strip()

        if not answer:
            raise GatewayError('Empty Gemini response')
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
        raise GatewayError('Gemini native request failed') from error


def generate(messages, provider=None, timeout=20):
    selected = (provider or os.getenv("MY_SOUL_AI_PROVIDER", "mock")).lower()
    if selected != "gemini_native":
        return _original_generate(messages, provider=provider, timeout=timeout)

    try:
        return _original_generate(messages, provider=provider, timeout=timeout)
    except GatewayError as error:
        import urllib.error
        cause = error.__cause__
        temporary = (
            isinstance(cause, urllib.error.HTTPError)
            and cause.code in (429, 500, 502, 503, 504)
        ) or (
            not isinstance(cause, urllib.error.HTTPError)
            and isinstance(
                cause,
                (urllib.error.URLError, TimeoutError)
            )
        )
        if not temporary:
            raise
        if os.getenv("MY_SOUL_AI_ENABLE_FALLBACK", "0") != "1":
            raise
        if not os.getenv("MY_SOUL_AI_OPENROUTER_KEY", "").strip():
            raise
        from core.openrouter_fallback import generate_openrouter
        return generate_openrouter(
            messages,
            timeout=max(timeout, 30)
        )


