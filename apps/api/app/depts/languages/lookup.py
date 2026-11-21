"""Free, keyless dictionary lookups (network only, nothing is saved).

English: dictionaryapi.dev (Wiktionary data, CC BY-SA) with Datamuse synonyms.
Hindi: the Wiktionary REST definition API (CC BY-SA) with a Tatoeba example (CC BY).
Every response is HTTPS-only (each redirect hop too), capped at 512 KB and parsed as
plain data. Callers must not hold a DB transaction while calling `lookup`.
"""

import json
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import quote, urlsplit

import httpx

from app.depts.newspaper.feeds import clean_text

TIMEOUT_SECONDS = 10.0
MAX_BYTES = 512_000
USER_AGENT = "MySoulAI-Languages/1.0 (personal learning project)"
DICTIONARY_URL = "https://api.dictionaryapi.dev/api/v2/entries/en/{word}"
DATAMUSE_URL = "https://api.datamuse.com/words?ml={word}&max=10"
WIKTIONARY_URL = "https://en.wiktionary.org/api/rest_v1/page/definition/{word}"
WIKTIONARY_PAGE = "https://en.wiktionary.org/wiki/{word}"
TATOEBA_URL = "https://tatoeba.org/en/api_v0/search?from=hin&to=eng&query={word}&limit=5"
MAX_SYNONYMS = 10


class SourceError(Exception):
    """A source could not be reached or read; the message is safe to show."""


class NotFound(Exception):
    """The source answered 404: it has no entry for the word."""


@dataclass
class Entry:
    found: bool = False
    meaning: str = ""
    pos: str = ""
    example: str = ""
    phonetic: str = ""
    synonyms: list[str] = field(default_factory=list)
    source_url: str = ""
    errors: list[str] = field(default_factory=list)


def http_client() -> httpx.Client:
    """Separate function so tests can swap in a simulated network."""
    return httpx.Client(follow_redirects=True, headers={"User-Agent": USER_AGENT})


def fetch_json(url: str, label: str) -> Any:
    """GET a JSON document. Raises NotFound for 404, SourceError for anything else wrong."""
    try:
        with http_client() as http:
            with http.stream("GET", url, timeout=TIMEOUT_SECONDS) as response:
                if response.status_code == 404:
                    raise NotFound(label)
                if response.status_code != 200:
                    raise SourceError(f"{label}: HTTP {response.status_code}")
                hops = [*response.history, response]
                if any(urlsplit(str(hop.url)).scheme != "https" for hop in hops):
                    raise SourceError(f"{label}: redirected away from HTTPS")
                body = bytearray()
                for chunk in response.iter_bytes():
                    body.extend(chunk)
                    if len(body) > MAX_BYTES:
                        raise SourceError(f"{label}: response is larger than 512 KB")
    except httpx.HTTPError as error:
        raise SourceError(f"{label}: could not be reached") from error
    try:
        return json.loads(bytes(body))
    except ValueError as error:
        raise SourceError(f"{label}: response is not valid JSON") from error


def _str(value: Any, limit: int = 500) -> str:
    return clean_text(value, limit) if isinstance(value, str) else ""


def _english(word: str) -> Entry:
    entry = Entry()
    try:
        data = fetch_json(DICTIONARY_URL.format(word=quote(word, safe="")), "Free Dictionary")
    except NotFound:
        data = None
    except SourceError as error:
        entry.errors.append(str(error))
        data = None
    if isinstance(data, list) and data and isinstance(data[0], dict):
        first = data[0]
        entry.phonetic = _str(first.get("phonetic"), 80)
        urls = first.get("sourceUrls")
        if isinstance(urls, list) and urls and isinstance(urls[0], str):
            entry.source_url = urls[0][:2000] if urls[0].startswith("https://") else ""
        for meaning in first.get("meanings") or []:
            if not isinstance(meaning, dict):
                continue
            for definition in meaning.get("definitions") or []:
                if isinstance(definition, dict) and _str(definition.get("definition")):
                    entry.found = True
                    entry.pos = _str(meaning.get("partOfSpeech"), 40)
                    entry.meaning = _str(definition.get("definition"))
                    entry.example = _str(definition.get("example"))
                    break
            if entry.found:
                break
    elif data is not None:
        entry.errors.append("Free Dictionary: unexpected response")
    if not entry.found:
        return entry
    try:
        related = fetch_json(DATAMUSE_URL.format(word=quote(word, safe="")), "Datamuse")
    except (NotFound, SourceError) as error:
        entry.errors.append(str(error) if isinstance(error, SourceError) else "Datamuse: 404")
        return entry
    if isinstance(related, list):
        words = [_str(r.get("word"), 60) for r in related if isinstance(r, dict)]
        entry.synonyms = [w for w in words if w][:MAX_SYNONYMS]
    return entry


def _hindi(word: str) -> Entry:
    entry = Entry(source_url=WIKTIONARY_PAGE.format(word=quote(word, safe="")))
    try:
        data = fetch_json(WIKTIONARY_URL.format(word=quote(word, safe="")), "Wiktionary")
    except NotFound:
        data = None
    except SourceError as error:
        entry.errors.append(str(error))
        data = None
    groups = data.get("hi") if isinstance(data, dict) else None
    for group in groups if isinstance(groups, list) else []:
        if not isinstance(group, dict):
            continue
        for definition in group.get("definitions") or []:
            if isinstance(definition, dict) and _str(definition.get("definition")):
                entry.found = True
                entry.pos = _str(group.get("partOfSpeech"), 40)
                entry.meaning = _str(definition.get("definition"))
                examples = definition.get("examples")
                if isinstance(examples, list) and examples:
                    entry.example = _str(examples[0])
                break
        if entry.found:
            break
    if not entry.found or entry.example:
        return entry
    try:
        sentences = fetch_json(TATOEBA_URL.format(word=quote(word, safe="")), "Tatoeba")
    except (NotFound, SourceError) as error:
        entry.errors.append(str(error) if isinstance(error, SourceError) else "Tatoeba: 404")
        return entry
    results = sentences.get("results") if isinstance(sentences, dict) else None
    if isinstance(results, list) and results and isinstance(results[0], dict):
        text = _str(results[0].get("text"))
        english = ""
        for group in results[0].get("translations") or []:
            for t in group if isinstance(group, list) else []:
                if isinstance(t, dict) and _str(t.get("text")):
                    english = _str(t.get("text"))
                    break
            if english:
                break
        entry.example = (f"{text} ({english})" if text and english else text)[:500]
    return entry


def lookup(word: str, language: str) -> Entry:
    """Look a word up; never raises for network trouble (see `errors`)."""
    return _hindi(word) if language == "hi" else _english(word)
