# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Inactive Account Cleanup Task

Celery task to identify and clean up inactive user accounts.
Runs monthly to enforce data retention policy.

Inactive Definition:
- No login for 2+ years
- No active subscription
- No recent content activity
"""

import logging
from datetime import datetime, timedelta
from celery import shared_task
from app.db.mongodb import get_database
from app.core.pii_redaction import redact_user_id

logger = logging.getLogger(__name__)


@shared_task(name="cleanup_inactive_accounts", bind=True)
def cleanup_inactive_accounts(self):
    """
    Identify and notify/delete inactive user accounts.

    Scheduled via Celery Beat (monthly, 1st day at 4 AM UTC).
    """
    logger.info("Starting inactive account cleanup")

    try:
        db = get_database()

        # Define inactivity threshold
        inactivity_threshold = datetime.utcnow() - timedelta(days=730)  # 2 years

        # Find inactive users
        inactive_users = list(db.users.find({
            "$or": [
                {"last_login_at": {"$lte": inactivity_threshold}},
                {"last_login_at": {"$exists": False}, "created_at": {"$lte": inactivity_threshold}}
            ],
            "status": "active"  # Only active accounts
        }))

        logger.info(f"Found {len(inactive_users)} inactive accounts (no login >= 2 years)")

        results = {
            "checked_at": datetime.utcnow(),
            "total_inactive": len(inactive_users),
            "notified": 0,
            "skipped_subscribed": 0,
            "user_ids": []
        }

        for user in inactive_users:
            user_id = str(user["_id"])
            results["user_ids"].append(redact_user_id(user_id))

            # Check if user has active subscription
            subscription = db.subscriptions.find_one({
                "userId": user["_id"],
                "status": {"$in": ["active", "past_due"]}
            })

            if subscription:
                logger.info(f"Skipping user {redact_user_id(user_id)} - has active subscription")
                results["skipped_subscribed"] += 1
                continue

            # TODO: Send email notification to user
            # "Your account has been inactive for 2 years. It will be deleted in 30 days if no action is taken."
            logger.info(f"Would notify user {redact_user_id(user_id)} about upcoming deletion")
            results["notified"] += 1

        logger.info(
            f"Inactive account cleanup complete: "
            f"Total={results['total_inactive']}, Notified={results['notified']}, "
            f"Skipped={results['skipped_subscribed']}"
        )

        return {
            "status": "completed",
            "result": results
        }

    except Exception as e:
        logger.error(f"Inactive account cleanup task failed: {e}")
        raise self.retry(exc=e, countdown=600, max_retries=3)  # Retry after 10 minutes
