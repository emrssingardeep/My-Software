"""Shared async Redis client."""

from __future__ import annotations

from typing import AsyncGenerator

import redis.asyncio as redis

from app.config import get_settings

settings = get_settings()

# Process-global Redis client.  The URL may embed a password (``redis://:pw@host``)
# which ``redis.from_url`` honours automatically.
redis_client: redis.Redis = redis.from_url(
    settings.redis_url,
    decode_responses=True,
)


async def get_redis() -> AsyncGenerator[redis.Redis, None]:
    """FastAPI dependency: yield the shared Redis client."""

    yield redis_client
