# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Quota management service for handling quota refunds."""
import logging
from datetime import datetime
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId

logger = logging.getLogger(__name__)


async def refund_quota_for_failed_post(
    db: AsyncIOMotorDatabase,
    user_id: str,
    amount: int = 1,
    reason: str = "retriable_error"
) -> bool:
    """
    Refund quota credit(s) to user for failed post generation.

    This function refunds post generation quota when a post fails with
    a retriable error. The refund is tracked in a refund_history array
    for auditability.

    Args:
        db: Database connection
        user_id: User ID to refund
        amount: Number of credits to refund (default 1)
        reason: Reason for refund (for logging and audit trail)

    Returns:
        True if refund successful, False otherwise
    """
    try:
        # Convert user_id string to ObjectId for MongoDB query
        user_obj_id = ObjectId(user_id)

        # Find user's current subscription to get quota collection
        # EPSILON-04: Use "user_id" (snake_case) to match Subscription model field
        subscription = await db.subscriptions.find_one({
            "user_id": user_obj_id,
            "status": {"$in": ["active", "trialing", "cancelled"]}
        })

        if not subscription:
            logger.error(f"No active subscription found for user {user_id}, cannot refund quota")
            return False

        # Refund the quota by decrementing posts_generated
        refund_entry = {
            "amount": amount,
            "reason": reason,
            "refundedAt": datetime.utcnow()
        }

        result = await db.subscriptions.update_one(
            {"_id": subscription["_id"]},
            {
                "$inc": {"postsGenerated": -amount},  # Decrement posts_generated to refund
                "$push": {"refundHistory": refund_entry}
            }
        )

        if result.modified_count > 0:
            logger.info(f"✅ Refunded {amount} credit(s) to user {user_id}: {reason}")
            return True
        else:
            logger.error(f"❌ Failed to refund {amount} credit(s) to user {user_id}")
            return False

    except Exception as e:
        logger.error(f"Error refunding quota for user {user_id}: {e}")
        return False


async def check_user_quota(
    db: AsyncIOMotorDatabase,
    user_id: str,
    required_amount: int = 1
) -> tuple[bool, int]:
    """
    Check if user has sufficient quota.

    Args:
        db: Database connection
        user_id: User ID to check
        required_amount: Number of credits required

    Returns:
        Tuple of (has_quota, remaining_quota)
    """
    try:
        # Convert user_id string to ObjectId for MongoDB query
        user_obj_id = ObjectId(user_id)

        # EPSILON-04: Use "user_id" (snake_case) to match Subscription model field
        subscription = await db.subscriptions.find_one({
            "user_id": user_obj_id,
            "status": {"$in": ["active", "trialing", "cancelled"]}
        })

        if not subscription:
            return (False, 0)

        posts_generated = subscription.get("postsGenerated", 0)
        posts_limit = subscription.get("postsLimit", 0)

        # For unlimited plans (posts_limit = -1), always has quota
        if posts_limit == -1:
            return (True, -1)  # -1 indicates unlimited

        # For limited plans, calculate remaining
        remaining = posts_limit - posts_generated
        has_quota = remaining >= required_amount

        return (has_quota, remaining)

    except Exception as e:
        logger.error(f"Error checking quota for user {user_id}: {e}")
        return (False, 0)


async def deduct_quota(
    db: AsyncIOMotorDatabase,
    user_id: str,
    amount: int = 1
) -> bool:
    """
    Deduct quota from user's subscription.

    Args:
        db: Database connection
        user_id: User ID
        amount: Number of credits to deduct

    Returns:
        True if deduction successful
    """
    try:
        # Convert user_id string to ObjectId for MongoDB query
        user_obj_id = ObjectId(user_id)

        # EPSILON-04: Use "user_id" (snake_case) to match Subscription model field
        subscription = await db.subscriptions.find_one({
            "user_id": user_obj_id,
            "status": {"$in": ["active", "trialing", "cancelled"]}
        })

        if not subscription:
            logger.error(f"No active subscription found for user {user_id}")
            return False

        posts_limit = subscription.get("postsLimit", 0)
        posts_generated = subscription.get("postsGenerated", 0)

        # For unlimited plans (posts_limit = -1), always allow but track usage
        if posts_limit == -1:
            result = await db.subscriptions.update_one(
                {"_id": subscription["_id"]},
                {"$inc": {"postsGenerated": amount}}
            )
        else:
            # For limited plans, ensure we have enough quota before deducting
            result = await db.subscriptions.update_one(
                {
                    "_id": subscription["_id"],
                    "postsGenerated": {"$lte": posts_limit - amount}  # Ensure we have enough
                },
                {"$inc": {"postsGenerated": amount}}
            )

        if result.modified_count > 0:
            logger.info(f"✅ Deducted {amount} credit(s) from user {user_id}")
            return True
        else:
            logger.warning(f"❌ Failed to deduct quota - insufficient credits for user {user_id}")
            return False

    except Exception as e:
        logger.error(f"Error deducting quota for user {user_id}: {e}")
        return False
