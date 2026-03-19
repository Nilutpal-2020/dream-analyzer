# Dream Analyzer

FastAPI service that analyzes dream descriptions with the OpenAI Responses API.

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
```

Generate a shared secret:

```bash
openssl rand -hex 16
```

Set the provider API key and `SHARED_SECRET` in `.env`, then run:

```bash
uvicorn app.main:app --reload
```

Or use `make`:

```bash
make install
make run
```

## Docker

Build and start the API with Redis:

```bash
docker compose up --build -d
```

Or via `make`:

```bash
make docker-build
make docker-up
```

Stop the stack:

```bash
make docker-down
```

The compose setup exposes:

- API on `http://localhost:8000`
- Redis on `localhost:6379`

Inside Docker Compose, the API uses `REDIS_URL=redis://redis:6379/0`.

For background execution with `nohup`:

```bash
make start
make logs
make stop
```

## Provider Configuration

The API can use either OpenAI or Gemini.

OpenAI:

```env
AI_PROVIDER=openai
OPENAI_API_KEY=your-openai-api-key
OPENAI_MODEL=gpt-4.1-mini
```

Gemini:

```env
AI_PROVIDER=gemini
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL=gemini-2.5-flash
```

## Endpoints

- `GET /health`
- `POST /dream-analyze`
- `GET /system-prompt`
- `PUT /system-prompt`

## Security

All endpoints except `GET /health` require the shared secret header:

```text
X-API-Secret: your-secret
```

Rate limiting is enabled per client IP. Defaults:

- `60` requests per `60` seconds

Response hardening headers are also added:

- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Cache-Control: no-store`

## Redis Deduplication

If `REDIS_URL` is configured, duplicate `POST /dream-analyze` requests reuse the cached analysis when the request text, provider, model, and current system prompt all match.

```env
REDIS_URL=redis://localhost:6379/0
DEDUPE_TTL_SECONDS=3600
```

If Redis is not configured, the app uses an in-memory duplicate cache for the current process only.

Example request:

```json
{
  "text": "I dreamed I was flying over the ocean while chasing a clock."
}
```

Update the prompt:

```json
{
  "prompt": "You are a careful dream analyst. Respond with interpretation, symbols, and a short summary."
}
```
