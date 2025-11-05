# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Concurrency Lock Cleanup Task

Celery Beat task to automatically clean up expired/stuck concurrency locks.
This is a SAFETY NET to prevent locks from getting stuck due to crashes, exceptions, etc.

Runs every 5 minutes.
"""

import logging
import asyncio
from celery import shared_task
from app.core.concurrency import concurrency_manager

logger = logging.getLogger(__name__)


@shared_task(name="cleanup_concurrency_locks", bind=True)
def cleanup_concurrency_locks(self):
    """
    Clean up expired concurrency locks across all users.

    This task is a SAFETY NET that catches locks that weren't properly
    released due to:
    - Worker crashes
    - Task exceptions
    - Container restarts
    - Network failures

    The actual TTL on Redis keys (1 hour) is the PRIMARY defense.
    This task is SECONDARY cleanup that runs more frequently (5 min).
    """
    logger.info("Starting concurrency lock cleanup")

    try:
        # Run the async cleanup function
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        stats = loop.run_until_complete(
            concurrency_manager.cleanup_all_expired_locks()
        )
        loop.close()

        logger.info(
            f"Concurrency cleanup complete: "
            f"Users={stats['users_checked']}, "
            f"Locks cleaned={stats['locks_cleaned']}, "
            f"Errors={stats['errors']}"
        )

        return {
            "status": "completed",
            "stats": stats
        }

    except Exception as e:
        logger.error(f"Concurrency cleanup task failed: {e}", exc_info=True)
        raise self.retry(exc=e, countdown=60, max_retries=3)
