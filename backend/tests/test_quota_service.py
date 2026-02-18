# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Unit tests for quota service module.

Tests quota refund, check, and deduction functions:
- refund_quota_for_failed_post() with audit trail
- check_user_quota() for sufficient/insufficient quota
- deduct_quota() with atomic operations
- Edge cases (no subscription, zero quota, negative amounts)

Run in Docker:
    docker-compose exec api pytest tests/test_quota_service.py -v
"""
import pytest
import pytest_asyncio
from datetime import datetime
from bson import ObjectId
from app.services.quota_service import (
    refund_quota_for_failed_post,
    check_user_quota,
    deduct_quota
)


pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def test_user_with_quota(db):
    """Create a test user with active subscription and quota."""
    user_id = ObjectId()

    # Create active subscription with quota (new post-based model)
    subscription_data = {
        "_id": ObjectId(),
        "userId": user_id,  # Use camelCase to match quota service
        "plan": "PRO",
        "status": "active",
        "postsGenerated": 10,  # Already generated 10 posts
        "postsLimit": 60,  # Limit is 60, so 50 remaining
        "words_used": 15000,  # DEPRECATED: Keep for backward compatibility
        "refundHistory": [],
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow()
    }

    await db.subscriptions.insert_one(subscription_data)

    yield user_id, subscription_data["_id"]

    # Cleanup
    await db.subscriptions.delete_one({"userId": user_id})


@pytest_asyncio.fixture
async def test_user_no_quota(db):
    """Create a test user with zero quota."""
    user_id = ObjectId()

    subscription_data = {
        "_id": ObjectId(),
        "userId": user_id,  # Use camelCase to match quota service
        "plan": "FREE",
        "status": "active",
        "postsGenerated": 10,  # Already used all 10 posts
        "postsLimit": 10,  # Free plan limit
        "words_used": 7500,  # DEPRECATED: Keep for backward compatibility
        "refundHistory": [],
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow()
    }

    await db.subscriptions.insert_one(subscription_data)

    yield user_id, subscription_data["_id"]

    # Cleanup
    await db.subscriptions.delete_one({"userId": user_id})


@pytest_asyncio.fixture
async def test_user_no_subscription(db):
    """Create a test user with no subscription."""
    user_id = ObjectId()
    yield user_id
    # No cleanup needed


class TestQuotaService:
    """Test suite for quota service functions."""

    # ========== REFUND TESTS ==========

    @pytest.mark.asyncio
    async def test_refund_quota_success(self, db, test_user_with_quota):
        """Test successful quota refund decrements postsGenerated."""
        user_id, subscription_id = test_user_with_quota

        # Refund 1 post
        result = await refund_quota_for_failed_post(
            db, str(user_id), 1, "Rate limit error"
        )

        assert result is True

        # Verify postsGenerated decreased
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["postsGenerated"] == 9  # Was 10, now 9 (1 refunded)

    @pytest.mark.asyncio
    async def test_refund_quota_audit_trail(self, db, test_user_with_quota):
        """Test refund adds entry to refund_history."""
        user_id, subscription_id = test_user_with_quota

        # Refund with specific reason
        reason = "Retriable error: 429 rate limit"
        await refund_quota_for_failed_post(db, str(user_id), 1, reason)

        # Verify refundHistory entry
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        refund_history = subscription.get("refundHistory", [])

        assert len(refund_history) == 1
        assert refund_history[0]["amount"] == 1
        assert refund_history[0]["reason"] == reason
        assert "refundedAt" in refund_history[0]

    @pytest.mark.asyncio
    async def test_refund_quota_multiple_refunds(self, db, test_user_with_quota):
        """Test multiple refunds accumulate correctly."""
        user_id, subscription_id = test_user_with_quota

        # Refund 3 times
        await refund_quota_for_failed_post(db, str(user_id), 1, "Error 1")
        await refund_quota_for_failed_post(db, str(user_id), 2, "Error 2")
        await refund_quota_for_failed_post(db, str(user_id), 1, "Error 3")

        # Verify total refunded
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["postsGenerated"] == 6  # 10 - 1 - 2 - 1 = 6

        # Verify all refund entries
        refund_history = subscription.get("refundHistory", [])
        assert len(refund_history) == 3

    @pytest.mark.asyncio
    async def test_refund_quota_no_subscription(self, db, test_user_no_subscription):
        """Test refund fails gracefully when no subscription exists."""
        user_id = test_user_no_subscription

        result = await refund_quota_for_failed_post(
            db, str(user_id), 1, "Test error"
        )

        assert result is False

    @pytest.mark.asyncio
    async def test_refund_quota_zero_amount(self, db, test_user_with_quota):
        """Test refund with zero amount doesn't change quota."""
        user_id, subscription_id = test_user_with_quota

        result = await refund_quota_for_failed_post(
            db, str(user_id), 0, "Zero refund"
        )

        # Should still succeed
        assert result is True

        # Verify postsGenerated unchanged
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["postsGenerated"] == 10  # Unchanged

    # ========== CHECK QUOTA TESTS ==========

    @pytest.mark.asyncio
    async def test_check_user_quota_sufficient(self, db, test_user_with_quota):
        """Test check returns True when quota is sufficient."""
        user_id, _ = test_user_with_quota

        has_quota, remaining = await check_user_quota(db, str(user_id), 10)

        assert has_quota is True
        assert remaining == 50

    @pytest.mark.asyncio
    async def test_check_user_quota_insufficient(self, db, test_user_no_quota):
        """Test check returns False when quota is insufficient."""
        user_id, _ = test_user_no_quota

        has_quota, remaining = await check_user_quota(db, str(user_id), 5)

        assert has_quota is False
        assert remaining == 0

    @pytest.mark.asyncio
    async def test_check_user_quota_exact_amount(self, db, test_user_with_quota):
        """Test check with exact remaining amount."""
        user_id, _ = test_user_with_quota

        has_quota, remaining = await check_user_quota(db, str(user_id), 50)

        assert has_quota is True  # 50 >= 50
        assert remaining == 50

    @pytest.mark.asyncio
    async def test_check_user_quota_no_subscription(self, db, test_user_no_subscription):
        """Test check returns False when no subscription exists."""
        user_id = test_user_no_subscription

        has_quota, remaining = await check_user_quota(db, str(user_id), 1)

        assert has_quota is False
        assert remaining == 0

    @pytest.mark.asyncio
    async def test_check_user_quota_large_amount(self, db, test_user_with_quota):
        """Test check with very large requested amount."""
        user_id, _ = test_user_with_quota

        has_quota, remaining = await check_user_quota(db, str(user_id), 1000)

        assert has_quota is False
        assert remaining == 50

    # ========== DEDUCT QUOTA TESTS ==========

    @pytest.mark.asyncio
    async def test_deduct_quota_success(self, db, test_user_with_quota):
        """Test successful quota deduction."""
        user_id, subscription_id = test_user_with_quota

        result = await deduct_quota(db, str(user_id), 5)

        assert result is True

        # Verify postsGenerated increased
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["postsGenerated"] == 15  # Was 10, now 10 + 5 = 15

    @pytest.mark.asyncio
    async def test_deduct_quota_atomic_check(self, db, test_user_no_quota):
        """Test deduct fails atomically when insufficient quota."""
        user_id, subscription_id = test_user_no_quota

        # Try to deduct 5 but only 0 available
        result = await deduct_quota(db, str(user_id), 5)

        assert result is False

        # Verify postsGenerated unchanged (already at limit)
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["postsGenerated"] == 10  # At limit, unchanged

    @pytest.mark.asyncio
    async def test_deduct_quota_exact_amount(self, db, test_user_with_quota):
        """Test deducting exact remaining amount."""
        user_id, subscription_id = test_user_with_quota

        result = await deduct_quota(db, str(user_id), 50)

        assert result is True

        # Verify postsGenerated is now at limit
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["postsGenerated"] == 60  # 10 + 50 = 60 (at limit)

    @pytest.mark.asyncio
    async def test_deduct_quota_no_subscription(self, db, test_user_no_subscription):
        """Test deduct fails when no subscription exists."""
        user_id = test_user_no_subscription

        result = await deduct_quota(db, str(user_id), 1)

        assert result is False

    @pytest.mark.asyncio
    async def test_deduct_quota_single_post(self, db, test_user_with_quota):
        """Test deducting 1 post (common case)."""
        user_id, subscription_id = test_user_with_quota

        result = await deduct_quota(db, str(user_id), 1)

        assert result is True

        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["postsGenerated"] == 11  # 10 + 1 = 11

    # ========== COMBINED WORKFLOW TESTS ==========

    @pytest.mark.asyncio
    async def test_deduct_then_refund_workflow(self, db, test_user_with_quota):
        """Test realistic workflow: deduct quota, then refund on failure."""
        user_id, subscription_id = test_user_with_quota

        # Initial: 10 generated, 50 remaining

        # Deduct for retry attempt
        deduct_result = await deduct_quota(db, str(user_id), 3)
        assert deduct_result is True

        # Now: 13 generated, 47 remaining
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["postsGenerated"] == 13

        # Simulate retriable failure - refund
        refund_result = await refund_quota_for_failed_post(
            db, str(user_id), 3, "503 Service Unavailable"
        )
        assert refund_result is True

        # Back to: 10 generated, 50 remaining
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["postsGenerated"] == 10

        # Verify refund audit trail
        refund_history = subscription.get("refundHistory", [])
        assert len(refund_history) == 1
        assert refund_history[0]["amount"] == 3

    @pytest.mark.asyncio
    async def test_multiple_deducts_then_refund(self, db, test_user_with_quota):
        """Test multiple deductions with partial refund."""
        user_id, subscription_id = test_user_with_quota

        # Deduct 3 times (10 posts each)
        await deduct_quota(db, str(user_id), 10)
        await deduct_quota(db, str(user_id), 10)
        await deduct_quota(db, str(user_id), 10)

        # Now: 40 generated (10 + 30), 20 remaining
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["postsGenerated"] == 40

        # Refund 5 for retriable failures
        await refund_quota_for_failed_post(db, str(user_id), 5, "Rate limit")

        # Now: 35 generated, 25 remaining
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["postsGenerated"] == 35

    # ========== UNLIMITED PLAN TESTS ==========

    @pytest.mark.asyncio
    async def test_check_quota_unlimited_plan(self, db):
        """Test check returns unlimited for plans with postsLimit = -1."""
        user_id = ObjectId()

        # Create unlimited plan subscription (Starter, Pro, Agency, Enterprise)
        subscription_data = {
            "_id": ObjectId(),
            "userId": user_id,
            "plan": "STARTER",
            "status": "active",
            "postsGenerated": 500,  # Already generated 500 posts
            "postsLimit": -1,  # Unlimited (fair-use applies)
            "refundHistory": [],
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow()
        }

        await db.subscriptions.insert_one(subscription_data)

        # Check quota - should always have quota
        has_quota, remaining = await check_user_quota(db, str(user_id), 100)

        assert has_quota is True
        assert remaining == -1  # -1 indicates unlimited

        # Cleanup
        await db.subscriptions.delete_one({"userId": user_id})

    @pytest.mark.asyncio
    async def test_deduct_quota_unlimited_plan(self, db):
        """Test deduct still tracks usage for unlimited plans."""
        user_id = ObjectId()

        subscription_data = {
            "_id": ObjectId(),
            "userId": user_id,
            "plan": "PRO",
            "status": "active",
            "postsGenerated": 100,
            "postsLimit": -1,  # Unlimited
            "refundHistory": [],
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow()
        }

        subscription_id = subscription_data["_id"]
        await db.subscriptions.insert_one(subscription_data)

        # Deduct from unlimited plan
        result = await deduct_quota(db, str(user_id), 50)

        assert result is True

        # Verify usage is tracked (for fair-use monitoring)
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["postsGenerated"] == 150  # 100 + 50

        # Cleanup
        await db.subscriptions.delete_one({"userId": user_id})
