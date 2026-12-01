from functools import lru_cache
from typing import Literal

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="MYSOUL_", extra="ignore")

    env: str = "development"
    database_url: str = "postgresql+psycopg://localhost:5432/mysoul_dev"
    # Login sessions.
    session_days: int = 30
    # Browser origins allowed to call the API besides the API's own origin
    # (the Next.js dev server proxies /api from port 3000).
    allowed_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    # Use X-Forwarded-For for the client address. Only enable behind a proxy that
    # overwrites it (Vercel does); otherwise clients could fake their address.
    trust_proxy_headers: bool = False
    # "Today" for study plans and overdue revisions; servers (Vercel) run on UTC.
    timezone: str = "Asia/Kolkata"

    # AI gateway (ported from the prototype's MY_SOUL_AI_* settings).
    # "mock" never contacts a provider and labels its replies as not real AI.
    ai_provider: Literal["mock", "gemini", "openai_compatible"] = "mock"
    ai_api_key: SecretStr = SecretStr("")
    ai_model: str = "gemini-3.5-flash-lite"
    ai_api_base: str = ""  # openai_compatible only, must be HTTPS
    ai_timeout_seconds: float = 20.0
    # Free OpenRouter fallback when Gemini is temporarily unavailable; off by default.
    ai_enable_fallback: bool = False
    ai_openrouter_key: SecretStr = SecretStr("")
    # Knowledge-base embeddings (Gemini provider only; free tier, same key as above).
    ai_embedding_model: str = "gemini-embedding-001"

    # Connectors (M8). Everything external is "disabled" until configured, and every use
    # still needs the owner's approval (app/approvals). "fake" keeps mail in memory for tests.
    connector_email: Literal["disabled", "fake", "smtp"] = "disabled"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: SecretStr = SecretStr("")
    smtp_from: str = ""  # the address mail is sent as
    # Folder for calendar (.ics) and document files; empty disables both. Keep it outside the repo.
    export_dir: str = ""

    @field_validator("ai_provider", mode="before")
    @classmethod
    def accept_prototype_provider_name(cls, value: object) -> object:
        return "gemini" if value == "gemini_native" else value

    @property
    def cookie_secure(self) -> bool:
        # Browsers accept Secure cookies on http://localhost, but keep dev simple.
        return self.env != "development"


@lru_cache
def get_settings() -> Settings:
    return Settings()
