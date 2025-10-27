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
from app.services.email_service import email_service

logger = logging.getLogger(__name__)


@shared_task(name="cleanup_inactive_accounts", bind=True)
async def cleanup_inactive_accounts(self):
    """
    Identify and notify/delete inactive user accounts.

    Scheduled via Celery Beat (monthly, 1st day at 4 AM UTC).

    Inactivity thresholds for FREE tier users only:
    - 90 days: First warning email
    - 120 days: Final warning email (account deletion in 7 days)
    - 127 days: Account scheduled for deletion
    """
    logger.info("Starting inactive account cleanup")

    try:
        db = get_database()
        now = datetime.utcnow()

        # Define inactivity thresholds for FREE tier users
        warning_threshold_90 = now - timedelta(days=90)   # First warning
        warning_threshold_120 = now - timedelta(days=120)  # Final warning
        deletion_threshold = now - timedelta(days=127)     # Delete after 127 days

        # Find inactive FREE tier users (no active/cancelled subscriptions with remaining time)
        inactive_users = list(db.users.find({
            "$or": [
                {"last_login_at": {"$lte": warning_threshold_90}},
                {"last_login_at": {"$exists": False}, "created_at": {"$lte": warning_threshold_90}}
            ],
            "status": "active"  # Only active accounts
        }))

        logger.info(f"Found {len(inactive_users)} potentially inactive accounts (no login >= 90 days)")

        results = {
            "checked_at": now,
            "total_checked": len(inactive_users),
            "warnings_90_days": 0,
            "warnings_120_days": 0,
            "scheduled_for_deletion": 0,
            "skipped_with_subscription": 0,
            "user_ids_warned": [],
            "user_ids_scheduled": []
        }

        for user in inactive_users:
            user_id = str(user["_id"])
            last_activity = user.get("last_login_at") or user.get("created_at")
            days_inactive = (now - last_activity).days

            # Check if user has active subscription OR cancelled with remaining paid time
            subscription = db.subscriptions.find_one({
                "userId": user["_id"],
                "$or": [
                    # Active or past_due subscription
                    {"status": {"$in": ["active", "past_due"]}},
                    # Cancelled subscription with future billing_cycle_end (user still has paid access)
                    {
                        "status": "cancelled",
                        "billing_cycle_end": {"$gt": now}
                    }
                ]
            })

            if subscription:
                status = subscription.get("status")
                billing_end = subscription.get("billing_cycle_end")
                logger.info(
                    f"Skipping user {redact_user_id(user_id)} - has {status} subscription "
                    f"until {billing_end.strftime('%Y-%m-%d') if billing_end else 'N/A'}"
                )
                results["skipped_with_subscription"] += 1
                continue

            # User is truly inactive and FREE tier - send warnings based on days inactive
            user_email = user.get("email")
            user_name = user.get("name", "User")

            if not user_email:
                logger.warning(f"User {redact_user_id(user_id)} has no email address - skipping")
                continue

            try:
                # 127+ days: Schedule for deletion
                if days_inactive >= 127:
                    from app.services.account_deletion_service import get_deletion_service
                    deletion_service = get_deletion_service(db)

                    # Request deletion (30-day grace period)
                    await deletion_service.request_deletion(
                        user_id=user_id,
                        reason="inactive_account_cleanup",
                        immediate=False
                    )

                    logger.info(f"Scheduled deletion for user {redact_user_id(user_id)} - inactive for {days_inactive} days")
                    results["scheduled_for_deletion"] += 1
                    results["user_ids_scheduled"].append(redact_user_id(user_id))

                # 120-126 days: Final warning (deletion in 7 days)
                elif days_inactive >= 120:
                    deletion_date = now + timedelta(days=(127 - days_inactive))
                    email_sent = await email_service.send_inactive_account_warning_email(
                        to_email=user_email,
                        user_name=user_name,
                        days_inactive=days_inactive,
                        deletion_date=deletion_date.strftime("%B %d, %Y"),
                        warning_type="final"  # Final warning
                    )

                    if email_sent:
                        logger.info(f"Sent FINAL warning to user {redact_user_id(user_id)} - {days_inactive} days inactive")
                        results["warnings_120_days"] += 1
                        results["user_ids_warned"].append(redact_user_id(user_id))

                # 90-119 days: First warning
                elif days_inactive >= 90:
                    deletion_date = now + timedelta(days=(127 - days_inactive))
                    email_sent = await email_service.send_inactive_account_warning_email(
                        to_email=user_email,
                        user_name=user_name,
                        days_inactive=days_inactive,
                        deletion_date=deletion_date.strftime("%B %d, %Y"),
                        warning_type="first"  # First warning
                    )

                    if email_sent:
                        logger.info(f"Sent first warning to user {redact_user_id(user_id)} - {days_inactive} days inactive")
                        results["warnings_90_days"] += 1
                        results["user_ids_warned"].append(redact_user_id(user_id))

            except Exception as e:
                logger.error(f"Error processing user {redact_user_id(user_id)}: {e}")

        logger.info(
            f"Inactive account cleanup complete: "
            f"Checked={results['total_checked']}, "
            f"90-day warnings={results['warnings_90_days']}, "
            f"120-day warnings={results['warnings_120_days']}, "
            f"Scheduled for deletion={results['scheduled_for_deletion']}, "
            f"Skipped (has subscription)={results['skipped_with_subscription']}"
        )

        return {
            "status": "completed",
            "result": results
        }

    except Exception as e:
        logger.error(f"Inactive account cleanup task failed: {e}")
        raise self.retry(exc=e, countdown=600, max_retries=3)  # Retry after 10 minutes
