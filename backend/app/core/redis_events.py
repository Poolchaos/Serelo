# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Redis Pub/Sub Event Bus for Real-Time Updates

Provides a centralized event publishing and subscription mechanism
for pushing real-time updates to clients via Server-Sent Events (SSE).
"""
import json
import logging
from typing import Any, AsyncGenerator, Dict

import redis.asyncio as redis
from app.core.config import settings

logger = logging.getLogger(__name__)


class RedisEventBus:
    """
    Redis Pub/Sub event bus for real-time communication.

    Publishes events to user-specific channels that are consumed
    by SSE endpoints and pushed to connected clients.
    """

    def __init__(self):
        """Initialize Redis client for pub/sub operations."""
        self._redis: redis.Redis | None = None

    async def _get_redis(self) -> redis.Redis:
        """Get or create Redis connection."""
        if self._redis is None:
            self._redis = redis.Redis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=5,
                socket_keepalive=True,
            )
        return self._redis

    async def publish(self, channel: str, event: Dict[str, Any]) -> int:
        """
        Publish an event to a Redis channel.

        Args:
            channel: Channel name (e.g., "events:user123")
            event: Event data dictionary to publish

        Returns:
            Number of subscribers that received the message

        Example:
            await event_bus.publish("events:user123", {
                "type": "job_update",
                "jobId": "abc123",
                "status": "processing",
                "progress": 0.5,
                "message": "Generating outline..."
            })
        """
        try:
            client = await self._get_redis()
            message = json.dumps(event)
            subscribers = await client.publish(channel, message)
            logger.debug(f"Published event to {channel}: {event.get('type')} (subscribers: {subscribers})")
            return subscribers
        except Exception as e:
            logger.error(f"Failed to publish event to {channel}: {e}")
            raise

    async def subscribe(self, channel: str) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Subscribe to a Redis channel and yield events.

        Args:
            channel: Channel name to subscribe to

        Yields:
            Parsed event dictionaries from the channel

        Example:
            async for event in event_bus.subscribe("events:user123"):
                print(f"Received: {event}")
        """
        client = await self._get_redis()
        pubsub = client.pubsub()

        try:
            await pubsub.subscribe(channel)
            logger.info(f"Subscribed to channel: {channel}")

            async for message in pubsub.listen():
                if message["type"] == "message":
                    try:
                        event = json.loads(message["data"])
                        yield event
                    except json.JSONDecodeError as e:
                        logger.error(f"Failed to parse event from {channel}: {e}")
                        continue
        except Exception as e:
            logger.error(f"Error in subscription to {channel}: {e}")
            raise
        finally:
            await pubsub.unsubscribe(channel)
            await pubsub.close()
            logger.info(f"Unsubscribed from channel: {channel}")

    async def close(self):
        """Close Redis connection."""
        if self._redis:
            await self._redis.close()
            self._redis = None
            logger.info("Redis event bus connection closed")


# Global singleton instance
event_bus = RedisEventBus()


# Helper function for publishing job events
async def publish_job_event(
    user_id: str,
    job_id: str,
    event_type: str,
    status: str | None = None,
    progress: float | None = None,
    message: str | None = None,
    post_id: str | None = None,
    error: str | None = None,
    **kwargs
):
    """
    Publish a standardized job status event.

    Args:
        user_id: User ID to send the event to
        job_id: Job ID being updated
        event_type: Event type (job_update, job_complete, job_failed)
        status: Job status (processing, completed, failed)
        progress: Progress value (0.0 to 1.0)
        message: Human-readable status message
        post_id: Post ID (for completion events)
        error: Error message (for failure events)
        **kwargs: Additional event data

    Example:
        await publish_job_event(
            user_id="user123",
            job_id="job456",
            event_type="job_update",
            status="processing",
            progress=0.3,
            message="(2/8) Drafting section: Introduction"
        )
    """
    event = {
        "type": event_type,
        "jobId": job_id,
        "timestamp": kwargs.pop("timestamp", None),
    }

    if status is not None:
        event["status"] = status
    if progress is not None:
        event["progress"] = progress
    if message is not None:
        event["message"] = message
    if post_id is not None:
        event["postId"] = post_id
    if error is not None:
        event["error"] = error

    # Add any additional fields
    event.update(kwargs)

    channel = f"events:{user_id}"
    await event_bus.publish(channel, event)
