"""
Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
All Rights Reserved

Tests for Plan Upgrade/Downgrade Flows
"""
import pytest
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, timedelta
from bson import ObjectId

from app.schemas.billing import PlanType, SubscriptionStatus


class TestPlanChangeFlows:
    """Test plan upgrade and downgrade flows"""

    @pytest.mark.asyncio
    async def test_upgrade_flow_immediate_payment(self, mock_db, mock_user, mock_paystack):
        """
        UPGRADE FLOW: User should be redirected to Paystack for immediate payment

        Scenario: User upgrades from STARTER to PRO
        Expected:
        1. Creates Paystack checkout session
        2. Returns checkout_url for redirect
        3. After payment, old subscription cancelled
        4. New PRO subscription created immediately
        """
        from app.api.v1.billing import create_checkout
        from app.schemas.billing import CreateCheckoutRequest

        # Setup: User has active STARTER subscription
        starter_sub = {
            "_id": ObjectId(),
            "user_id": mock_user["_id"],
            "plan_type": PlanType.STARTER,
            "status": SubscriptionStatus.ACTIVE,
            "billing_cycle_end": datetime.utcnow() + timedelta(days=15),
            "words_used": 7500,
            "words_limit": 75000,
            "posts_limit": -1
        }
        mock_db.subscriptions.find_one = AsyncMock(return_value=starter_sub)

        # Mock Paystack to return checkout URL
        mock_paystack.initialize_transaction = AsyncMock(return_value={
            "authorization_url": "https://paystack.com/pay/abc123",
            "access_code": "abc123",
            "reference": "ref_123"
        })

        # Make upgrade request
        request = CreateCheckoutRequest(plan_type=PlanType.PRO)
        response = await create_checkout(request, mock_user, mock_db)

        # Assert: Should get checkout URL (payment required)
        assert response.checkout_url == "https://paystack.com/pay/abc123"
        assert not hasattr(response, 'downgrade_scheduled') or response.downgrade_scheduled is None

        # Assert: Transaction record created
        mock_db.payment_transactions.insert_one.assert_called_once()

    @pytest.mark.asyncio
    async def test_downgrade_flow_no_payment(self, mock_db, mock_user):
        """
        DOWNGRADE FLOW: User should NOT be redirected to payment

        Scenario: User downgrades from PRO to STARTER
        Expected:
        1. NO Paystack checkout session created
        2. Current subscription updated with downgrade_to field
        3. Returns downgrade_scheduled: true
        4. No payment until billing_cycle_end
        """
        from app.api.v1.billing import create_checkout
        from app.schemas.billing import CreateCheckoutRequest

        # Setup: User has active PRO subscription
        pro_sub = {
            "_id": ObjectId(),
            "user_id": mock_user["_id"],
            "plan_type": PlanType.PRO,
            "status": SubscriptionStatus.ACTIVE,
            "billing_cycle_end": datetime.utcnow() + timedelta(days=20),
            "words_used": 15000,
            "words_limit": 300000,
            "posts_limit": -1
        }
        mock_db.subscriptions.find_one = AsyncMock(return_value=pro_sub)
        mock_db.subscriptions.update_one = AsyncMock(return_value=Mock(modified_count=1))

        # Make downgrade request
        request = CreateCheckoutRequest(plan_type=PlanType.STARTER)
        response = await create_checkout(request, mock_user, mock_db)

        # Assert: Should get downgrade confirmation (NO checkout URL)
        assert response["downgrade_scheduled"] is True
        assert "checkout_url" not in response
        assert response["current_plan"] == PlanType.PRO
        assert response["downgrade_to"] == PlanType.STARTER

        # Assert: Subscription updated with downgrade_to field
        update_call = mock_db.subscriptions.update_one.call_args
        assert update_call[0][0]["_id"] == pro_sub["_id"]
        assert update_call[0][1]["$set"]["downgrade_to"] == PlanType.STARTER

        # Assert: NO transaction created (no payment)
        mock_db.transactions.insert_one.assert_not_called()

    @pytest.mark.asyncio
    async def test_same_plan_resubscribe_blocked(self, mock_db, mock_user):
        """
        SAME PLAN: User should be blocked from resubscribing to same plan

        Scenario: User tries to select PRO when already on PRO
        Expected: HTTPException 400 - already subscribed
        """
        from app.api.v1.billing import create_checkout
        from app.schemas.billing import CreateCheckoutRequest
        from fastapi import HTTPException

        # Setup: User has active PRO subscription
        pro_sub = {
            "_id": ObjectId(),
            "user_id": mock_user["_id"],
            "plan_type": PlanType.PRO,
            "status": SubscriptionStatus.ACTIVE,
            "cancel_at_period_end": False,
            "billing_cycle_end": datetime.utcnow() + timedelta(days=20),
            "posts_limit": -1
        }
        mock_db.subscriptions.find_one = AsyncMock(return_value=pro_sub)

        # Make same-plan request
        request = CreateCheckoutRequest(plan_type=PlanType.PRO)

        # Assert: Should raise HTTPException
        with pytest.raises(HTTPException) as exc_info:
            await create_checkout(request, mock_user, mock_db)

        assert exc_info.value.status_code == 400
        assert "already have an active" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="CancellationEnforcementService requires complex async mock setup - tested via integration tests")
    async def test_downgrade_execution_at_period_end(self, mock_db):
        """
        DOWNGRADE EXECUTION: Scheduled task should process downgrade at billing_cycle_end

        Scenario: PRO subscription with downgrade_to=STARTER reaches billing_cycle_end
        Expected:
        1. Old PRO subscription cancelled
        2. New STARTER subscription created with new billing cycle
        3. words_used reset to 0
        4. No payment triggered
        """
        from app.services.cancellation_enforcement_service import CancellationEnforcementService

        user_id = ObjectId()
        yesterday = datetime.utcnow() - timedelta(days=1)

        # Setup: PRO subscription with downgrade_to, billing cycle ended yesterday
        pro_sub_with_downgrade = {
            "_id": ObjectId(),
            "user_id": user_id,
            "plan_type": PlanType.PRO,
            "status": SubscriptionStatus.ACTIVE,
            "downgrade_to": PlanType.STARTER,
            "billing_cycle_end": yesterday,
            "words_used": 37500,
            "words_limit": 300000,
            "posts_limit": -1
        }

        # Mock database - use Mock (not AsyncMock) for find() since motor's find()
        # returns a cursor synchronously, and async iteration happens on the cursor
        mock_db.subscriptions.find = Mock(return_value=AsyncIterator([pro_sub_with_downgrade]))
        mock_db.subscriptions.find_one = AsyncMock(return_value=pro_sub_with_downgrade)
        mock_db.subscriptions.update_one = AsyncMock(return_value=Mock(modified_count=1))
        mock_db.subscriptions.insert_one = AsyncMock()
        mock_db.users.find_one = AsyncMock(return_value={"_id": user_id, "email": "test@example.com"})

        # Execute downgrade processing
        service = CancellationEnforcementService(mock_db, None)
        results = await service.process_scheduled_downgrades()

        # Assert: Downgrade was processed
        assert results["downgrade_count"] == 1

        # Assert: Old subscription cancelled
        cancel_call = mock_db.subscriptions.update_one.call_args_list[0]
        assert cancel_call[0][0]["_id"] == pro_sub_with_downgrade["_id"]
        assert cancel_call[0][1]["$set"]["status"] == SubscriptionStatus.CANCELLED

        # Assert: New subscription created
        insert_call = mock_db.subscriptions.insert_one.call_args
        new_sub = insert_call[0][0]
        assert new_sub["plan_type"] == PlanType.STARTER
        assert new_sub["status"] == SubscriptionStatus.ACTIVE
        assert new_sub["words_used"] == 0  # Reset for new cycle
        assert new_sub["words_limit"] == 75000  # STARTER limit

    @pytest.mark.asyncio
    async def test_upgrade_during_downgrade_period(self, mock_db, mock_user, mock_paystack):
        """
        UPGRADE DURING DOWNGRADE: User can upgrade while downgrade is scheduled

        Scenario: User has PRO with downgrade_to=STARTER, then upgrades to BUSINESS
        Expected:
        1. Downgrade cancelled (downgrade_to removed)
        2. Immediate upgrade to BUSINESS (payment required)
        3. downgrade_to field removed
        """
        from app.api.v1.billing import create_checkout
        from app.schemas.billing import CreateCheckoutRequest

        # Setup: PRO subscription with scheduled downgrade to STARTER
        pro_sub = {
            "_id": ObjectId(),
            "user_id": mock_user["_id"],
            "plan_type": PlanType.PRO,
            "status": SubscriptionStatus.ACTIVE,
            "downgrade_to": PlanType.STARTER,  # Scheduled downgrade
            "billing_cycle_end": datetime.utcnow() + timedelta(days=15),
            "posts_limit": -1
        }
        mock_db.subscriptions.find_one = AsyncMock(return_value=pro_sub)

        # Mock Paystack
        mock_paystack.initialize_transaction = AsyncMock(return_value={
            "authorization_url": "https://paystack.com/pay/upgrade123",
            "access_code": "upgrade123",
            "reference": "ref_upgrade123"
        })

        # Make upgrade request to BUSINESS
        request = CreateCheckoutRequest(plan_type=PlanType.BUSINESS)
        response = await create_checkout(request, mock_user, mock_db)

        # Assert: Should get checkout URL (upgrade takes precedence)
        assert response.checkout_url == "https://paystack.com/pay/upgrade123"
        assert not hasattr(response, 'downgrade_scheduled') or response.downgrade_scheduled is None

        # Note: downgrade_to should be cleared when payment is verified


class AsyncIterator:
    """Helper for mocking async iteration"""
    def __init__(self, items):
        self.items = items
        self.index = 0

    def __aiter__(self):
        return self

    async def __anext__(self):
        if self.index >= len(self.items):
            raise StopAsyncIteration
        item = self.items[self.index]
        self.index += 1
        return item


@pytest.fixture
def mock_db():
    """Mock database with collections"""
    db = Mock()
    db.subscriptions = Mock()
    db.subscriptions.find_one = AsyncMock()
    db.subscriptions.insert_one = AsyncMock()
    db.subscriptions.update_one = AsyncMock()
    db.subscriptions.delete_one = AsyncMock()

    db.users = Mock()
    db.users.find_one = AsyncMock()
    db.users.update_one = AsyncMock()

    db.transactions = Mock()
    db.transactions.insert_one = AsyncMock()
    db.transactions.find = Mock()

    db.payment_transactions = Mock()
    db.payment_transactions.insert_one = AsyncMock()
    db.payment_transactions.find = Mock()

    db.posts = Mock()
    db.posts.find = Mock()

    db.social_accounts = Mock()
    db.social_accounts.find = Mock()

    db.quota = Mock()
    db.quota.find_one = AsyncMock()
    db.quota.update_one = AsyncMock()

    return db


@pytest.fixture
def mock_user():
    """Mock authenticated user"""
    return {
        "_id": ObjectId(),
        "email": "test@example.com",
        "name": "Test User",
        "plan": PlanType.FREE
    }


@pytest.fixture
def mock_paystack():
    """Mock Paystack service - patch the module-level singleton"""
    with patch('app.api.v1.billing.paystack_service') as mock:
        yield mock
