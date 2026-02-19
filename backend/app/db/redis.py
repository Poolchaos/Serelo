# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Redis async client setup and connection utilities."""
from typing import Optional

from redis.asyncio import Redis, ConnectionPool
from redis.exceptions import ConnectionError, TimeoutError

from app.core.config import settings

# Global Redis client instance
_redis_client: Optional[Redis] = None
_connection_pool: Optional[ConnectionPool] = None


async def connect_to_redis() -> None:
    """Establish connection to Redis.

    Called during application startup to initialize the Redis connection.
    """
    global _redis_client, _connection_pool

    try:
        # Create connection pool
        _connection_pool = ConnectionPool.from_url(
            settings.REDIS_URL,
            decode_responses=True,
            max_connections=10,
            socket_connect_timeout=5
        )

        # Create Redis client
        _redis_client = Redis(connection_pool=_connection_pool)

        # Verify connection by pinging
        await _redis_client.ping()

        # RT-30: Mask password in Redis URL before logging
        from urllib.parse import urlparse, urlunparse
        _parsed = urlparse(settings.REDIS_URL)
        if _parsed.password:
            _masked = urlunparse(_parsed._replace(
                netloc=f"{_parsed.username or ''}:****@{_parsed.hostname}:{_parsed.port or 6379}"
            ))
        else:
            _masked = settings.REDIS_URL
        print(f"✅ Connected to Redis: {_masked}")
    except (ConnectionError, TimeoutError) as e:
        print(f"❌ Failed to connect to Redis: {e}")
        raise


async def close_redis_connection() -> None:
    """Close Redis connection.

    Called during application shutdown to cleanly close the Redis connection.
    """
    global _redis_client, _connection_pool

    if _redis_client:
        await _redis_client.close()
        _redis_client = None
        print("✅ Closed Redis connection")

    if _connection_pool:
        await _connection_pool.disconnect()
        _connection_pool = None


def get_redis() -> Redis:
    """Get Redis client instance.

    Returns:
        Redis: Redis client instance

    Raises:
        RuntimeError: If Redis client is not initialized
    """
    if _redis_client is None:
        raise RuntimeError("Redis client is not initialized. Call connect_to_redis() first.")

    return _redis_client
