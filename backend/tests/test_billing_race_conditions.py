# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Unit tests for billing service race condition handling.

Tests atomic MongoDB operations to prevent:
1. Concurrent quota deductions causing negative balance
2. Double-deduction from parallel requests
3. Accurate deduction counts matching request volume

These tests simulate concurrent requests using asyncio.gather()
to validate that MongoDB's atomic $inc operations prevent race conditions.

Run in Docker:
    docker-compose exec api pytest tests/test_billing_race_conditions.py -v
"""
import pytest
import pytest_asyncio
import asyncio
from datetime import datetime
from bson import ObjectId

from app.services.quota_service import deduct_quota, check_user_quota


pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def test_user_with_limited_quota(db):
    """Create a test user with limited quota (5 posts remaining)."""
    user_id = ObjectId()

    subscription_data = {
        "_id": ObjectId(),
        "userId": user_id,
        "plan": "STARTER",
        "status": "active",
        "postsGenerated": 5,  # Already used 5
        "postsLimit": 10,     # Limit is 10, so 5 remaining
        "refundHistory": [],
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow()
    }

    await db.subscriptions.insert_one(subscription_data)

    yield str(user_id), subscription_data["_id"]

    # Cleanup
    await db.subscriptions.delete_one({"userId": user_id})


@pytest_asyncio.fixture
async def test_user_at_quota_limit(db):
    """Create a test user at their quota limit (0 remaining)."""
    user_id = ObjectId()

    subscription_data = {
        "_id": ObjectId(),
        "userId": user_id,
        "plan": "STARTER",
        "status": "active",
        "postsGenerated": 10,  # At limit
        "postsLimit": 10,      # No remaining quota
        "refundHistory": [],
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow()
    }

    await db.subscriptions.insert_one(subscription_data)

    yield str(user_id), subscription_data["_id"]

    # Cleanup
    await db.subscriptions.delete_one({"userId": user_id})


class TestBillingRaceConditions:
    """Test suite for billing service race condition handling."""

    @pytest.mark.asyncio
    async def test_concurrent_deductions_never_go_negative(self, db, test_user_with_limited_quota):
        """
        CRITICAL: Test concurrent quota deductions never result in negative balance.

        Scenario:
        - User has 5 posts remaining
        - 10 concurrent requests try to deduct 1 post each
        - Expected: Only 5 requests succeed (MongoDB atomic operations)
        - Expected: Final balance is 0 (not negative)
        - Expected: postsGenerated = 10 (limit), not 15
        """
        user_id, subscription_id = test_user_with_limited_quota

        # Simulate 10 concurrent deduction requests
        concurrent_requests = 10
        results = await asyncio.gather(
            *[deduct_quota(db, user_id, 1) for _ in range(concurrent_requests)],
            return_exceptions=False
        )

        # Count successful deductions
        successful_deductions = sum(1 for result in results if result is True)

        # Verify only 5 succeeded (matching available quota)
        assert successful_deductions == 5, (
            f"Expected exactly 5 successful deductions, got {successful_deductions}"
        )

        # Verify final state
        subscription = await db.subscriptions.find_one({"_id": subscription_id})

        # Should be at limit, NOT over limit
        assert subscription["postsGenerated"] == 10, (
            f"Expected postsGenerated=10 (at limit), got {subscription['postsGenerated']}"
        )

        # Calculate remaining (should be 0, not negative)
        remaining = subscription["postsLimit"] - subscription["postsGenerated"]
        assert remaining == 0, f"Expected 0 remaining, got {remaining}"
        assert remaining >= 0, "CRITICAL: Balance went negative!"

    @pytest.mark.asyncio
    async def test_concurrent_deductions_accurate_count(self, db, test_user_with_limited_quota):
        """
        Test: Deduction count matches successful requests exactly.

        Scenario:
        - User has 5 posts remaining
        - 5 concurrent requests
        - All should succeed
        - postsGenerated should increase by exactly 5
        """
        user_id, subscription_id = test_user_with_limited_quota

        # Get initial state
        initial_subscription = await db.subscriptions.find_one({"_id": subscription_id})
        initial_generated = initial_subscription["postsGenerated"]

        # 5 concurrent requests (matches available quota)
        results = await asyncio.gather(
            *[deduct_quota(db, user_id, 1) for _ in range(5)],
            return_exceptions=False
        )

        # All should succeed
        assert all(results), "Expected all 5 requests to succeed"

        # Verify exact count
        final_subscription = await db.subscriptions.find_one({"_id": subscription_id})
        final_generated = final_subscription["postsGenerated"]

        deducted_count = final_generated - initial_generated
        assert deducted_count == 5, (
            f"Expected exactly 5 deductions, got {deducted_count}"
        )

    @pytest.mark.asyncio
    async def test_concurrent_deductions_at_limit_all_fail(self, db, test_user_at_quota_limit):
        """
        Test: Concurrent requests fail gracefully when at quota limit.

        Scenario:
        - User has 0 posts remaining (at limit)
        - 5 concurrent deduction attempts
        - All should fail (no negative balance)
        - postsGenerated remains at limit
        """
        user_id, subscription_id = test_user_at_quota_limit

        # Try 5 concurrent deductions
        results = await asyncio.gather(
            *[deduct_quota(db, user_id, 1) for _ in range(5)],
            return_exceptions=False
        )

        # All should fail
        assert all(result is False for result in results), (
            "Expected all requests to fail (user at quota limit)"
        )

        # Verify balance unchanged
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["postsGenerated"] == 10, (
            "postsGenerated should remain at limit (10)"
        )

    @pytest.mark.asyncio
    async def test_large_concurrent_request_volume(self, db, test_user_with_limited_quota):
        """
        Stress test: High-volume concurrent requests (50 requests, 5 quota).

        Validates MongoDB atomic operations under heavy load.
        """
        user_id, subscription_id = test_user_with_limited_quota

        # Simulate 50 concurrent requests (realistic API load spike)
        results = await asyncio.gather(
            *[deduct_quota(db, user_id, 1) for _ in range(50)],
            return_exceptions=False
        )

        # Count successes
        successful = sum(1 for r in results if r is True)

        # Should be exactly 5 (available quota)
        assert successful == 5, (
            f"Under high load (50 requests), expected 5 successes, got {successful}"
        )

        # Verify integrity
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["postsGenerated"] == 10
        assert (subscription["postsLimit"] - subscription["postsGenerated"]) >= 0

    @pytest.mark.asyncio
    async def test_mixed_deduction_amounts_concurrent(self, db):
        """
        Test: Concurrent requests with varying deduction amounts (1, 2, 3).

        Validates atomic operations work correctly with mixed request sizes.
        """
        user_id = ObjectId()

        subscription_data = {
            "_id": ObjectId(),
            "userId": user_id,
            "plan": "PRO",
            "status": "active",
            "postsGenerated": 0,
            "postsLimit": 10,  # 10 posts available
            "refundHistory": [],
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow()
        }

        await db.subscriptions.insert_one(subscription_data)

        try:
            # Mixed requests: 3 requests of amount 1, 2, 3 (total=6)
            # Plus 3 requests of amount 2 (total=6)
            # Grand total = 12 requested, but only 10 available
            results = await asyncio.gather(
                deduct_quota(db, str(user_id), 1),
                deduct_quota(db, str(user_id), 2),
                deduct_quota(db, str(user_id), 3),
                deduct_quota(db, str(user_id), 2),
                deduct_quota(db, str(user_id), 2),
                deduct_quota(db, str(user_id), 2),
                return_exceptions=False
            )

            # Some requests should succeed until quota exhausted
            successful_count = sum(1 for r in results if r is True)

            # Verify final state doesn't exceed limit
            subscription = await db.subscriptions.find_one({"_id": subscription_data["_id"]})
            assert subscription["postsGenerated"] <= 10, (
                "postsGenerated should never exceed limit"
            )

            # Verify no negative balance
            remaining = subscription["postsLimit"] - subscription["postsGenerated"]
            assert remaining >= 0, f"Balance went negative: {remaining}"

        finally:
            # Cleanup
            await db.subscriptions.delete_one({"userId": user_id})

    @pytest.mark.asyncio
    async def test_check_quota_during_concurrent_deductions(self, db, test_user_with_limited_quota):
        """
        Test: Quota checking remains accurate during concurrent deductions.

        Validates that check_user_quota() returns consistent results
        even while deductions are happening concurrently.
        """
        user_id, subscription_id = test_user_with_limited_quota

        # Mix check and deduct operations concurrently
        async def check_quota_operation():
            has_quota, remaining = await check_user_quota(db, user_id, 1)
            return ("check", has_quota, remaining)

        async def deduct_quota_operation():
            result = await deduct_quota(db, user_id, 1)
            return ("deduct", result)

        # Run mixed operations
        operations = [
            check_quota_operation(),
            deduct_quota_operation(),
            check_quota_operation(),
            deduct_quota_operation(),
            check_quota_operation(),
            deduct_quota_operation(),
            check_quota_operation(),
        ]

        results = await asyncio.gather(*operations, return_exceptions=False)

        # Verify final state is consistent
        final_check = await check_user_quota(db, user_id, 1)
        has_quota, remaining = final_check

        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        actual_remaining = subscription["postsLimit"] - subscription["postsGenerated"]

        # Check result should match actual state
        assert remaining == actual_remaining, (
            f"check_user_quota returned {remaining}, actual is {actual_remaining}"
        )

        # Verify no negative balance
        assert actual_remaining >= 0, "Balance went negative during mixed operations"


class TestBillingAtomicityGuarantees:
    """Test MongoDB atomic operation guarantees."""

    @pytest.mark.asyncio
    async def test_atomic_inc_never_skips_numbers(self, db):
        """
        Test: MongoDB $inc operations never skip sequence numbers.

        This validates that MongoDB's atomic increment guarantees
        no lost updates even under concurrent load.
        """
        user_id = ObjectId()

        subscription_data = {
            "_id": ObjectId(),
            "userId": user_id,
            "plan": "PRO",
            "status": "active",
            "postsGenerated": 0,
            "postsLimit": 100,
            "refundHistory": [],
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow()
        }

        await db.subscriptions.insert_one(subscription_data)

        try:
            # 20 concurrent increments of 1
            await asyncio.gather(
                *[deduct_quota(db, str(user_id), 1) for _ in range(20)],
                return_exceptions=False
            )

            # Final count should be exactly 20
            subscription = await db.subscriptions.find_one({"_id": subscription_data["_id"]})
            assert subscription["postsGenerated"] == 20, (
                f"Expected 20 after atomic increments, got {subscription['postsGenerated']}"
            )

        finally:
            await db.subscriptions.delete_one({"userId": user_id})

    @pytest.mark.asyncio
    async def test_conditional_update_prevents_overdraft(self, db):
        """
        Test: MongoDB conditional update ($lte check) prevents overdraft.

        This is the CRITICAL security feature preventing negative balances.
        The condition: postsGenerated <= (postsLimit - amount) must hold.
        """
        user_id = ObjectId()

        subscription_data = {
            "_id": ObjectId(),
            "userId": user_id,
            "plan": "STARTER",
            "status": "active",
            "postsGenerated": 9,  # 1 remaining (limit=10)
            "postsLimit": 10,
            "refundHistory": [],
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow()
        }

        await db.subscriptions.insert_one(subscription_data)

        try:
            # Try 3 concurrent deductions (only 1 should succeed)
            results = await asyncio.gather(
                deduct_quota(db, str(user_id), 1),
                deduct_quota(db, str(user_id), 1),
                deduct_quota(db, str(user_id), 1),
                return_exceptions=False
            )

            # Exactly 1 should succeed
            successful = sum(1 for r in results if r is True)
            assert successful == 1, f"Expected 1 success, got {successful}"

            # Final state should be at limit
            subscription = await db.subscriptions.find_one({"_id": subscription_data["_id"]})
            assert subscription["postsGenerated"] == 10

            # No further deductions should work
            result = await deduct_quota(db, str(user_id), 1)
            assert result is False, "Deduction should fail when at limit"

        finally:
            await db.subscriptions.delete_one({"userId": user_id})
