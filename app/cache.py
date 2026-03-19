import hashlib
import json
import logging
from threading import Lock
from typing import Protocol

from redis.asyncio import Redis

logger = logging.getLogger(__name__)


class DuplicateRequestCache(Protocol):
    async def get(self, key: str) -> str | None: ...

    async def set(self, key: str, value: str, ttl_seconds: int) -> None: ...


class InMemoryDuplicateRequestCache:
    def __init__(self) -> None:
        self._values: dict[str, str] = {}
        self._lock = Lock()

    async def get(self, key: str) -> str | None:
        with self._lock:
            return self._values.get(key)

    async def set(self, key: str, value: str, ttl_seconds: int) -> None:
        del ttl_seconds
        with self._lock:
            self._values[key] = value

    def reset(self) -> None:
        with self._lock:
            self._values.clear()


class RedisDuplicateRequestCache:
    def __init__(self, client: Redis) -> None:
        self._client = client

    async def get(self, key: str) -> str | None:
        try:
            return await self._client.get(key)
        except Exception:
            logger.exception("Redis read failed")
            return None

    async def set(self, key: str, value: str, ttl_seconds: int) -> None:
        try:
            await self._client.set(key, value, ex=ttl_seconds)
        except Exception:
            logger.exception("Redis write failed")


def build_dedupe_key(provider: str, model: str, prompt: str, text: str) -> str:
    payload = json.dumps(
        {
            "provider": provider,
            "model": model,
            "prompt": prompt,
            "text": text,
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    return f"dream-analysis:{digest}"
