from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="MYSOUL_", extra="ignore")

    env: str = "development"
    database_url: str = "postgresql+psycopg://localhost:5432/mysoul_dev"
    # Until authentication (M3), every request acts as this single owner.
    owner_email: str = "owner@localhost"


@lru_cache
def get_settings() -> Settings:
    return Settings()
