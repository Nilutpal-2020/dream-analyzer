import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from openai import OpenAIError

from app.cache import DuplicateRequestCache, build_dedupe_key
from app.config import get_settings
from app.dependencies import (
    get_dream_analysis_service,
    get_duplicate_request_cache,
    get_prompt_store,
)
from app.logging_config import configure_logging
from app.prompt_store import PromptStore
from app.schemas import (
    DreamAnalyzeRequest,
    DreamAnalyzeResponse,
    HealthResponse,
    SystemPromptResponse,
    UpdateSystemPromptRequest,
)
from app.security import RateLimitMiddleware, SharedSecretMiddleware
from app.services import DreamAnalysisService

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    configure_logging()
    logger.info("Starting dream analyzer service")
    yield


app = FastAPI(title="Dream Analyzer API", lifespan=lifespan)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(SharedSecretMiddleware)


@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    return HealthResponse(status="ok")


@app.get("/system-prompt", response_model=SystemPromptResponse)
async def get_system_prompt(
    prompt_store: PromptStore = Depends(get_prompt_store),
) -> SystemPromptResponse:
    return SystemPromptResponse(prompt=prompt_store.get_prompt())


@app.put("/system-prompt", response_model=SystemPromptResponse)
async def update_system_prompt(
    payload: UpdateSystemPromptRequest,
    prompt_store: PromptStore = Depends(get_prompt_store),
) -> SystemPromptResponse:
    try:
        prompt = prompt_store.update_prompt(payload.prompt)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return SystemPromptResponse(prompt=prompt)


@app.post("/dream-analyze", response_model=DreamAnalyzeResponse)
async def analyze_dream(
    payload: DreamAnalyzeRequest,
    service: DreamAnalysisService = Depends(get_dream_analysis_service),
    duplicate_cache: DuplicateRequestCache = Depends(get_duplicate_request_cache),
) -> DreamAnalyzeResponse:
    cache_key = build_dedupe_key(
        provider=service.provider,
        model=service.model,
        prompt=service.prompt,
        text=payload.text,
    )
    cached_analysis = await duplicate_cache.get(cache_key)
    if cached_analysis is not None:
        return DreamAnalyzeResponse(analysis=cached_analysis, model=service.model)

    try:
        analysis = await service.analyze(payload.text)
    except OpenAIError as exc:
        raise HTTPException(status_code=502, detail="OpenAI request failed") from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail="AI provider request failed") from exc

    await duplicate_cache.set(cache_key, analysis, ttl_seconds=get_settings().dedupe_ttl_seconds)
    return DreamAnalyzeResponse(analysis=analysis, model=service.model)
