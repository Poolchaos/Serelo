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
from pymongo import MongoClient, ReturnDocument

from app.db.mongodb import get_database
from app.core.config import settings
from app.models.billing import Subscription, UsageRecord, PLAN_DEFINITIONS, PyObjectId, get_word_limit_for_plan
from app.schemas.billing import PlanType, SubscriptionStatus


class UsageService:
    """Service for tracking and enforcing usage limits."""

    async def check_usage_limit(
        self,
        user_id: str,
        estimated_words: int = 0,
        action: str = "post_generated",
        organization_id: Optional[str] = None
    ) -> bool:
        """Check if user can perform an action within their plan limits.

        Args:
            user_id: User ID to check limits for
            estimated_words: Estimated word count for the generation
            action: Action type (e.g., 'post_generated', 'post_exported')
            organization_id: Optional organization ID (checks org subscription first)

        Returns:
            True if action is allowed

        Raises:
            HTTPException: If user has exceeded their plan limits
        """
        db = get_database()
        subscriptions_collection = db.subscriptions

        # Check organization subscription first if organization_id provided
        # EPSILON-06: Include PAST_DUE subscriptions (grace period)
        active_statuses = {SubscriptionStatus.ACTIVE, SubscriptionStatus.PAST_DUE}
        subscription_doc = None
        if organization_id:
            subscription_doc = await subscriptions_collection.find_one({
                "organization_id": PyObjectId(organization_id),
                "status": {"$in": [s.value for s in active_statuses]}
            })

        # Fall back to user subscription if no organization subscription
        if not subscription_doc:
            subscription_doc = await subscriptions_collection.find_one({
                "user_id": PyObjectId(user_id),
                "status": {"$in": [s.value for s in active_statuses]}
            })

        # Default to free plan if no subscription
        if not subscription_doc:
            current_usage = await self.get_current_usage(user_id)
            free_limit = get_word_limit_for_plan(PlanType.FREE)

            if current_usage + estimated_words > free_limit:
                remaining = max(0, free_limit - current_usage)
                raise HTTPException(
                    status_code=status.HTTP_402_PAYMENT_REQUIRED,
                    detail={
                        "code": "USAGE_LIMIT_EXCEEDED",
                        "message": f"Free plan limit of {free_limit:,} words exceeded. {remaining:,} words remaining. Upgrade to continue generating content.",
                        "usage": current_usage,
                        "limit": free_limit,
                        "remaining": remaining,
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

        # Handle unlimited plans (ENTERPRISE)
        if subscription.words_limit == -1:
            return True

        # Check word usage against limit
        remaining_words = subscription.words_limit - subscription.words_used
        if estimated_words > remaining_words:
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail={
                    "code": "USAGE_LIMIT_EXCEEDED",
                    "message": f"Monthly limit of {subscription.words_limit:,} words exceeded. {remaining_words:,} words remaining.",
                    "usage": subscription.words_used,
                    "limit": subscription.words_limit,
                    "remaining": remaining_words,
                    "upgrade_url": "/billing"
                }
            )

        return True

    async def record_usage(
        self,
        user_id: str,
        word_count: int,
        action: str = "post_generated",
        resource_type: str = "blog_post",
        resource_id: Optional[str] = None,
        organization_id: Optional[str] = None
    ) -> bool:
        """Record usage for billing tracking (word-based).

        Args:
            user_id: User ID
            word_count: Number of words generated
            action: Action performed
            resource_type: Type of resource
            resource_id: ID of the resource created
            organization_id: Optional organization ID (records to org subscription first)

        Returns:
            True if usage recorded successfully
        """
        db = get_database()
        subscriptions_collection = db.subscriptions
        usage_collection = db.usage_records

        # Check organization subscription first if organization_id provided
        subscription_doc = None
        if organization_id:
            subscription_doc = await subscriptions_collection.find_one({
                "organization_id": PyObjectId(organization_id),
                "status": SubscriptionStatus.ACTIVE
            })

        # Fall back to user subscription
        if not subscription_doc:
            subscription_doc = await subscriptions_collection.find_one({
                "user_id": PyObjectId(user_id),
                "status": SubscriptionStatus.ACTIVE
            })

        # For free users without subscription, track usage separately (lifetime cap)
        if not subscription_doc:
            usage_record = UsageRecord(
                user_id=PyObjectId(user_id),
                organization_id=PyObjectId(organization_id) if organization_id else None,
                subscription_id=None,  # No subscription for free users
                action=action,
                resource_type=resource_type,
                resource_id=PyObjectId(resource_id) if resource_id else None,
                word_count=word_count,
                billing_cycle_start=datetime.utcnow(),
                billing_cycle_end=datetime.utcnow()  # No billing cycle for free users
            )

            await usage_collection.insert_one(usage_record.dict())
            return True

        subscription = Subscription(**subscription_doc)

        # Update subscription word usage counter
        await subscriptions_collection.update_one(
            {"_id": subscription.id},
            {
                "$inc": {"words_used": word_count},
                "$set": {"updated_at": datetime.utcnow()}
            }
        )

        # Create detailed usage record
        usage_record = UsageRecord(
            user_id=PyObjectId(user_id),
            organization_id=PyObjectId(organization_id) if organization_id else None,
            subscription_id=subscription.id,
            action=action,
            resource_type=resource_type,
            resource_id=PyObjectId(resource_id) if resource_id else None,
            word_count=word_count,
            billing_cycle_start=subscription.billing_cycle_start,
            billing_cycle_end=subscription.billing_cycle_end
        )

        await usage_collection.insert_one(usage_record.dict())
        return True

    async def atomic_reserve_words(
        self,
        user_id: str,
        word_count: int,
        action: str = "post_generated",
        resource_type: str = "blog_post",
        resource_id: Optional[str] = None,
        organization_id: Optional[str] = None
    ) -> dict:
        """Atomically check AND deduct words in a single MongoDB operation.

        EPSILON-03: Fixes the race condition where two concurrent requests both
        pass check_usage_limit and then both call record_usage, allowing
        over-consumption beyond the plan limit.

        Uses findOneAndUpdate with a conditional $expr so the increment only
        succeeds if the resulting words_used <= words_limit.

        Args:
            user_id: User ID
            word_count: Number of words to reserve
            action: Action type
            resource_type: Type of resource
            resource_id: ID of the resource created
            organization_id: Optional organization ID

        Returns:
            dict with 'allowed', 'usage', 'limit', 'remaining' keys

        Raises:
            HTTPException: If reservation fails due to limits or inactive subscription
        """
        db = get_database()
        subscriptions_collection = db.subscriptions
        usage_collection = db.usage_records

        # Build the atomic filter: subscription must be active AND
        # either unlimited OR have enough remaining capacity
        def _build_filter(id_field: str, id_value) -> dict:
            return {
                id_field: id_value,
                "status": SubscriptionStatus.ACTIVE,
                "$or": [
                    {"words_limit": -1},  # Unlimited plan
                    {
                        "$expr": {
                            "$lte": [
                                {"$add": ["$words_used", word_count]},
                                "$words_limit"
                            ]
                        }
                    }
                ]
            }

        update_op = {
            "$inc": {"words_used": word_count},
            "$set": {"updated_at": datetime.utcnow()}
        }

        # Try organization subscription first
        updated_doc = None
        if organization_id:
            updated_doc = await subscriptions_collection.find_one_and_update(
                _build_filter("organization_id", PyObjectId(organization_id)),
                update_op,
                return_document=ReturnDocument.AFTER
            )

        # Fall back to user subscription
        if not updated_doc:
            updated_doc = await subscriptions_collection.find_one_and_update(
                _build_filter("user_id", PyObjectId(user_id)),
                update_op,
                return_document=ReturnDocument.AFTER
            )

        if not updated_doc:
            # Atomic update failed — either no subscription, inactive, or limit exceeded
            existing = await subscriptions_collection.find_one({
                "user_id": PyObjectId(user_id),
                "status": SubscriptionStatus.ACTIVE
            })

            if existing:
                # Subscription exists but limit would be exceeded
                words_used = existing.get("words_used", 0)
                words_limit = existing.get("words_limit", 0)
                remaining = max(0, words_limit - words_used)
                raise HTTPException(
                    status_code=status.HTTP_402_PAYMENT_REQUIRED,
                    detail={
                        "code": "USAGE_LIMIT_EXCEEDED",
                        "message": f"Monthly limit of {words_limit:,} words exceeded. {remaining:,} words remaining.",
                        "usage": words_used,
                        "limit": words_limit,
                        "remaining": remaining,
                        "upgrade_url": "/billing"
                    }
                )

            # No active subscription — treat as free user with lifetime cap
            current_usage = await self.get_current_usage(user_id)
            free_limit = get_word_limit_for_plan(PlanType.FREE)

            if current_usage + word_count > free_limit:
                remaining = max(0, free_limit - current_usage)
                raise HTTPException(
                    status_code=status.HTTP_402_PAYMENT_REQUIRED,
                    detail={
                        "code": "USAGE_LIMIT_EXCEEDED",
                        "message": f"Free plan limit of {free_limit:,} words exceeded. {remaining:,} words remaining. Upgrade to continue.",
                        "usage": current_usage,
                        "limit": free_limit,
                        "remaining": remaining,
                        "upgrade_url": "/billing"
                    }
                )

            # Free user within limits — record usage
            usage_record = UsageRecord(
                user_id=PyObjectId(user_id),
                organization_id=PyObjectId(organization_id) if organization_id else None,
                subscription_id=None,
                action=action,
                resource_type=resource_type,
                resource_id=PyObjectId(resource_id) if resource_id else None,
                word_count=word_count,
                billing_cycle_start=datetime.utcnow(),
                billing_cycle_end=datetime.utcnow()
            )
            await usage_collection.insert_one(usage_record.dict())
            return {
                "allowed": True,
                "usage": current_usage + word_count,
                "limit": free_limit,
                "remaining": max(0, free_limit - current_usage - word_count)
            }

        # Atomic update succeeded — record the detailed usage entry
        subscription = Subscription(**updated_doc)
        usage_record = UsageRecord(
            user_id=PyObjectId(user_id),
            organization_id=PyObjectId(organization_id) if organization_id else None,
            subscription_id=subscription.id,
            action=action,
            resource_type=resource_type,
            resource_id=PyObjectId(resource_id) if resource_id else None,
            word_count=word_count,
            billing_cycle_start=subscription.billing_cycle_start,
            billing_cycle_end=subscription.billing_cycle_end
        )
        await usage_collection.insert_one(usage_record.dict())

        remaining = max(0, subscription.words_limit - subscription.words_used) if subscription.words_limit != -1 else -1
        return {
            "allowed": True,
            "usage": subscription.words_used,
            "limit": subscription.words_limit,
            "remaining": remaining
        }

    def record_usage_sync(
        self,
        user_id: str,
        word_count: int,
        action: str = "post_generated",
        resource_type: str = "blog_post",
        resource_id: Optional[str] = None,
        organization_id: Optional[str] = None
    ) -> bool:
        """Synchronous version of record_usage for Celery tasks.

        Uses PyMongo directly instead of async Motor.

        Args:
            user_id: User ID
            word_count: Number of words/characters generated
            action: Action performed
            resource_type: Type of resource
            resource_id: ID of the resource created
            organization_id: Optional organization ID

        Returns:
            True if usage recorded successfully
        """
        try:
            client = MongoClient(settings.MONGODB_URL)
            db = client[settings.MONGODB_DB_NAME]
            subscriptions_collection = db.subscriptions
            usage_collection = db.usage_records

            # Check organization subscription first if organization_id provided
            subscription_doc = None
            if organization_id:
                subscription_doc = subscriptions_collection.find_one({
                    "organization_id": ObjectId(organization_id),
                    "status": SubscriptionStatus.ACTIVE.value
                })

            # Fall back to user subscription
            if not subscription_doc:
                subscription_doc = subscriptions_collection.find_one({
                    "user_id": ObjectId(user_id),
                    "status": SubscriptionStatus.ACTIVE.value
                })

            # For free users without subscription, track usage separately (lifetime cap)
            if not subscription_doc:
                usage_record = {
                    "user_id": ObjectId(user_id),
                    "organization_id": ObjectId(organization_id) if organization_id else None,
                    "subscription_id": None,
                    "action": action,
                    "resource_type": resource_type,
                    "resource_id": ObjectId(resource_id) if resource_id else None,
                    "word_count": word_count,
                    "billing_cycle_start": datetime.utcnow(),
                    "billing_cycle_end": datetime.utcnow(),  # No billing cycle for free users
                    "created_at": datetime.utcnow()
                }

                usage_collection.insert_one(usage_record)
                client.close()
                return True

            # Update subscription word usage counter
            subscriptions_collection.update_one(
                {"_id": subscription_doc["_id"]},
                {
                    "$inc": {"words_used": word_count},
                    "$set": {"updated_at": datetime.utcnow()}
                }
            )

            # Create detailed usage record
            usage_record = {
                "user_id": ObjectId(user_id),
                "organization_id": ObjectId(organization_id) if organization_id else None,
                "subscription_id": subscription_doc["_id"],
                "action": action,
                "resource_type": resource_type,
                "resource_id": ObjectId(resource_id) if resource_id else None,
                "word_count": word_count,
                "billing_cycle_start": subscription_doc.get("billing_cycle_start"),
                "billing_cycle_end": subscription_doc.get("billing_cycle_end"),
                "created_at": datetime.utcnow()
            }

            usage_collection.insert_one(usage_record)
            client.close()
            return True

        except Exception as e:
            import logging
            logging.getLogger(__name__).error(f"Error recording usage (sync): {e}")
            return False

    async def get_current_usage(self, user_id: str) -> int:
        """Get current month's word usage for a user.

        Args:
            user_id: User ID to get usage for

        Returns:
            Number of words used this month
        """
        db = get_database()
        subscriptions_collection = db.subscriptions
        usage_collection = db.usage_records

        # Check if user has active subscription
        subscription_doc = await subscriptions_collection.find_one({
            "user_id": PyObjectId(user_id),
            "status": SubscriptionStatus.ACTIVE
        })

        if subscription_doc:
            subscription = Subscription(**subscription_doc)
            return subscription.words_used

        # For free users, sum ALL word_count from usage records (lifetime cap, no monthly reset)
        pipeline = [
            {
                "$match": {
                    "user_id": PyObjectId(user_id),
                    "action": "post_generated"
                }
            },
            {
                "$group": {
                    "_id": None,
                    "total_words": {"$sum": "$word_count"}
                }
            }
        ]

        result = await usage_collection.aggregate(pipeline).to_list(1)
        return result[0]["total_words"] if result else 0

    async def reset_monthly_usage(self, user_id: str) -> bool:
        """Reset monthly word usage for a user (called during billing cycle reset).

        Args:
            user_id: User ID to reset usage for

        Returns:
            True if reset successful
        """
        db = get_database()
        subscriptions_collection = db.subscriptions

        await subscriptions_collection.update_one(
            {
                "user_id": PyObjectId(user_id),
                "status": SubscriptionStatus.ACTIVE
            },
            {
                "$set": {
                    "words_used": 0,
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
        db = get_database()
        subscriptions_collection = db.subscriptions

        subscription_doc = await subscriptions_collection.find_one({
            "user_id": PyObjectId(user_id),
            "status": SubscriptionStatus.ACTIVE
        })

        if not subscription_doc:
            # Free user
            current_usage = await self.get_current_usage(user_id)
            free_limit = get_word_limit_for_plan(PlanType.FREE)
            return (current_usage / free_limit) * 100 if free_limit > 0 else 0

        subscription = Subscription(**subscription_doc)

        # Handle unlimited plans
        if subscription.words_limit == -1:
            return 0.0

        return (subscription.words_used / subscription.words_limit) * 100 if subscription.words_limit > 0 else 0


# Global service instance
usage_service = UsageService()