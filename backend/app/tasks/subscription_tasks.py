# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Scheduled Tasks for Subscription Management

This module contains scheduled tasks that run periodically to:
1. Enforce cancellations for subscriptions that have reached billing_cycle_end
2. Send warning emails to users before their subscription downgrades
3. Clean up expired data

These tasks should be run daily via cron job or task scheduler.
"""

import asyncio
import logging
from datetime import datetime, timedelta

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings
from app.core.celery_app import celery_app
from app.db.mongodb import get_database
from app.services.cancellation_enforcement_service import get_cancellation_enforcement_service
from app.services.email_service import EmailService

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def process_subscription_downgrades():
    """
    Main scheduled task for processing subscription downgrades.

    This should be run daily (e.g., via cron job at midnight) to:
    1. Enforce cancellations for subscriptions where billing_cycle_end has passed
    2. Send warning emails 7, 3, and 1 day before downgrade
    3. Log all actions for audit trail

    Returns:
        Dictionary with processing statistics
    """
    logger.info("=" * 80)
    logger.info("Starting scheduled subscription downgrade processing...")
    logger.info("=" * 80)

    try:
        # Get database connection
        db = get_database()

        # Initialize services
        email_service = EmailService()
        enforcement_service = get_cancellation_enforcement_service(db, email_service)

        # Process scheduled downgrades
        results = await enforcement_service.process_scheduled_downgrades()

        # Log results
        logger.info("=" * 80)
        logger.info("Subscription downgrade processing completed")
        logger.info(f"  Downgrades enforced: {results['enforced_count']}")
        logger.info(f"  Warning emails sent: {results['warnings_sent']}")
        logger.info(f"  Errors encountered: {len(results['errors'])}")

        if results['errors']:
            logger.error("Errors during processing:")
            for error in results['errors']:
                logger.error(f"  - {error}")

        logger.info("=" * 80)

        return results

    except Exception as e:
        logger.error(f"Fatal error in subscription downgrade processing: {e}", exc_info=True)
        return {
            "enforced_count": 0,
            "warnings_sent": 0,
            "errors": [str(e)]
        }


async def cleanup_expired_data():
    """
    Clean up old expired data from database.

    This task removes:
    - Old cancelled scheduled posts (older than 90 days)
    - Old disconnected social accounts (older than 90 days)
    - Old expired subscriptions (older than 1 year)

    Should be run weekly or monthly depending on data volume.
    """
    logger.info("Starting database cleanup...")

    try:
        db = await get_database()

        # Calculate cutoff dates
        ninety_days_ago = datetime.utcnow() - timedelta(days=90)
        one_year_ago = datetime.utcnow() - timedelta(days=365)

        cleanup_stats = {
            "cancelled_posts_deleted": 0,
            "disconnected_accounts_deleted": 0,
            "expired_subscriptions_deleted": 0
        }

        # 1. Delete old cancelled scheduled posts
        posts_result = await db.scheduled_posts.delete_many({
            "status": {"$in": ["cancelled", "cancelled_by_downgrade"]},
            "cancelled_at": {"$lt": ninety_days_ago}
        })
        cleanup_stats["cancelled_posts_deleted"] = posts_result.deleted_count

        # 2. Delete old disconnected social accounts
        accounts_result = await db.connected_accounts.delete_many({
            "is_active": False,
            "disconnected_at": {"$lt": ninety_days_ago}
        })
        cleanup_stats["disconnected_accounts_deleted"] = accounts_result.deleted_count

        # 3. Archive old expired subscriptions (don't delete, just mark as archived)
        subscriptions_result = await db.subscriptions.update_many(
            {
                "status": "expired",
                "expired_at": {"$lt": one_year_ago},
                "archived": {"$ne": True}
            },
            {
                "$set": {
                    "archived": True,
                    "archived_at": datetime.utcnow()
                }
            }
        )
        cleanup_stats["expired_subscriptions_deleted"] = subscriptions_result.modified_count

        logger.info("Database cleanup completed:")
        logger.info(f"  Cancelled posts deleted: {cleanup_stats['cancelled_posts_deleted']}")
        logger.info(f"  Disconnected accounts deleted: {cleanup_stats['disconnected_accounts_deleted']}")
        logger.info(f"  Expired subscriptions archived: {cleanup_stats['expired_subscriptions_deleted']}")

        return cleanup_stats

    except Exception as e:
        logger.error(f"Error during database cleanup: {e}", exc_info=True)
        return {
            "cancelled_posts_deleted": 0,
            "disconnected_accounts_deleted": 0,
            "expired_subscriptions_deleted": 0,
            "error": str(e)
        }


# ============================================================================
# EPSILON-02: Celery task wrappers for Beat scheduling
# ============================================================================

@celery_app.task(name="process_subscription_downgrades_task", queue="maintenance")
def process_subscription_downgrades_task():
    """Celery task wrapper for process_subscription_downgrades.

    Runs the async downgrade enforcement in a synchronous context
    so Celery Beat can schedule it.
    """
    logger.info("Celery Beat: Running scheduled subscription downgrade processing")
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(process_subscription_downgrades())
        loop.close()
        logger.info(f"Celery Beat: Downgrade processing complete — {result}")
        return result
    except Exception as e:
        logger.error(f"Celery Beat: Downgrade processing failed — {e}", exc_info=True)
        return {"error": str(e)}


@celery_app.task(name="cleanup_expired_subscription_data", queue="maintenance")
def cleanup_expired_subscription_data():
    """Celery task wrapper for cleanup_expired_data."""
    logger.info("Celery Beat: Running expired data cleanup")
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(cleanup_expired_data())
        loop.close()
        logger.info(f"Celery Beat: Cleanup complete — {result}")
        return result
    except Exception as e:
        logger.error(f"Celery Beat: Cleanup failed — {e}", exc_info=True)
        return {"error": str(e)}


async def main_async():
    """
    Async main entry point that initializes database and runs tasks.
    """
    from app.db.mongodb import connect_to_mongo, close_mongo_connection

    logger.info("Starting subscription management tasks...")

    try:
        # Initialize database connection
        await connect_to_mongo()
        logger.info("Database connection established")

        # Run the async tasks
        await process_subscription_downgrades()

    finally:
        # Close database connection
        await close_mongo_connection()
        logger.info("Database connection closed")

    logger.info("All subscription management tasks completed.")


def main():
    """
    Main entry point for running scheduled tasks.

    This can be called from:
    1. Cron job: python -m app.tasks.subscription_tasks
    2. Task scheduler on Windows
    3. Docker container scheduled task
    4. Kubernetes CronJob

    Example cron entry (run daily at midnight):
        0 0 * * * cd /app && python -m app.tasks.subscription_tasks
    """
    asyncio.run(main_async())


if __name__ == "__main__":
    main()
