"""
Cancellation Enforcement Service

Enforces access restrictions for cancelled subscriptions.
Handles cleanup of scheduled posts, social accounts, and downgrade warnings.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from ..models.scheduled_post import PublishStatus
from ..schemas.billing import SubscriptionStatus, PlanType
from .email_service import EmailService

logger = logging.getLogger(__name__)


class CancellationEnforcementService:
    """
    Enforces access restrictions for cancelled subscriptions.
    Runs as scheduled task to process downgrades at billing cycle end.
    """

    def __init__(self, db: AsyncIOMotorDatabase, email_service: Optional[EmailService] = None):
        """
        Initialize the cancellation enforcement service.

        Args:
            db: Database connection
            email_service: Email service for sending notifications (optional)
        """
        self.db = db
        self.email_service = email_service or EmailService()

    async def enforce_cancellation(
        self,
        user_id: str,
        subscription_id: str,
        cutoff_date: Optional[datetime] = None
    ) -> Dict[str, any]:
        """
        Called when billing_cycle_end is reached for cancelled subscription.

        This is the main enforcement method that:
        1. Disconnects all social media accounts
        2. Cancels all scheduled posts after cutoff date
        3. Downgrades user to free plan
        4. Resets quota to free plan limits
        5. Sends confirmation email

        Args:
            user_id: User ID to enforce cancellation for
            subscription_id: Subscription ID being cancelled
            cutoff_date: Date after which to cancel posts (defaults to now)

        Returns:
            Dictionary with enforcement results including:
            - cancelled_posts_count: Number of posts cancelled
            - disconnected_accounts_count: Number of accounts disconnected
            - new_plan: New plan type after downgrade
            - email_sent: Whether confirmation email was sent
        """
        cutoff_date = cutoff_date or datetime.utcnow()
        logger.info(f"Enforcing cancellation for user {user_id}, cutoff: {cutoff_date}")

        results = {
            "cancelled_posts_count": 0,
            "disconnected_accounts_count": 0,
            "new_plan": PlanType.FREE,
            "email_sent": False,
            "errors": []
        }

        try:
            # 1. Cancel future scheduled posts
            cancelled_posts = await self.cancel_future_scheduled_posts(user_id, cutoff_date)
            results["cancelled_posts_count"] = cancelled_posts

            # 2. Get list of connected accounts before disconnecting (for email)
            connected_accounts = await self._get_connected_accounts_list(user_id)

            # 3. Disconnect all social media accounts
            disconnected_count = await self.disconnect_social_accounts(user_id)
            results["disconnected_accounts_count"] = disconnected_count

            # 4. Downgrade to free plan
            await self._downgrade_to_free_plan(user_id)

            # 5. Reset quota to free plan limits
            await self._reset_quota_to_free_plan(user_id)

            # 6. Update subscription status to EXPIRED
            await self.db.subscriptions.update_one(
                {"_id": ObjectId(subscription_id)},
                {
                    "$set": {
                        "status": SubscriptionStatus.EXPIRED,
                        "expired_at": datetime.utcnow(),
                        "updated_at": datetime.utcnow()
                    }
                }
            )

            # 7. Send confirmation email
            user = await self.db.users.find_one({"_id": ObjectId(user_id)})
            if user and user.get("email"):
                email_sent = await self.email_service.send_cancellation_confirmation_email(
                    to_email=user["email"],
                    user_name=user.get("name", ""),
                    cancelled_posts_count=cancelled_posts,
                    disconnected_accounts=connected_accounts,
                    downgrade_date=cutoff_date
                )
                results["email_sent"] = email_sent

            logger.info(
                f"Cancellation enforced for user {user_id}: "
                f"{cancelled_posts} posts cancelled, "
                f"{disconnected_count} accounts disconnected"
            )

        except Exception as e:
            logger.error(f"Error enforcing cancellation for user {user_id}: {e}")
            results["errors"].append(str(e))

        return results

    async def warn_upcoming_downgrade(
        self,
        user_id: str,
        subscription_id: str,
        days_remaining: int
    ) -> bool:
        """
        Send warning emails at 7 days, 3 days, 1 day before downgrade.

        Includes:
        - List of connected social accounts that will be disconnected
        - Number of scheduled posts that will be cancelled
        - Features that will be lost
        - Option to reactivate subscription

        Args:
            user_id: User ID to warn
            subscription_id: Subscription ID being cancelled
            days_remaining: Days until downgrade (7, 3, or 1)

        Returns:
            True if warning email sent successfully
        """
        try:
            # Get user details
            user = await self.db.users.find_one({"_id": ObjectId(user_id)})
            if not user or not user.get("email"):
                logger.warning(f"User {user_id} not found or has no email")
                return False

            # Get subscription details
            subscription = await self.db.subscriptions.find_one({"_id": ObjectId(subscription_id)})
            if not subscription:
                logger.warning(f"Subscription {subscription_id} not found")
                return False

            billing_cycle_end = subscription.get("billing_cycle_end")
            if not billing_cycle_end:
                logger.warning(f"Subscription {subscription_id} has no billing_cycle_end")
                return False

            # Get connected accounts that will be disconnected
            connected_accounts = await self._get_connected_accounts_list(user_id)

            # Count scheduled posts that will be cancelled
            scheduled_posts_count = await self.db.scheduled_posts.count_documents({
                "user_id": user_id,
                "status": PublishStatus.SCHEDULED,
                "scheduled_for": {"$gt": billing_cycle_end}
            })

            # Get current plan features
            current_plan = subscription.get("plan_type", PlanType.FREE)

            # Send warning email
            email_sent = await self.email_service.send_downgrade_warning_email(
                to_email=user["email"],
                user_name=user.get("name", ""),
                days_remaining=days_remaining,
                downgrade_date=billing_cycle_end,
                current_plan=current_plan,
                connected_accounts=connected_accounts,
                scheduled_posts_count=scheduled_posts_count
            )

            if email_sent:
                logger.info(
                    f"Sent {days_remaining}-day warning to user {user_id} "
                    f"({scheduled_posts_count} posts, {len(connected_accounts)} accounts)"
                )

            return email_sent

        except Exception as e:
            logger.error(f"Error sending downgrade warning to user {user_id}: {e}")
            return False

    async def disconnect_social_accounts(self, user_id: str) -> int:
        """
        Disconnect all social media accounts for user.

        This method:
        1. Marks all accounts as disconnected
        2. Clears OAuth tokens and credentials
        3. Sets disconnected_at timestamp
        4. Logs the disconnection event

        Note: We don't delete the account records to maintain audit trail.
        Revocation of OAuth tokens with platforms happens asynchronously.

        Args:
            user_id: User ID whose accounts to disconnect

        Returns:
            Number of accounts disconnected
        """
        try:
            # Find all connected accounts for user
            connected_accounts_cursor = self.db.connected_accounts.find({
                "user_id": user_id,
                "is_active": True
            })

            disconnected_count = 0
            async for account in connected_accounts_cursor:
                try:
                    # Update account to mark as disconnected
                    result = await self.db.connected_accounts.update_one(
                        {"_id": account["_id"]},
                        {
                            "$set": {
                                "is_active": False,
                                "disconnected_at": datetime.utcnow(),
                                "disconnection_reason": "subscription_cancelled",
                                "updated_at": datetime.utcnow()
                            },
                            "$unset": {
                                "access_token": "",
                                "refresh_token": "",
                                "token_expires_at": ""
                            }
                        }
                    )

                    if result.modified_count > 0:
                        disconnected_count += 1
                        logger.info(
                            f"Disconnected {account.get('platform')} account "
                            f"{account.get('account_name')} for user {user_id}"
                        )

                except Exception as e:
                    logger.error(
                        f"Error disconnecting account {account.get('_id')} "
                        f"for user {user_id}: {e}"
                    )

            logger.info(f"Disconnected {disconnected_count} accounts for user {user_id}")
            return disconnected_count

        except Exception as e:
            logger.error(f"Error disconnecting social accounts for user {user_id}: {e}")
            return 0

    async def cancel_future_scheduled_posts(
        self,
        user_id: str,
        cutoff_date: datetime
    ) -> int:
        """
        Cancel all scheduled posts after cutoff date.

        Updates post status to 'cancelled_by_downgrade' for all posts
        scheduled after the cutoff date that are currently in SCHEDULED status.

        Args:
            user_id: User ID whose posts to cancel
            cutoff_date: Cancel posts scheduled after this date

        Returns:
            Number of posts cancelled
        """
        try:
            # Find and cancel all scheduled posts after cutoff
            result = await self.db.scheduled_posts.update_many(
                {
                    "user_id": user_id,
                    "status": PublishStatus.SCHEDULED,
                    "scheduled_for": {"$gt": cutoff_date}
                },
                {
                    "$set": {
                        "status": PublishStatus.CANCELLED_BY_DOWNGRADE,
                        "cancelled_at": datetime.utcnow(),
                        "cancellation_reason": "Subscription cancelled - downgraded to free plan",
                        "updated_at": datetime.utcnow()
                    }
                }
            )

            cancelled_count = result.modified_count
            logger.info(
                f"Cancelled {cancelled_count} scheduled posts for user {user_id} "
                f"after {cutoff_date}"
            )

            return cancelled_count

        except Exception as e:
            logger.error(f"Error cancelling scheduled posts for user {user_id}: {e}")
            return 0

    async def get_cancellation_impact(
        self,
        user_id: str,
        cutoff_date: Optional[datetime] = None
    ) -> Dict[str, any]:
        """
        Get detailed information about what will be affected by cancellation.

        Used to show impact to user before they confirm cancellation.

        Args:
            user_id: User ID to check impact for
            cutoff_date: Date after which posts will be cancelled (defaults to now)

        Returns:
            Dictionary containing:
            - connected_accounts: List of accounts that will be disconnected
            - scheduled_posts_count: Number of posts that will be cancelled
            - scheduled_posts: List of posts that will be cancelled
            - features_lost: List of features that will be lost
        """
        cutoff_date = cutoff_date or datetime.utcnow()

        try:
            # Get connected accounts
            connected_accounts = await self._get_connected_accounts_list(user_id)

            # Get scheduled posts that will be cancelled
            scheduled_posts_cursor = self.db.scheduled_posts.find({
                "user_id": user_id,
                "status": PublishStatus.SCHEDULED,
                "scheduled_for": {"$gt": cutoff_date}
            }).sort("scheduled_for", 1)  # Sort by date ascending

            scheduled_posts = []
            async for post in scheduled_posts_cursor:
                scheduled_posts.append({
                    "id": str(post["_id"]),
                    "content": post.get("content", "")[:100] + "...",  # First 100 chars
                    "scheduled_for": post["scheduled_for"],
                    "platforms": [acc.get("platform") for acc in post.get("accounts", [])]
                })

            # Get current subscription to determine features being lost
            subscription = await self.db.subscriptions.find_one({
                "user_id": user_id,
                "status": {"$in": [SubscriptionStatus.ACTIVE, SubscriptionStatus.CANCELLED]}
            })

            features_lost = self._get_features_lost(
                subscription.get("plan_type", PlanType.FREE) if subscription else PlanType.FREE
            )

            return {
                "connected_accounts": connected_accounts,
                "scheduled_posts_count": len(scheduled_posts),
                "scheduled_posts": scheduled_posts,
                "features_lost": features_lost,
                "downgrade_date": cutoff_date
            }

        except Exception as e:
            logger.error(f"Error getting cancellation impact for user {user_id}: {e}")
            return {
                "connected_accounts": [],
                "scheduled_posts_count": 0,
                "scheduled_posts": [],
                "features_lost": [],
                "error": str(e)
            }

    async def process_scheduled_downgrades(self) -> Dict[str, any]:
        """
        Process all subscriptions that should be downgraded today.

        This is called by a scheduled task (e.g., daily cron job) to:
        1. Find all cancelled subscriptions where billing_cycle_end is today or past
        2. Enforce cancellation for each one
        3. Send warning emails for upcoming downgrades (7, 3, 1 day)

        Returns:
            Dictionary with processing results:
            - enforced_count: Number of downgrades enforced
            - warnings_sent: Number of warning emails sent
            - errors: List of any errors encountered
        """
        logger.info("Processing scheduled downgrades...")
        results = {
            "enforced_count": 0,
            "warnings_sent": 0,
            "errors": []
        }

        try:
            today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
            tomorrow = today + timedelta(days=1)

            # Find cancelled subscriptions where billing_cycle_end has passed
            expired_subscriptions = self.db.subscriptions.find({
                "status": SubscriptionStatus.CANCELLED,
                "billing_cycle_end": {"$lt": tomorrow}
            })

            async for subscription in expired_subscriptions:
                try:
                    user_id = str(subscription["user_id"])
                    subscription_id = str(subscription["_id"])

                    # Enforce cancellation
                    enforcement_result = await self.enforce_cancellation(
                        user_id=user_id,
                        subscription_id=subscription_id,
                        cutoff_date=subscription["billing_cycle_end"]
                    )

                    results["enforced_count"] += 1
                    logger.info(f"Enforced cancellation for subscription {subscription_id}")

                except Exception as e:
                    error_msg = f"Error enforcing cancellation for subscription {subscription.get('_id')}: {e}"
                    logger.error(error_msg)
                    results["errors"].append(error_msg)

            # Send warning emails for upcoming downgrades
            warning_days = [7, 3, 1]
            for days in warning_days:
                warning_date = today + timedelta(days=days)
                warning_date_end = warning_date + timedelta(days=1)

                # Find subscriptions expiring in 'days' days
                upcoming_subscriptions = self.db.subscriptions.find({
                    "status": SubscriptionStatus.CANCELLED,
                    "billing_cycle_end": {
                        "$gte": warning_date,
                        "$lt": warning_date_end
                    }
                })

                async for subscription in upcoming_subscriptions:
                    try:
                        user_id = str(subscription["user_id"])
                        subscription_id = str(subscription["_id"])

                        # Send warning email
                        warning_sent = await self.warn_upcoming_downgrade(
                            user_id=user_id,
                            subscription_id=subscription_id,
                            days_remaining=days
                        )

                        if warning_sent:
                            results["warnings_sent"] += 1

                    except Exception as e:
                        error_msg = f"Error sending {days}-day warning for subscription {subscription.get('_id')}: {e}"
                        logger.error(error_msg)
                        results["errors"].append(error_msg)

            logger.info(
                f"Scheduled downgrade processing complete: "
                f"{results['enforced_count']} enforced, "
                f"{results['warnings_sent']} warnings sent, "
                f"{len(results['errors'])} errors"
            )

        except Exception as e:
            error_msg = f"Error processing scheduled downgrades: {e}"
            logger.error(error_msg)
            results["errors"].append(error_msg)

        return results

    # Private helper methods

    async def _get_connected_accounts_list(self, user_id: str) -> List[Dict[str, str]]:
        """Get list of connected accounts for user (for email notifications)."""
        accounts = []
        cursor = self.db.connected_accounts.find({
            "user_id": user_id,
            "is_active": True
        })

        async for account in cursor:
            accounts.append({
                "platform": account.get("platform", "Unknown"),
                "account_name": account.get("account_name", "Unknown"),
                "account_type": account.get("account_type", "personal")
            })

        return accounts

    async def _downgrade_to_free_plan(self, user_id: str):
        """Downgrade user to free plan."""
        # Note: We don't delete the subscription record, just mark it as expired
        # The user's effective plan becomes FREE when they have no active subscription
        await self.db.users.update_one(
            {"_id": ObjectId(user_id)},
            {
                "$set": {
                    "updated_at": datetime.utcnow()
                }
            }
        )
        logger.info(f"Downgraded user {user_id} to free plan")

    async def _reset_quota_to_free_plan(self, user_id: str):
        """Reset quota to free plan limits."""
        # Free plan limits
        free_limits = {
            "posts_limit": 50,
            "max_connected_accounts": 3,
            "max_scheduled_posts": 10
        }

        await self.db.quota.update_one(
            {"userId": user_id},
            {
                "$set": {
                    "postsLimit": free_limits["posts_limit"],
                    "maxConnectedAccounts": free_limits["max_connected_accounts"],
                    "maxScheduledPosts": free_limits["max_scheduled_posts"],
                    "updated_at": datetime.utcnow()
                }
            }
        )
        logger.info(f"Reset quota to free plan limits for user {user_id}")

    def _get_features_lost(self, current_plan: PlanType) -> List[str]:
        """Get list of features that will be lost when downgrading from current plan."""
        features_by_plan = {
            PlanType.STARTER: [
                "Bulk generation (CSV uploads)",
                "Up to 5 connected social accounts",
                "Higher post limits (250 posts/month)",
                "Priority support"
            ],
            PlanType.PRO: [
                "Bulk generation (CSV uploads)",
                "Up to 10 connected social accounts",
                "Unlimited post generation",
                "Advanced AI features",
                "Priority support",
                "Analytics and insights"
            ],
            PlanType.BUSINESS: [
                "Bulk generation (CSV uploads)",
                "Unlimited connected social accounts",
                "Unlimited post generation",
                "Advanced AI features",
                "Team collaboration",
                "White-label options",
                "Dedicated support"
            ],
            PlanType.ENTERPRISE: [
                "Everything in Business plan",
                "Custom integrations",
                "Dedicated account manager",
                "SLA guarantees"
            ]
        }

        return features_by_plan.get(current_plan, [])


# Singleton instance for easy import
_service_instance = None


def get_cancellation_enforcement_service(
    db: AsyncIOMotorDatabase,
    email_service: Optional[EmailService] = None
) -> CancellationEnforcementService:
    """Get or create singleton instance of CancellationEnforcementService."""
    global _service_instance
    if _service_instance is None:
        _service_instance = CancellationEnforcementService(db, email_service)
    return _service_instance
