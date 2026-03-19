import hmac
import time
from collections import defaultdict, deque
from functools import lru_cache
from threading import Lock

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import get_settings


class RateLimiter:
    def __init__(self) -> None:
        self._requests: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def allow_request(self, client_ip: str, limit: int, window_seconds: int) -> int | None:
        now = time.monotonic()
        window_start = now - window_seconds

        with self._lock:
            bucket = self._requests[client_ip]
            while bucket and bucket[0] <= window_start:
                bucket.popleft()

            if len(bucket) >= limit:
                return max(1, int(bucket[0] + window_seconds - now))

            bucket.append(now)
            return None

    def reset(self) -> None:
        with self._lock:
            self._requests.clear()


@lru_cache
def get_rate_limiter() -> RateLimiter:
    return RateLimiter()


class SharedSecretMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        settings = get_settings()

        if request.url.path in settings.public_paths:
            return await call_next(request)

        if not settings.shared_secret:
            return JSONResponse(
                status_code=503,
                content={"detail": "SHARED_SECRET is not configured."},
            )

        provided_secret = request.headers.get(settings.auth_header_name)
        if not provided_secret or not hmac.compare_digest(provided_secret, settings.shared_secret):
            return JSONResponse(status_code=401, content={"detail": "Unauthorized"})

        return await call_next(request)


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app) -> None:
        super().__init__(app)
        self._rate_limiter = get_rate_limiter()

    async def dispatch(self, request: Request, call_next):
        settings = get_settings()
        if request.url.path in settings.public_paths:
            response = await call_next(request)
            self._add_security_headers(response)
            return response

        client_ip = request.client.host if request.client else "unknown"
        retry_after = self._rate_limiter.allow_request(
            client_ip=client_ip,
            limit=settings.rate_limit_requests,
            window_seconds=settings.rate_limit_window_seconds,
        )
        if retry_after is not None:
            response = JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded"},
            )
            response.headers["Retry-After"] = str(retry_after)
            self._add_security_headers(response)
            return response

        response = await call_next(request)
        self._add_security_headers(response)
        return response

    @staticmethod
    def _add_security_headers(response) -> None:
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Cache-Control"] = "no-store"
