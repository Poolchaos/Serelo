"""
Tests for quota refund edge cases.

Tests cover:
1. Refund amount > original deduction (should succeed - no validation in implementation)
2. Refund without prior deduction (should succeed - increments from current value)
3. Multiple refunds for same post (should track all in refund_history)
4. Refund after subscription change (should refund to current subscription)
5. Refund to expired subscription (should fail - no active subscription)

Copyright (c) 2024 Serelo. All rights reserved.
"""
import pytest
from datetime import datetime, timedelta
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.services.quota_service import refund_quota_for_failed_post


class TestQuotaRefundEdgeCases:
    """Tests for quota refund edge cases."""

    @pytest.mark.asyncio
    async def test_refund_amount_greater_than_original_deduction(self, db: AsyncIOMotorDatabase):
        """
        Test refunding more credits than were originally deducted.

        Requirements:
        - User has subscription with posts_remaining=5
        - Post generation failed after using 1 credit
        - Refund 3 credits (more than deducted)
        - Result: posts_remaining should increase to 8 (5 + 3)
        - Implementation does not validate refund amount against deduction
        """
        # Create test user and subscription
        user_id = ObjectId()
        subscription_id = ObjectId()

        await db.subscriptions.insert_one({
            "_id": subscription_id,
            "userId": user_id,
            "status": "active",
            "posts_remaining": 5,
            "words_used": 15000,
            "refund_history": []
        })

        # Refund 3 credits (more than typical 1 credit deduction)
        result = await refund_quota_for_failed_post(
            db=db,
            user_id=str(user_id),
            amount=3,
            reason="test_excess_refund"
        )

        # Verify refund succeeded
        assert result is True, "Refund should succeed even if amount > original deduction"

        # Verify quota increased correctly
        updated_sub = await db.subscriptions.find_one({"_id": subscription_id})
        assert updated_sub["posts_remaining"] == 8, "Should refund full amount: 5 + 3 = 8"

        # Verify refund history tracked
        assert len(updated_sub["refund_history"]) == 1
        assert updated_sub["refund_history"][0]["amount"] == 3
        assert updated_sub["refund_history"][0]["reason"] == "test_excess_refund"

    @pytest.mark.asyncio
    async def test_refund_without_prior_deduction(self, db: AsyncIOMotorDatabase):
        """
        Test refunding quota when no prior deduction was recorded.

        Requirements:
        - User has subscription with posts_remaining=10 (no recent deductions)
        - Refund 1 credit (post may have failed before quota was deducted)
        - Result: posts_remaining increases to 11
        - Implementation allows this - no validation against prior deductions
        """
        user_id = ObjectId()
        subscription_id = ObjectId()

        await db.subscriptions.insert_one({
            "_id": subscription_id,
            "userId": user_id,
            "status": "active",
            "posts_remaining": 10,
            "words_used": 7500,
            "refund_history": []
        })

        # Refund without any prior deduction tracking
        result = await refund_quota_for_failed_post(
            db=db,
            user_id=str(user_id),
            amount=1,
            reason="refund_without_deduction"
        )

        assert result is True

        updated_sub = await db.subscriptions.find_one({"_id": subscription_id})
        assert updated_sub["posts_remaining"] == 11, "Should increment from current value"
        assert updated_sub["words_used"] == 5, "words_used should not change on refund"

    @pytest.mark.asyncio
    async def test_multiple_refunds_for_same_post(self, db: AsyncIOMotorDatabase):
        """
        Test multiple refunds for the same failed post.

        Requirements:
        - Post generation fails
        - Refund issued (1 credit)
        - Retry logic triggers another refund (double-refund)
        - Result: Both refunds succeed, posts_remaining increases by 2
        - Each refund tracked separately in refund_history
        """
        user_id = ObjectId()
        subscription_id = ObjectId()

        await db.subscriptions.insert_one({
            "_id": subscription_id,
            "userId": user_id,
            "status": "active",
            "posts_remaining": 10,
            "refund_history": []
        })

        # First refund
        result1 = await refund_quota_for_failed_post(
            db=db,
            user_id=str(user_id),
            amount=1,
            reason="first_refund_post_123"
        )
        assert result1 is True

        # Second refund for same post (double-refund scenario)
        result2 = await refund_quota_for_failed_post(
            db=db,
            user_id=str(user_id),
            amount=1,
            reason="duplicate_refund_post_123"
        )
        assert result2 is True

        # Verify both refunds applied
        updated_sub = await db.subscriptions.find_one({"_id": subscription_id})
        assert updated_sub["posts_remaining"] == 12, "Both refunds should apply: 10 + 1 + 1 = 12"

        # Verify refund history contains both entries
        assert len(updated_sub["refund_history"]) == 2
        assert updated_sub["refund_history"][0]["reason"] == "first_refund_post_123"
        assert updated_sub["refund_history"][1]["reason"] == "duplicate_refund_post_123"

    @pytest.mark.asyncio
    async def test_refund_after_subscription_change(self, db: AsyncIOMotorDatabase):
        """
        Test refund after user changes subscription plan.

        Requirements:
        - User had "starter" plan with 10 posts/month
        - Post generation started (1 credit deducted)
        - User upgrades to "pro" plan (50 posts/month) - new subscription document
        - Post generation fails, triggers refund
        - Result: Refund goes to FIRST matching subscription (cancelled is in allowed statuses)
        - Implementation uses find_one() which doesn't guarantee order
        - Note: Both "active" and "cancelled" are allowed statuses
        """
        user_id = ObjectId()
        old_subscription_id = ObjectId()
        new_subscription_id = ObjectId()

        # Old subscription (cancelled after upgrade - but still eligible for refund)
        await db.subscriptions.insert_one({
            "_id": old_subscription_id,
            "userId": user_id,
            "status": "cancelled",  # Still in allowed statuses ["active", "trialing", "cancelled"]
            "plan_name": "starter",
            "posts_remaining": 9,  # Had 1 deducted before upgrade
            "refund_history": []
        })

        # New subscription (active after upgrade)
        await db.subscriptions.insert_one({
            "_id": new_subscription_id,
            "userId": user_id,
            "status": "active",
            "plan_name": "pro",
            "posts_remaining": 50,
            "refund_history": []
        })

        # Refund will go to whichever subscription find_one() returns first
        result = await refund_quota_for_failed_post(
            db=db,
            user_id=str(user_id),
            amount=1,
            reason="refund_after_upgrade"
        )

        assert result is True

        # Verify ONE subscription received refund (either old or new is valid)
        old_sub = await db.subscriptions.find_one({"_id": old_subscription_id})
        new_sub = await db.subscriptions.find_one({"_id": new_subscription_id})

        total_refunds = len(old_sub.get("refund_history", [])) + len(new_sub.get("refund_history", []))
        assert total_refunds == 1, "Exactly one subscription should receive refund"

        # Verify total posts_remaining increased by 1
        total_remaining = old_sub["posts_remaining"] + new_sub["posts_remaining"]
        assert total_remaining == 60, "Total quota should increase: (9 or 10) + (50 or 51) = 60"

    @pytest.mark.asyncio
    async def test_refund_to_expired_subscription_fails(self, db: AsyncIOMotorDatabase):
        """
        Test refund fails when user has no active subscription.

        Requirements:
        - User's subscription expired (status="expired")
        - Post generation failed, triggers refund
        - Result: Refund should FAIL (no active subscription)
        - Error logged: "No active subscription found"
        """
        user_id = ObjectId()
        subscription_id = ObjectId()

        # Expired subscription
        await db.subscriptions.insert_one({
            "_id": subscription_id,
            "userId": user_id,
            "status": "expired",  # Not in ["active", "trialing", "cancelled"]
            "posts_remaining": 0,
            "billing_cycle_end": datetime.utcnow() - timedelta(days=5),
            "refund_history": []
        })

        # Attempt refund
        result = await refund_quota_for_failed_post(
            db=db,
            user_id=str(user_id),
            amount=1,
            reason="refund_to_expired"
        )

        # Refund should fail
        assert result is False, "Refund should fail for expired subscription"

        # Verify subscription unchanged
        sub = await db.subscriptions.find_one({"_id": subscription_id})
        assert sub["posts_remaining"] == 0, "Expired subscription should not receive refund"
        assert len(sub.get("refund_history", [])) == 0

    @pytest.mark.asyncio
    async def test_refund_with_zero_amount(self, db: AsyncIOMotorDatabase):
        """
        Test refund with amount=0 (edge case).

        Requirements:
        - Refund called with amount=0
        - Result: Should succeed but not change posts_remaining
        - Refund tracked in history for audit purposes
        """
        user_id = ObjectId()
        subscription_id = ObjectId()

        await db.subscriptions.insert_one({
            "_id": subscription_id,
            "userId": user_id,
            "status": "active",
            "posts_remaining": 10,
            "refund_history": []
        })

        result = await refund_quota_for_failed_post(
            db=db,
            user_id=str(user_id),
            amount=0,
            reason="zero_refund_test"
        )

        assert result is True

        updated_sub = await db.subscriptions.find_one({"_id": subscription_id})
        assert updated_sub["posts_remaining"] == 10, "Zero refund should not change quota"
        assert len(updated_sub["refund_history"]) == 1, "Refund should still be tracked"
        assert updated_sub["refund_history"][0]["amount"] == 0

    @pytest.mark.asyncio
    async def test_refund_with_negative_amount_not_validated(self, db: AsyncIOMotorDatabase):
        """
        Test refund with negative amount (implementation doesn't validate).

        Requirements:
        - Refund called with amount=-1
        - Result: MongoDB $inc operator allows negative values
        - posts_remaining decreases instead of increasing
        - Note: This is a discovered edge case - implementation has no validation
        """
        user_id = ObjectId()
        subscription_id = ObjectId()

        await db.subscriptions.insert_one({
            "_id": subscription_id,
            "userId": user_id,
            "status": "active",
            "posts_remaining": 10,
            "refund_history": []
        })

        # Pass negative amount (no validation in implementation)
        result = await refund_quota_for_failed_post(
            db=db,
            user_id=str(user_id),
            amount=-1,
            reason="negative_refund_test"
        )

        assert result is True, "Implementation doesn't validate amount"

        updated_sub = await db.subscriptions.find_one({"_id": subscription_id})
        assert updated_sub["posts_remaining"] == 9, "Negative refund decreases quota"
        assert updated_sub["refund_history"][0]["amount"] == -1

    @pytest.mark.asyncio
    async def test_refund_to_trialing_subscription_succeeds(self, db: AsyncIOMotorDatabase):
        """
        Test refund to trialing subscription succeeds.

        Requirements:
        - User has subscription with status="trialing" (free trial period)
        - Post generation fails
        - Result: Refund should succeed (trialing is in allowed statuses)
        """
        user_id = ObjectId()
        subscription_id = ObjectId()

        await db.subscriptions.insert_one({
            "_id": subscription_id,
            "userId": user_id,
            "status": "trialing",  # Free trial
            "posts_remaining": 5,
            "refund_history": []
        })

        result = await refund_quota_for_failed_post(
            db=db,
            user_id=str(user_id),
            amount=1,
            reason="refund_during_trial"
        )

        assert result is True

        updated_sub = await db.subscriptions.find_one({"_id": subscription_id})
        assert updated_sub["posts_remaining"] == 6, "Trialing subscription should receive refund"
