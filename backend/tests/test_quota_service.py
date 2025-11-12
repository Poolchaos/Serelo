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

    # Create active subscription with quota
    subscription_data = {
        "_id": ObjectId(),
        "userId": user_id,  # Use camelCase to match quota service
        "plan": "PRO",
        "status": "active",
        "posts_remaining": 50,
        "words_used": 15000,
        "refund_history": [],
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
        "posts_remaining": 0,
        "words_used": 7500,
        "refund_history": [],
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
        """Test successful quota refund increments posts_remaining."""
        user_id, subscription_id = test_user_with_quota

        # Refund 1 post
        result = await refund_quota_for_failed_post(
            db, str(user_id), 1, "Rate limit error"
        )

        assert result is True

        # Verify posts_remaining increased
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["posts_remaining"] == 51  # Was 50, now 51

    @pytest.mark.asyncio
    async def test_refund_quota_audit_trail(self, db, test_user_with_quota):
        """Test refund adds entry to refund_history."""
        user_id, subscription_id = test_user_with_quota

        # Refund with specific reason
        reason = "Retriable error: 429 rate limit"
        await refund_quota_for_failed_post(db, str(user_id), 1, reason)

        # Verify refund_history entry
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        refund_history = subscription.get("refund_history", [])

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
        assert subscription["posts_remaining"] == 54  # 50 + 1 + 2 + 1

        # Verify all refund entries
        refund_history = subscription.get("refund_history", [])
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

        # Verify posts_remaining unchanged
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["posts_remaining"] == 50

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

        # Verify posts_remaining decreased
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["posts_remaining"] == 45  # Was 50, now 45

    @pytest.mark.asyncio
    async def test_deduct_quota_atomic_check(self, db, test_user_no_quota):
        """Test deduct fails atomically when insufficient quota."""
        user_id, subscription_id = test_user_no_quota

        # Try to deduct 5 but only 0 available
        result = await deduct_quota(db, str(user_id), 5)

        assert result is False

        # Verify posts_remaining unchanged
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["posts_remaining"] == 0

    @pytest.mark.asyncio
    async def test_deduct_quota_exact_amount(self, db, test_user_with_quota):
        """Test deducting exact remaining amount."""
        user_id, subscription_id = test_user_with_quota

        result = await deduct_quota(db, str(user_id), 50)

        assert result is True

        # Verify posts_remaining is now 0
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["posts_remaining"] == 0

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
        assert subscription["posts_remaining"] == 49

    # ========== COMBINED WORKFLOW TESTS ==========

    @pytest.mark.asyncio
    async def test_deduct_then_refund_workflow(self, db, test_user_with_quota):
        """Test realistic workflow: deduct quota, then refund on failure."""
        user_id, subscription_id = test_user_with_quota

        # Initial: 50 remaining

        # Deduct for retry attempt
        deduct_result = await deduct_quota(db, str(user_id), 3)
        assert deduct_result is True

        # Now: 47 remaining
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["posts_remaining"] == 47

        # Simulate retriable failure - refund
        refund_result = await refund_quota_for_failed_post(
            db, str(user_id), 3, "503 Service Unavailable"
        )
        assert refund_result is True

        # Back to: 50 remaining
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["posts_remaining"] == 50

        # Verify refund audit trail
        refund_history = subscription.get("refund_history", [])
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

        # Now: 20 remaining (50 - 30)
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["posts_remaining"] == 20

        # Refund 5 for retriable failures
        await refund_quota_for_failed_post(db, str(user_id), 5, "Rate limit")

        # Now: 25 remaining
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["posts_remaining"] == 25
