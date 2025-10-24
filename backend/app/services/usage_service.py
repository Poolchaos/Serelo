# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Usage tracking service for billing and plan limits."""
from datetime import datetime, timedelta
from typing import Optional

from fastapi import HTTPException, status
from bson import ObjectId

from app.db.mongodb import get_database
from app.models.billing import Subscription, UsageRecord, PLAN_DEFINITIONS, PyObjectId
from app.schemas.billing import PlanType, SubscriptionStatus


class UsageService:
    """Service for tracking and enforcing usage limits."""

    async def check_usage_limit(self, user_id: str, action: str = "post_generated") -> bool:
        """Check if user can perform an action within their plan limits.

        Args:
            user_id: User ID to check limits for
            action: Action type (e.g., 'post_generated', 'post_exported')

        Returns:
            True if action is allowed, False if limit exceeded

        Raises:
            HTTPException: If user has exceeded their plan limits
        """
        db = await get_database()
        subscriptions_collection = db.subscriptions

        # Find active subscription
        subscription_doc = await subscriptions_collection.find_one({
            "user_id": PyObjectId(user_id),
            "status": SubscriptionStatus.ACTIVE
        })

        # Default to free plan if no subscription
        if not subscription_doc:
            current_usage = await self.get_current_usage(user_id)
            free_limit = PLAN_DEFINITIONS[PlanType.FREE]["post_limit"]

            if current_usage >= free_limit:
                raise HTTPException(
                    status_code=status.HTTP_402_PAYMENT_REQUIRED,
                    detail={
                        "code": "USAGE_LIMIT_EXCEEDED",
                        "message": f"Free plan limit of {free_limit} posts per month exceeded. Please upgrade your plan.",
                        "usage": current_usage,
                        "limit": free_limit,
                        "upgrade_url": "/billing"
                    }
                )
            return True

        subscription = Subscription(**subscription_doc)

        # Check if subscription is active and not expired
        if subscription.status != SubscriptionStatus.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail={
                    "code": "SUBSCRIPTION_INACTIVE",
                    "message": "Your subscription is not active. Please update your billing information.",
                    "upgrade_url": "/billing"
                }
            )

        # Check if within billing cycle
        now = datetime.utcnow()
        if subscription.billing_cycle_end and now > subscription.billing_cycle_end:
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail={
                    "code": "BILLING_CYCLE_EXPIRED",
                    "message": "Your billing cycle has expired. Please renew your subscription.",
                    "upgrade_url": "/billing"
                }
            )

        # Check usage against limit
        if subscription.posts_used >= subscription.posts_limit:
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail={
                    "code": "USAGE_LIMIT_EXCEEDED",
                    "message": f"Monthly limit of {subscription.posts_limit} posts exceeded. Please upgrade your plan.",
                    "usage": subscription.posts_used,
                    "limit": subscription.posts_limit,
                    "upgrade_url": "/billing"
                }
            )

        return True

    async def record_usage(
        self,
        user_id: str,
        action: str = "post_generated",
        resource_type: str = "blog_post",
        resource_id: Optional[str] = None
    ) -> bool:
        """Record usage for billing tracking.

        Args:
            user_id: User ID
            action: Action performed
            resource_type: Type of resource
            resource_id: ID of the resource created

        Returns:
            True if usage recorded successfully
        """
        db = await get_database()
        subscriptions_collection = db.subscriptions
        usage_collection = db.usage_records

        # Find active subscription
        subscription_doc = await subscriptions_collection.find_one({
            "user_id": PyObjectId(user_id),
            "status": SubscriptionStatus.ACTIVE
        })

        # For free users without subscription, track usage separately
        if not subscription_doc:
            # Create usage record for free user
            current_month = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            next_month = (current_month + timedelta(days=32)).replace(day=1)

            usage_record = UsageRecord(
                user_id=PyObjectId(user_id),
                subscription_id=None,  # No subscription for free users
                action=action,
                resource_type=resource_type,
                resource_id=PyObjectId(resource_id) if resource_id else None,
                billing_cycle_start=current_month,
                billing_cycle_end=next_month
            )

            await usage_collection.insert_one(usage_record.dict())
            return True

        subscription = Subscription(**subscription_doc)

        # Update subscription usage counter
        await subscriptions_collection.update_one(
            {"_id": subscription.id},
            {
                "$inc": {"posts_used": 1},
                "$set": {"updated_at": datetime.utcnow()}
            }
        )

        # Create detailed usage record
        usage_record = UsageRecord(
            user_id=PyObjectId(user_id),
            subscription_id=subscription.id,
            action=action,
            resource_type=resource_type,
            resource_id=PyObjectId(resource_id) if resource_id else None,
            billing_cycle_start=subscription.billing_cycle_start,
            billing_cycle_end=subscription.billing_cycle_end
        )

        await usage_collection.insert_one(usage_record.dict())
        return True

    async def get_current_usage(self, user_id: str) -> int:
        """Get current month's usage for a user.

        Args:
            user_id: User ID to get usage for

        Returns:
            Number of posts used this month
        """
        db = await get_database()
        subscriptions_collection = db.subscriptions
        usage_collection = db.usage_records

        # Check if user has active subscription
        subscription_doc = await subscriptions_collection.find_one({
            "user_id": PyObjectId(user_id),
            "status": SubscriptionStatus.ACTIVE
        })

        if subscription_doc:
            subscription = Subscription(**subscription_doc)
            return subscription.posts_used

        # For free users, count usage records in current month
        current_month = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        next_month = (current_month + timedelta(days=32)).replace(day=1)

        usage_count = await usage_collection.count_documents({
            "user_id": PyObjectId(user_id),
            "action": "post_generated",
            "created_at": {
                "$gte": current_month,
                "$lt": next_month
            }
        })

        return usage_count

    async def reset_monthly_usage(self, user_id: str) -> bool:
        """Reset monthly usage for a user (called during billing cycle reset).

        Args:
            user_id: User ID to reset usage for

        Returns:
            True if reset successful
        """
        db = await get_database()
        subscriptions_collection = db.subscriptions

        await subscriptions_collection.update_one(
            {
                "user_id": PyObjectId(user_id),
                "status": SubscriptionStatus.ACTIVE
            },
            {
                "$set": {
                    "posts_used": 0,
                    "updated_at": datetime.utcnow()
                }
            }
        )

        return True

    async def get_usage_percentage(self, user_id: str) -> float:
        """Get usage as percentage of plan limit.

        Args:
            user_id: User ID

        Returns:
            Usage percentage (0-100)
        """
        db = await get_database()
        subscriptions_collection = db.subscriptions

        subscription_doc = await subscriptions_collection.find_one({
            "user_id": PyObjectId(user_id),
            "status": SubscriptionStatus.ACTIVE
        })

        if not subscription_doc:
            # Free user
            current_usage = await self.get_current_usage(user_id)
            free_limit = PLAN_DEFINITIONS[PlanType.FREE]["post_limit"]
            return (current_usage / free_limit) * 100 if free_limit > 0 else 0

        subscription = Subscription(**subscription_doc)
        return (subscription.posts_used / subscription.posts_limit) * 100 if subscription.posts_limit > 0 else 0


# Global service instance
usage_service = UsageService()