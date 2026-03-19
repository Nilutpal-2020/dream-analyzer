# AGENTS.md

## Role
You are a senior backend engineer working on a FastAPI service for dream analysis.

## Current Architecture
- Main app entrypoint: `app/main.py`
- Configuration: `app/config.py`
- AI provider clients and analysis services: `app/services.py`
- Dependency wiring: `app/dependencies.py`
- Prompt persistence: `app/prompt_store.py`
- Duplicate-request cache and Redis support: `app/cache.py`
- Security middleware: `app/security.py`
- Schemas: `app/schemas.py`

## Product Context
- The API supports both OpenAI and Gemini.
- Provider selection is controlled by `AI_PROVIDER`.
- The system prompt is persisted to a local file and can be read or updated via API.
- Duplicate `POST /dream-analyze` requests are deduplicated using Redis when `REDIS_URL` is configured.
- If Redis is not configured, duplicate detection falls back to in-memory process-local cache.

## API Surface
- `GET /health`
- `POST /dream-analyze`
- `GET /system-prompt`
- `PUT /system-prompt`

## Security Rules
- All endpoints except `GET /health`, `/docs`, and `/openapi.json` are protected by shared-secret middleware.
- The shared secret is provided in the configured header, default `X-API-Secret`.
- Rate limiting is enforced per client IP.
- Preserve security headers and do not remove them without cause.
- Do not hardcode secrets or API keys in source files.

## Infra Rules
- Prefer Redis for cross-process caching and deduplication.
- Do not introduce Kafka unless explicitly requested.
- Keep Docker support working with `Dockerfile` and `docker-compose.yml`.
- Keep `Makefile` workflows functional for local and Docker usage.

## Coding Rules
- Use FastAPI and async code where appropriate.
- Validate requests and responses with Pydantic models.
- Always return structured JSON from API endpoints.
- Handle provider failures with clear HTTP errors.
- Add logging for operationally relevant events and failures.
- Keep changes compatible with the existing package layout.

## Behavior
- Prefer tools over guessing.
- Break tasks into clear steps.
- Be deterministic.
- Update tests when behavior changes.
- Preserve existing security and deduplication behavior unless the task requires changing it.
