# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Background cleanup tasks for system maintenance."""
import logging
from datetime import datetime, timedelta

from celery import shared_task

from app.db.mongodb import get_database
from app.models.job import JobStatus
from app.models.post import PostStatus
from app.core.concurrency import force_release_user_jobs_sync

logger = logging.getLogger(__name__)


@shared_task(name="cleanup_stale_jobs")
def cleanup_stale_jobs():
    """
    Clean up jobs stuck in pending/running status for more than 15 minutes.

    This task runs periodically (every 5 minutes) to proactively identify
    and clean up stale jobs that may have been left behind due to:
    - Celery worker crashes
    - Network timeouts
    - Task exceptions without proper cleanup
    - Container restarts

    Returns:
        int: Number of jobs cleaned up
    """
    try:
        db = get_database()

        # Calculate cutoff time (15 minutes ago)
        cutoff_time = datetime.utcnow() - timedelta(minutes=15)

        # Find all jobs that are stuck
        stale_jobs_query = {
            "status": {"$in": [JobStatus.PENDING.value, JobStatus.RUNNING.value]},
            "createdAt": {"$lt": cutoff_time}
        }

        # Count how many we'll update (for logging)
        stale_count = db.jobs.count_documents(stale_jobs_query)

        if stale_count == 0:
            logger.debug("No stale jobs found")
            return 0

        # Update all stale jobs to failed status
        result = db.jobs.update_many(
            stale_jobs_query,
            {
                "$set": {
                    "status": JobStatus.FAILED.value,
                    "errorMessage": "Job timeout - exceeded 15 minute duration (background cleanup)",
                    "completedAt": datetime.utcnow(),
                    "updatedAt": datetime.utcnow()
                }
            }
        )

        cleaned_count = result.modified_count

        if cleaned_count > 0:
            logger.warning(
                f"Cleaned up {cleaned_count} stale jobs "
                f"(pending/running for more than 15 minutes)"
            )

            # Log details of cleaned jobs for monitoring + release concurrency slots
            cleaned_jobs = list(db.jobs.find(
                {
                    "status": JobStatus.FAILED.value,
                    "errorMessage": {"$regex": "background cleanup"},
                    "completedAt": {"$gte": datetime.utcnow() - timedelta(seconds=10)}
                },
                {"_id": 1, "jobType": 1, "projectId": 1, "userId": 1, "createdAt": 1}
            ))

            slots_released = 0
            for job in cleaned_jobs:
                job_age = datetime.utcnow() - job['createdAt']
                logger.info(
                    f"Cleaned stale job: {job['_id']} "
                    f"(type: {job['jobType']}, age: {job_age})"
                )

                # Release concurrency slot for this stale job
                if 'userId' in job:
                    try:
                        released = force_release_user_jobs_sync(str(job['userId']))
                        if released > 0:
                            slots_released += released
                            logger.info(f"Released {released} concurrency slots for user {job['userId']}")
                    except Exception as slot_error:
                        logger.error(f"Failed to release slot for stale job {job['_id']}: {slot_error}")

            if slots_released > 0:
                logger.info(f"Released {slots_released} total concurrency slots from stale jobs")
        else:
            logger.debug(f"Found {stale_count} stale jobs but none were updated")

        return cleaned_count

    except Exception as e:
        logger.error(f"Error in cleanup_stale_jobs task: {str(e)}", exc_info=True)
        # Don't re-raise - we want the task to complete even if cleanup fails
        return 0


@shared_task(name="cleanup_stale_generating_posts")
def cleanup_stale_generating_posts():
    """
    Clean up posts stuck in 'generating' status for more than 15 minutes.

    This handles posts that are orphaned when:
    - Job cleanup runs but post status isn't updated
    - Worker crashes during generation
    - Job marked as failed but post status not synced

    Returns:
        int: Number of posts cleaned up
    """
    try:
        db = get_database()

        # Calculate cutoff time (15 minutes ago)
        cutoff_time = datetime.utcnow() - timedelta(minutes=15)

        # Find posts stuck in generating status
        stale_posts_query = {
            "status": PostStatus.GENERATING.value,
            "createdAt": {"$lt": cutoff_time},
            "deletedAt": None  # Don't touch deleted posts
        }

        # Count how many we'll update
        stale_count = db.posts.count_documents(stale_posts_query)

        if stale_count == 0:
            logger.debug("No stale generating posts found")
            return 0

        # Update all stale posts to failed status
        result = db.posts.update_many(
            stale_posts_query,
            {
                "$set": {
                    "status": PostStatus.FAILED.value,
                    "updatedAt": datetime.utcnow()
                }
            }
        )

        cleaned_count = result.modified_count

        if cleaned_count > 0:
            logger.warning(
                f"Cleaned up {cleaned_count} posts stuck in 'generating' status "
                f"for more than 15 minutes"
            )

        return cleaned_count

    except Exception as e:
        logger.error(f"Error in cleanup_stale_generating_posts task: {str(e)}", exc_info=True)
        return 0


@shared_task(name="cleanup_old_jobs")
def cleanup_old_jobs(days_to_keep: int = 90):
    """
    Clean up old completed/failed jobs to prevent database bloat.

    Args:
        days_to_keep: Number of days to keep completed jobs (default: 90)

    Returns:
        int: Number of jobs deleted
    """
    try:
        db = get_database()

        # Calculate cutoff date
        cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)

        # Delete old completed and failed jobs
        old_jobs_query = {
            "status": {"$in": [JobStatus.COMPLETED.value, JobStatus.FAILED.value]},
            "completedAt": {"$lt": cutoff_date}
        }

        # Count before deletion
        old_count = db.jobs.count_documents(old_jobs_query)

        if old_count == 0:
            logger.debug(f"No jobs older than {days_to_keep} days found")
            return 0

        # Delete old jobs
        result = db.jobs.delete_many(old_jobs_query)
        deleted_count = result.deleted_count

        if deleted_count > 0:
            logger.info(
                f"Deleted {deleted_count} jobs older than {days_to_keep} days "
                f"to prevent database bloat"
            )

        return deleted_count

    except Exception as e:
        logger.error(f"Error in cleanup_old_jobs task: {str(e)}", exc_info=True)
        return 0


@shared_task(name="check_job_health")
def check_job_health():
    """
    Monitor job health metrics and log warnings if issues detected.

    This task doesn't modify data - it only monitors and alerts.

    Returns:
        dict: Health metrics
    """
    try:
        db = get_database()

        now = datetime.utcnow()
        one_hour_ago = now - timedelta(hours=1)

        # Gather metrics
        metrics = {
            "total_jobs_last_hour": db.jobs.count_documents({
                "createdAt": {"$gte": one_hour_ago}
            }),
            "pending_jobs": db.jobs.count_documents({
                "status": JobStatus.PENDING.value
            }),
            "running_jobs": db.jobs.count_documents({
                "status": JobStatus.RUNNING.value
            }),
            "stale_pending_jobs": db.jobs.count_documents({
                "status": JobStatus.PENDING.value,
                "createdAt": {"$lt": now - timedelta(minutes=10)}
            }),
            "stale_running_jobs": db.jobs.count_documents({
                "status": JobStatus.RUNNING.value,
                "createdAt": {"$lt": now - timedelta(minutes=15)}
            }),
            "failed_last_hour": db.jobs.count_documents({
                "status": JobStatus.FAILED.value,
                "completedAt": {"$gte": one_hour_ago}
            }),
            "completed_last_hour": db.jobs.count_documents({
                "status": JobStatus.COMPLETED.value,
                "completedAt": {"$gte": one_hour_ago}
            })
        }

        # Calculate success rate
        total_finished = metrics["completed_last_hour"] + metrics["failed_last_hour"]
        if total_finished > 0:
            success_rate = (metrics["completed_last_hour"] / total_finished) * 100
            metrics["success_rate_last_hour"] = round(success_rate, 2)
        else:
            metrics["success_rate_last_hour"] = None

        # Log warnings if issues detected
        if metrics["stale_pending_jobs"] > 5:
            logger.warning(
                f"HIGH STALE JOB COUNT: {metrics['stale_pending_jobs']} jobs "
                f"stuck in pending status for >10 minutes"
            )

        if metrics["stale_running_jobs"] > 5:
            logger.warning(
                f"HIGH STALE JOB COUNT: {metrics['stale_running_jobs']} jobs "
                f"stuck in running status for >15 minutes"
            )

        if metrics["success_rate_last_hour"] is not None and metrics["success_rate_last_hour"] < 50:
            logger.warning(
                f"LOW SUCCESS RATE: {metrics['success_rate_last_hour']}% "
                f"in the last hour ({metrics['completed_last_hour']} completed, "
                f"{metrics['failed_last_hour']} failed)"
            )

        # Log summary at info level
        logger.info(
            f"Job Health Check: {metrics['total_jobs_last_hour']} jobs last hour, "
            f"{metrics['pending_jobs']} pending, {metrics['running_jobs']} running, "
            f"success rate: {metrics['success_rate_last_hour']}%"
        )

        return metrics

    except Exception as e:
        logger.error(f"Error in check_job_health task: {str(e)}", exc_info=True)
        return {}
