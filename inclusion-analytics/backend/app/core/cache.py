"""
Metrics caching service — supports Redis with graceful in-memory fallback.

Provides:
- `get_metrics_cache`: retrieves cached JSON object if present and fresh
- `set_metrics_cache`: stores JSON object with TTL (default 300s)
- `invalidate_tenant_cache`: flushes all cached metrics for a specific tenant
"""
from __future__ import annotations

import json
import logging
import time
import uuid
from typing import Any, Optional

from app.config import get_settings

logger = logging.getLogger(__name__)

# In-memory cache fallback: {cache_key: (value, expiry_timestamp)}
_in_memory_cache: dict[str, tuple[dict[str, Any], float]] = {}
_redis_unavailable_until: float = 0.0


def _get_redis_client():
    """Lazily instantiate async redis client with circuit-breaker fallback."""
    global _redis_unavailable_until
    if time.time() < _redis_unavailable_until:
        return None

    try:
        settings = get_settings()
        if not settings.redis_url:
            return None
        import redis.asyncio as aioredis
        return aioredis.from_url(
            settings.redis_url,
            socket_connect_timeout=0.5,
            socket_timeout=0.5,
        )
    except Exception as exc:
        _redis_unavailable_until = time.time() + 60.0
        logger.debug("Redis unavailable, using in-memory cache fallback: %s", exc)
        return None


async def get_metrics_cache(key: str) -> Optional[dict[str, Any]]:
    """Retrieve cached payload by key."""
    # 1. Try Redis first
    client = _get_redis_client()
    if client is not None:
        try:
            raw = await client.get(key)
            await client.aclose()
            if raw:
                return json.loads(raw)
        except Exception as exc:
            global _redis_unavailable_until
            _redis_unavailable_until = time.time() + 60.0
            logger.debug("Redis get failed for %s: %s", key, exc)

    # 2. In-memory fallback
    item = _in_memory_cache.get(key)
    if item is not None:
        val, expiry = item
        if time.time() < expiry:
            return val
        else:
            _in_memory_cache.pop(key, None)

    return None


async def set_metrics_cache(
    key: str, data: dict[str, Any], ttl_seconds: int = 300
) -> None:
    """Store payload with time-to-live."""
    # 1. Try Redis first
    client = _get_redis_client()
    if client is not None:
        try:
            serialized = json.dumps(data)
            await client.setex(key, ttl_seconds, serialized)
            await client.aclose()
            return
        except Exception as exc:
            logger.debug("Redis set failed for %s: %s", key, exc)

    # 2. In-memory fallback
    _in_memory_cache[key] = (data, time.time() + ttl_seconds)


async def invalidate_tenant_cache(tenant_id: uuid.UUID | str) -> int:
    """
    Invalidate all metric cache keys for a given tenant.
    Called when a new dataset is uploaded or recomputed.
    """
    prefix = f"metrics:{str(tenant_id)}:"
    count = 0

    # 1. Invalidate Redis keys
    client = _get_redis_client()
    if client is not None:
        try:
            pattern = f"{prefix}*"
            keys = [k async for k in client.scan_iter(match=pattern)]
            if keys:
                count += await client.delete(*keys)
            await client.aclose()
        except Exception as exc:
            logger.debug("Redis invalidation failed for %s: %s", prefix, exc)

    # 2. Invalidate In-Memory keys
    to_delete = [k for k in _in_memory_cache if k.startswith(prefix)]
    for k in to_delete:
        _in_memory_cache.pop(k, None)
        count += 1

    logger.info("Invalidated %d cache keys for tenant %s", count, tenant_id)
    return count

