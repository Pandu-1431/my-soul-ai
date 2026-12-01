"""Check production settings before a deploy.

Usage (from apps/api, with the production values in the environment):
    .venv/bin/python -m app.ops.preflight

Prints findings without ever printing a secret value; exits 1 if any is an error.
"""

import sys
from dataclasses import dataclass
from typing import Literal

from sqlalchemy.engine import make_url

from app.config import Settings, get_settings

LOCAL_HOSTS = frozenset({"", "localhost", "127.0.0.1", "::1"})


@dataclass(frozen=True)
class Finding:
    level: Literal["error", "warning"]
    message: str


def check(settings: Settings) -> list[Finding]:
    found: list[Finding] = []

    def error(message: str) -> None:
        found.append(Finding("error", message))

    def warn(message: str) -> None:
        found.append(Finding("warning", message))

    if settings.env != "production":
        error("MYSOUL_ENV must be 'production' (cookies are only marked Secure then)")

    database = make_url(settings.database_url)
    if (database.host or "") in LOCAL_HOSTS:
        error("MYSOUL_DATABASE_URL points at a local database")
    elif database.query.get("sslmode") not in ("require", "verify-ca", "verify-full"):
        warn("MYSOUL_DATABASE_URL has no sslmode=require; use TLS to the hosted database")
    if database.password is None and (database.host or "") not in LOCAL_HOSTS:
        error("MYSOUL_DATABASE_URL has no password")

    if settings.ai_provider == "mock":
        warn("MYSOUL_AI_PROVIDER is mock: every AI answer will be labelled as not real AI")
    elif not settings.ai_api_key.get_secret_value():
        error("MYSOUL_AI_API_KEY is empty but a real AI provider is selected")

    if not settings.trust_proxy_headers:
        warn("MYSOUL_TRUST_PROXY_HEADERS is false: login rate limits see the proxy, not the client")
    if any("localhost" in o or "127.0.0.1" in o for o in settings.allowed_origins):
        warn("MYSOUL_ALLOWED_ORIGINS still lists localhost")

    if settings.connector_email == "smtp":
        if not (settings.smtp_host and settings.smtp_from):
            error("Email is set to smtp but MYSOUL_SMTP_HOST or MYSOUL_SMTP_FROM is empty")
        if not settings.smtp_password.get_secret_value():
            error("Email is set to smtp but MYSOUL_SMTP_PASSWORD is empty")
    elif settings.connector_email == "fake":
        error("MYSOUL_CONNECTOR_EMAIL=fake would pretend to send mail; use disabled or smtp")
    if settings.export_dir:
        warn("MYSOUL_EXPORT_DIR is set: serverless hosting has no persistent local disk")
    return found


def main() -> None:
    findings = check(get_settings())
    for finding in findings:
        print(f"{finding.level.upper():8} {finding.message}")
    errors = sum(f.level == "error" for f in findings)
    print(f"{errors} error(s), {len(findings) - errors} warning(s)")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
