# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""System safeguards for bulk generation and resource management."""
import logging
from datetime import datetime, timedelta
from typing import Optional, Any

from bson import ObjectId
from fastapi import Depends
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.db.mongodb import get_database
from app.models.job import JobStatus, JobType

logger = logging.getLogger(__name__)


class SystemSafeguards:
    """System-wide safeguards for resource management and stability."""

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.max_pending_jobs = settings.MAX_PENDING_JOBS
        self.job_timeout_minutes = settings.JOB_TIMEOUT_MINUTES
        self.max_bulk_posts = settings.MAX_BULK_POSTS_PER_REQUEST

    async def check_pending_job_limit(self) -> bool:
        """
        Check if the system has reached the maximum pending job limit.

        Returns:
            bool: True if under limit, False if at/over limit
        """
        try:
            pending_count = await self.db.jobs.count_documents({
                "status": {"$in": [JobStatus.PENDING.value, JobStatus.RUNNING.value]}
            })

            logger.info(f"Current pending/running jobs: {pending_count}/{self.max_pending_jobs}")

            return pending_count < self.max_pending_jobs

        except Exception as e:
            logger.error(f"Error checking pending job limit: {e}")
            # Fail safe - allow job if we can't check
            return True

    async def cleanup_stale_jobs(self) -> int:
        """
        Clean up jobs that have been running longer than the timeout period.

        Returns:
            int: Number of jobs cleaned up
        """
        try:
            timeout_threshold = datetime.utcnow() - timedelta(minutes=self.job_timeout_minutes)

            # Find stale running jobs
            stale_jobs = await self.db.jobs.find({
                "status": JobStatus.RUNNING.value,
                "updatedAt": {"$lt": timeout_threshold}
            }).to_list(length=None)

            if not stale_jobs:
                return 0

            stale_job_ids = [job["_id"] for job in stale_jobs]

            # Mark as failed due to timeout
            result = await self.db.jobs.update_many(
                {"_id": {"$in": stale_job_ids}},
                {
                    "$set": {
                        "status": JobStatus.FAILED.value,
                        "errorMessage": f"Job timed out after {self.job_timeout_minutes} minutes",
                        "updatedAt": datetime.utcnow()
                    }
                }
            )

            logger.warning(f"Cleaned up {result.modified_count} stale jobs due to timeout")

            # Also cleanup any concurrency slots for these jobs
            for job in stale_jobs:
                user_id = job.get("userId")
                if user_id:
                    try:
                        # We'll need to import and use the concurrency manager here
                        # For now, just log - the concurrency manager has TTL on Redis keys
                        logger.info(f"Stale job for user {user_id} cleaned up, Redis TTL will handle slot cleanup")
                    except Exception as e:
                        logger.error(f"Error releasing concurrency slot for user {user_id}: {e}")

            return result.modified_count

        except Exception as e:
            logger.error(f"Error cleaning up stale jobs: {e}")
            return 0

    async def validate_bulk_request_size(self, post_count: int) -> bool:
        """
        Validate that a bulk request doesn't exceed the maximum allowed size.

        Args:
            post_count: Number of posts in the bulk request

        Returns:
            bool: True if within limits, False if too large
        """
        if post_count > self.max_bulk_posts:
            logger.warning(f"Bulk request rejected: {post_count} posts exceeds limit of {self.max_bulk_posts}")
            return False

        return True

    async def get_system_health_status(self) -> dict:
        """
        Get current system health metrics for monitoring.

        Returns:
            dict: System health status including job counts and capacity
        """
        try:
            # Count jobs by status
            pending_jobs = await self.db.jobs.count_documents({
                "status": JobStatus.PENDING.value
            })

            running_jobs = await self.db.jobs.count_documents({
                "status": JobStatus.RUNNING.value
            })

            # Count recent completions (last hour)
            one_hour_ago = datetime.utcnow() - timedelta(hours=1)
            recent_completions = await self.db.jobs.count_documents({
                "status": JobStatus.COMPLETED.value,
                "updatedAt": {"$gte": one_hour_ago}
            })

            # Count recent failures (last hour)
            recent_failures = await self.db.jobs.count_documents({
                "status": JobStatus.FAILED.value,
                "updatedAt": {"$gte": one_hour_ago}
            })

            # Calculate capacity
            total_active = pending_jobs + running_jobs
            capacity_used = (total_active / self.max_pending_jobs) * 100

            return {
                "pending_jobs": pending_jobs,
                "running_jobs": running_jobs,
                "total_active_jobs": total_active,
                "max_pending_jobs": self.max_pending_jobs,
                "capacity_used_percent": round(capacity_used, 2),
                "recent_completions_hour": recent_completions,
                "recent_failures_hour": recent_failures,
                "job_timeout_minutes": self.job_timeout_minutes,
                "max_bulk_posts_per_request": self.max_bulk_posts,
                "timestamp": datetime.utcnow().isoformat()
            }

        except Exception as e:
            logger.error(f"Error getting system health status: {e}")
            return {
                "error": "Unable to retrieve system health status",
                "timestamp": datetime.utcnow().isoformat()
            }


async def get_system_safeguards(db: Any = Depends(get_database)) -> SystemSafeguards:
    """Factory function to create SystemSafeguards instance."""
    return SystemSafeguards(db)