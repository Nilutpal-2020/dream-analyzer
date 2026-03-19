from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    ai_provider: Literal["openai", "gemini"] = "openai"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4.1-mini"
    openai_timeout_seconds: float = 30.0
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.5-flash"
    system_prompt_file: str = "data/system_prompt.txt"
    shared_secret: str | None = None
    auth_header_name: str = "X-API-Secret"
    rate_limit_requests: int = 60
    rate_limit_window_seconds: int = 60
    public_paths: tuple[str, ...] = ("/health", "/docs", "/openapi.json",)
    redis_url: str | None = None
    dedupe_ttl_seconds: int = 3600

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
