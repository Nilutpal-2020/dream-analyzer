from functools import lru_cache

from google import genai
from openai import AsyncOpenAI
from redis.asyncio import from_url

from app.cache import (
    DuplicateRequestCache,
    InMemoryDuplicateRequestCache,
    RedisDuplicateRequestCache,
)
from app.config import get_settings
from app.prompt_store import PromptStore
from app.services import (
    DreamAnalysisService,
    GeminiDreamAnalysisService,
    OpenAIDreamAnalysisService,
)


@lru_cache
def get_prompt_store() -> PromptStore:
    settings = get_settings()
    return PromptStore(settings.system_prompt_file)


@lru_cache
def get_duplicate_request_cache() -> DuplicateRequestCache:
    settings = get_settings()
    if settings.redis_url:
        return RedisDuplicateRequestCache(from_url(settings.redis_url, decode_responses=True))
    return InMemoryDuplicateRequestCache()


def get_dream_analysis_service() -> DreamAnalysisService:
    settings = get_settings()
    prompt_store = get_prompt_store()

    if settings.ai_provider == "gemini":
        if not settings.gemini_api_key:
            raise RuntimeError("GEMINI_API_KEY is required when AI_PROVIDER=gemini")
        client = genai.Client(api_key=settings.gemini_api_key)
        return GeminiDreamAnalysisService(
            client=client,
            model=settings.gemini_model,
            prompt_provider=prompt_store.get_prompt,
        )

    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is required when AI_PROVIDER=openai")

    client = AsyncOpenAI(
        api_key=settings.openai_api_key,
        timeout=settings.openai_timeout_seconds,
    )
    return OpenAIDreamAnalysisService(
        client=client,
        model=settings.openai_model,
        prompt_provider=prompt_store.get_prompt,
    )
