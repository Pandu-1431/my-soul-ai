from functools import lru_cache
from typing import Literal

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="MYSOUL_", extra="ignore")

    env: str = "development"
    database_url: str = "postgresql+psycopg://localhost:5432/mysoul_dev"
    # Until authentication (M3), every request acts as this single owner.
    owner_email: str = "owner@localhost"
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
    # Send relevant saved memories to the AI provider (prototype: MY_SOUL_AI_SHARE_MEMORIES=1).
    ai_share_memories: bool = False

    @field_validator("ai_provider", mode="before")
    @classmethod
    def accept_prototype_provider_name(cls, value: object) -> object:
        return "gemini" if value == "gemini_native" else value


@lru_cache
def get_settings() -> Settings:
    return Settings()
