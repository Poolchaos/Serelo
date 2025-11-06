# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Concurrency management for bulk operations."""
import asyncio
import logging
from typing import Dict, Optional
from datetime import datetime, timedelta

import redis.asyncio as redis
from bson import ObjectId

from app.core.config import get_settings


logger = logging.getLogger(__name__)


class ConcurrencyManager:
    """Manages concurrency limits for bulk operations based on user plans."""

    # Plan-based concurrency limits (as specified in requirements)
    PLAN_LIMITS = {
        "free": 1,
        "starter": 3,
        "pro": 10
    }

    def __init__(self):
        self.settings = get_settings()
        self._redis_client: Optional[redis.Redis] = None

    async def get_redis_client(self) -> redis.Redis:
        """Get or create Redis client for concurrency management."""
        if self._redis_client is None:
            self._redis_client = redis.from_url(
                self.settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True
            )
        return self._redis_client

    def _get_semaphore_key(self, user_id: str) -> str:
        """Generate Redis key for user's concurrency semaphore."""
        return f"concurrency:user:{user_id}"

    def _get_lock_key(self, user_id: str, job_id: str) -> str:
        """Generate Redis key for individual job lock."""
        return f"concurrency:user:{user_id}:job:{job_id}"

    async def get_user_concurrency_limit(self, user_plan: str) -> int:
        """Get concurrency limit for user's plan."""
        return self.PLAN_LIMITS.get(user_plan, self.PLAN_LIMITS["free"])

    async def acquire_job_slot(self, user_id: str, user_plan: str, job_id: str, timeout: int = 3600) -> bool:
        """
        Acquire a concurrency slot for a job.

        Args:
            user_id: User's MongoDB ObjectId as string
            user_plan: User's subscription plan
            job_id: Job's MongoDB ObjectId as string
            timeout: Maximum time job can hold slot (seconds). Default: 3600s (1 hour)
                     Prevents stuck locks if job fails without cleanup.

        Returns:
            True if slot acquired, False if timeout or limit reached
        """
        redis_client = await self.get_redis_client()
        semaphore_key = self._get_semaphore_key(user_id)
        lock_key = self._get_lock_key(user_id, job_id)
        limit = await self.get_user_concurrency_limit(user_plan)

        try:
            # Use Redis pipeline for atomic operations
            pipe = redis_client.pipeline()

            # Check current usage
            current_count = await redis_client.zcard(semaphore_key)

            if current_count >= limit:
                logger.warning(f"User {user_id} at concurrency limit: {current_count}/{limit}")
                return False

            # Clean up expired jobs first
            await self._cleanup_expired_jobs(user_id)

            # Try to acquire slot atomically
            now = datetime.utcnow().timestamp()
            expire_time = now + timeout  # Jobs expire after timeout seconds (default 1 hour)

            # Add job to sorted set (score is expiration time)
            result = await redis_client.zadd(
                semaphore_key,
                {job_id: expire_time}
            )

            if result:
                # Set individual job lock with TTL - CRITICAL for preventing stuck locks
                await redis_client.setex(
                    lock_key,
                    timeout,  # TTL in seconds (default 1 hour = 3600s)
                    f"acquired:{now}"
                )

                # Set TTL on semaphore key for cleanup (2x timeout for safety)
                await redis_client.expire(semaphore_key, timeout * 2)

                logger.info(f"Acquired concurrency slot for user {user_id}, job {job_id}")
                return True
            else:
                logger.warning(f"Failed to acquire slot for user {user_id}, job {job_id}")
                return False

        except Exception as e:
            logger.error(f"Error acquiring concurrency slot: {e}")
            return False

    async def release_job_slot(self, user_id: str, job_id: str) -> bool:
        """
        Release a concurrency slot when job completes.

        Args:
            user_id: User's MongoDB ObjectId as string
            job_id: Job's MongoDB ObjectId as string

        Returns:
            True if slot released, False if error
        """
        redis_client = await self.get_redis_client()
        semaphore_key = self._get_semaphore_key(user_id)
        lock_key = self._get_lock_key(user_id, job_id)

        try:
            # Remove job from semaphore and delete lock
            pipe = redis_client.pipeline()
            pipe.zrem(semaphore_key, job_id)
            pipe.delete(lock_key)
            await pipe.execute()

            logger.info(f"Released concurrency slot for user {user_id}, job {job_id}")
            return True

        except Exception as e:
            logger.error(f"Error releasing concurrency slot: {e}")
            return False

    async def get_current_usage(self, user_id: str) -> Dict[str, int]:
        """
        Get current concurrency usage for a user.

        Returns:
            Dict with current_jobs and available_slots
        """
        redis_client = await self.get_redis_client()
        semaphore_key = self._get_semaphore_key(user_id)

        try:
            # Clean up expired jobs first
            await self._cleanup_expired_jobs(user_id)

            # Get current count
            current_count = await redis_client.zcard(semaphore_key)

            return {
                "current_jobs": current_count,
                "available_slots": 0  # Will be calculated based on user plan
            }

        except Exception as e:
            logger.error(f"Error getting concurrency usage: {e}")
            return {"current_jobs": 0, "available_slots": 0}

    async def _cleanup_expired_jobs(self, user_id: str) -> int:
        """Clean up expired job slots from semaphore."""
        redis_client = await self.get_redis_client()
        semaphore_key = self._get_semaphore_key(user_id)

        try:
            now = datetime.utcnow().timestamp()

            # Remove jobs with scores (expiration times) less than now
            removed = await redis_client.zremrangebyscore(
                semaphore_key,
                "-inf",
                now
            )

            if removed > 0:
                logger.info(f"Cleaned up {removed} expired jobs for user {user_id}")

            return removed

        except Exception as e:
            logger.error(f"Error cleaning up expired jobs: {e}")
            return 0

    async def force_release_user_jobs(self, user_id: str) -> int:
        """
        Force release all concurrency slots for a user.
        Used for cleanup or admin operations.

        Returns:
            Number of slots released
        """
        redis_client = await self.get_redis_client()
        semaphore_key = self._get_semaphore_key(user_id)

        try:
            # Get all job IDs for this user
            job_ids = await redis_client.zrange(semaphore_key, 0, -1)

            # Delete individual job locks
            if job_ids:
                lock_keys = [self._get_lock_key(user_id, job_id) for job_id in job_ids]
                await redis_client.delete(*lock_keys)

            # Delete the semaphore
            deleted = await redis_client.delete(semaphore_key)

            logger.info(f"Force released {len(job_ids)} concurrency slots for user {user_id}")
            return len(job_ids)

        except Exception as e:
            logger.error(f"Error force releasing user jobs: {e}")
            return 0

    async def health_check(self) -> bool:
        """Check if Redis concurrency system is healthy."""
        try:
            redis_client = await self.get_redis_client()
            await redis_client.ping()
            return True
        except Exception as e:
            logger.error(f"Concurrency manager health check failed: {e}")
            return False

    async def cleanup_all_expired_locks(self) -> Dict[str, int]:
        """
        Clean up ALL expired concurrency locks across all users.

        This is a SAFETY NET that runs periodically to catch any leaked locks
        that weren't properly released due to crashes, exceptions, etc.

        Returns:
            Dict with cleanup statistics
        """
        redis_client = await self.get_redis_client()
        stats = {
            "users_checked": 0,
            "locks_cleaned": 0,
            "errors": 0
        }

        try:
            # Find all concurrency semaphore keys
            pattern = "concurrency:user:*"
            cursor = 0

            while True:
                cursor, keys = await redis_client.scan(cursor, match=pattern, count=100)

                for key in keys:
                    # Skip if not a semaphore key (avoid job-specific locks)
                    if ":job:" in key:
                        continue

                    stats["users_checked"] += 1

                    try:
                        # Extract user_id from key
                        user_id = key.split(":")[2]

                        # Clean up expired jobs for this user
                        cleaned = await self._cleanup_expired_jobs(user_id)
                        stats["locks_cleaned"] += cleaned

                    except Exception as e:
                        logger.error(f"Error cleaning up user locks from key {key}: {e}")
                        stats["errors"] += 1

                # Break when cursor returns to 0 (full scan complete)
                if cursor == 0:
                    break

            logger.info(f"Concurrency cleanup complete: {stats}")
            return stats

        except Exception as e:
            logger.error(f"Error during concurrency cleanup: {e}")
            stats["errors"] += 1
            return stats


# Global instance
concurrency_manager = ConcurrencyManager()


async def get_concurrency_manager() -> ConcurrencyManager:
    """Dependency injection for concurrency manager."""
    return concurrency_manager


# Sync wrappers for Celery tasks (which run in sync context)
def release_job_slot_sync(user_id: str, job_id: str) -> bool:
    """
    Synchronous wrapper for releasing a job slot.

    This function can be called from Celery tasks which run in a synchronous context.
    It creates a new event loop to execute the async release_job_slot operation.

    Args:
        user_id: User's MongoDB ObjectId as string
        job_id: Job's MongoDB ObjectId as string

    Returns:
        True if slot released successfully, False otherwise
    """
    try:
        # Create new event loop for sync context
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result = loop.run_until_complete(
                concurrency_manager.release_job_slot(user_id, job_id)
            )
            return result
        finally:
            loop.close()
    except Exception as e:
        logger.error(f"Error in release_job_slot_sync: {e}")
        return False


def force_release_user_jobs_sync(user_id: str) -> int:
    """
    Synchronous wrapper for force-releasing all user's job slots.

    This function can be called from Celery tasks or cleanup operations.
    It creates a new event loop to execute the async force_release_user_jobs operation.

    Args:
        user_id: User's MongoDB ObjectId as string

    Returns:
        Number of slots released
    """
    try:
        # Create new event loop for sync context
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result = loop.run_until_complete(
                concurrency_manager.force_release_user_jobs(user_id)
            )
            return result
        finally:
            loop.close()
    except Exception as e:
        logger.error(f"Error in force_release_user_jobs_sync: {e}")
        return 0