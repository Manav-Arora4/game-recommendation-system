"""
Redis Cache Client
===================
Connection pool and helpers for recommendation caching.
Designed for Upstash Redis (free tier) — uses standard redis-py protocol.
"""

import json
import logging
from typing import Any, Optional

import redis.asyncio as aioredis

from backend.config import get_settings

log = logging.getLogger(__name__)
settings = get_settings()

# Module-level pool — created once, reused across requests
_pool: Optional[aioredis.ConnectionPool] = None
_client: Optional[aioredis.Redis] = None


async def get_redis() -> Optional[aioredis.Redis]:
    """
    FastAPI dependency: returns Redis client or None if unavailable.
    Routes that use Redis degrade gracefully when Redis is not configured.
    """
    global _pool, _client

    url = (settings.REDIS_URL or "").strip()
    if not url or url.lower() in ("none", "false", "null", "undefined"):
        return None

    if _client is None:
        try:
            _pool = aioredis.ConnectionPool.from_url(
                url,
                max_connections=10,
                decode_responses=True,
            )
            _client = aioredis.Redis(connection_pool=_pool)
            await _client.ping()
            log.info("Redis connected.")
        except Exception as e:
            log.warning(f"Redis unavailable: {e}. Caching disabled.")
            _client = None

    return _client


async def cache_get(key: str, redis: Optional[aioredis.Redis]) -> Optional[Any]:
    """Get a JSON-decoded value from Redis. Returns None on miss or error."""
    if redis is None:
        return None
    try:
        raw = await redis.get(key)
        return json.loads(raw) if raw else None
    except Exception as e:
        log.debug(f"Cache GET error for {key}: {e}")
        return None


async def cache_set(
    key: str,
    value: Any,
    redis: Optional[aioredis.Redis],
    ttl: int = None,
) -> None:
    """JSON-encode and store a value in Redis with optional TTL."""
    if redis is None:
        return
    try:
        ttl = ttl or settings.REDIS_RECOMMENDATION_TTL
        await redis.setex(key, ttl, json.dumps(value, default=str))
    except Exception as e:
        log.debug(f"Cache SET error for {key}: {e}")


async def cache_delete(key: str, redis: Optional[aioredis.Redis]) -> None:
    """Delete a key from Redis."""
    if redis is None:
        return
    try:
        await redis.delete(key)
    except Exception as e:
        log.debug(f"Cache DELETE error for {key}: {e}")


def rec_cache_key(steam_id: str) -> str:
    return f"recs:v2:{steam_id}"


async def cache_delete_recs(steam_id: str, redis: Optional[aioredis.Redis]) -> None:
    """Delete every cached recommendation page for a user (one key per offset)."""
    if redis is None:
        return
    try:
        async for key in redis.scan_iter(match=f"{rec_cache_key(steam_id)}:*"):
            await redis.delete(key)
    except Exception as e:
        log.warning(f"Cache invalidation failed for {steam_id}: {e}")


def game_cache_key(app_id: int) -> str:
    return f"game:v1:{app_id}"


def search_cache_key(query: str, filters_hash: str) -> str:
    return f"search:v1:{query}:{filters_hash}"
