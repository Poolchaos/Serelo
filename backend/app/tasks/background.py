# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Background tasks for system maintenance and safeguards."""
import asyncio
import logging
from typing import Optional

from app.core.safeguards import SystemSafeguards
from app.db.mongodb import get_database

logger = logging.getLogger(__name__)


class BackgroundTaskManager:
    """Manager for background maintenance tasks."""

    def __init__(self):
        self.cleanup_task: Optional[asyncio.Task] = None
        self.running = False

    async def start_cleanup_task(self):
        """Start the periodic cleanup task."""
        if self.cleanup_task and not self.cleanup_task.done():
            logger.warning("Cleanup task already running")
            return

        self.running = True
        self.cleanup_task = asyncio.create_task(self._periodic_cleanup())
        logger.info("Started background cleanup task")

    async def stop_cleanup_task(self):
        """Stop the periodic cleanup task."""
        self.running = False
        if self.cleanup_task and not self.cleanup_task.done():
            self.cleanup_task.cancel()
            try:
                await self.cleanup_task
            except asyncio.CancelledError:
                pass
        logger.info("Stopped background cleanup task")

    async def _periodic_cleanup(self):
        """
        Periodic cleanup task that runs every 5 minutes.

        Cleans up stale jobs and logs system health metrics.
        """
        while self.running:
            try:
                # Get database connection
                db = get_database()
                safeguards = SystemSafeguards(db)

                # Clean up stale jobs
                cleaned_count = await safeguards.cleanup_stale_jobs()
                if cleaned_count > 0:
                    logger.info(f"Background cleanup: removed {cleaned_count} stale jobs")

                # Log system health (every 15 minutes - every 3rd cleanup cycle)
                if hasattr(self, '_cleanup_cycles'):
                    self._cleanup_cycles += 1
                else:
                    self._cleanup_cycles = 1

                if self._cleanup_cycles % 3 == 0:
                    health_status = await safeguards.get_system_health_status()
                    logger.info(f"System health: {health_status.get('capacity_used_percent', 0):.1f}% capacity used, "
                               f"{health_status.get('pending_jobs', 0)} pending, "
                               f"{health_status.get('running_jobs', 0)} running jobs")

                # Wait 5 minutes before next cleanup
                await asyncio.sleep(300)  # 5 minutes

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in background cleanup task: {e}")
                # Wait a bit before retrying to avoid tight error loops
                await asyncio.sleep(60)  # 1 minute


# Global task manager instance
task_manager = BackgroundTaskManager()


async def start_background_tasks():
    """Start all background tasks."""
    await task_manager.start_cleanup_task()


async def stop_background_tasks():
    """Stop all background tasks."""
    await task_manager.stop_cleanup_task()