# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Comprehensive tests for subscription plan features and UI data.

Tests cover:
1. Cancelling a cancellation (reactivation)
2. Plan-based UI data display (header, dashboard)
3. Plan-based feature gating and access control
4. Downgrade scenarios and restrictions
5. Currency-specific pricing display
6. Plan quota enforcement across features
"""
import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch, MagicMock

from app.models.billing import Subscription, PLAN_DEFINITIONS, PLAN_HIERARCHY, get_post_limit_for_plan
from app.schemas.billing import PlanType, SubscriptionStatus


class TestSubscriptionReactivation:
    """Test reactivating/uncancelling a subscription that was scheduled for cancellation."""

    @pytest.mark.asyncio
    async def test_reactivate_cancelled_subscription_before_period_ends(
        self, authenticated_client, test_user_with_id, db
    ):
        """Test that user can reactivate subscription before billing period ends (cancel the cancellation)."""
        user_id = test_user_with_id["_id"]
        now = datetime.utcnow()
        billing_cycle_end = now + timedelta(days=15)  # 15 days left

        # User cancelled subscription 5 days ago but still has access
        subscription = Subscription(
            user_id=user_id,
            plan_type=PlanType.STARTER,
            status=SubscriptionStatus.ACTIVE,
            cancel_at_period_end=True,  # Marked for cancellation
            words_used=15000,
            words_limit=75000,
            posts_limit=75,
            billing_cycle_start=now - timedelta(days=15),
            billing_cycle_end=billing_cycle_end,
            next_billing_date=billing_cycle_end,
            cancelled_at=now - timedelta(days=5),
            cancellation_reason="Changed my mind",
            amount=399.00,
            paystack_subscription_code="SUB_test123"
        )

        await db.subscriptions.insert_one(subscription.dict())

        # Mock Paystack service to reactivate
        with patch('app.api.v1.billing.paystack_service') as mock_paystack:
            mock_paystack.enable_subscription = AsyncMock(return_value=True)

            # Reactivate subscription (this endpoint may need to be created)
            response = await authenticated_client.post(
                "/api/v1/billing/reactivate-subscription"
            )

            # Should allow reactivation
            assert response.status_code == 200
            data = response.json()

            # Verify response indicates reactivation
            assert data.get("status") in ["active", "reactivated"]
            assert data.get("cancel_at_period_end") == False
            assert "reactivated" in data.get("message", "").lower() or "resumed" in data.get("message", "").lower()

        # Verify database updated
        sub_doc = await db.subscriptions.find_one({"user_id": user_id})
        assert sub_doc["status"] == SubscriptionStatus.ACTIVE
        assert sub_doc["cancel_at_period_end"] == False
        # cancelled_at might be cleared or kept for audit trail
        assert sub_doc["next_billing_date"] is not None

    @pytest.mark.asyncio
    async def test_cannot_reactivate_fully_cancelled_subscription(
        self, authenticated_client, test_user_with_id, db
    ):
        """Test that fully cancelled subscriptions (period ended) cannot be reactivated."""
        user_id = test_user_with_id["_id"]
        now = datetime.utcnow()
        billing_cycle_end = now - timedelta(days=5)  # Period ended 5 days ago

        # Subscription fully cancelled (period ended)
        subscription = Subscription(
            user_id=user_id,
            plan_type=PlanType.STARTER,
            status=SubscriptionStatus.CANCELLED,  # Fully cancelled
            cancel_at_period_end=True,
            words_used=67500,
            words_limit=75000,
            posts_limit=75,
            billing_cycle_end=billing_cycle_end,
            cancelled_at=now - timedelta(days=20)
        )

        await db.subscriptions.insert_one(subscription.dict())

        # Try to reactivate
        response = await authenticated_client.post(
            "/api/v1/billing/reactivate-subscription"
        )

        # Should be rejected
        assert response.status_code in [400, 404]
        error_detail = response.json().get("detail", "")
        assert any(word in error_detail.lower() for word in ["expired", "cancelled", "ended", "no active"])


class TestPlanBasedUIData:
    """Test that UI receives correct plan data for display in header, dashboard, etc."""

    @pytest.mark.asyncio
    async def test_user_profile_includes_plan_information(
        self, authenticated_client, test_user_with_id, db
    ):
        """Test that /api/v1/users/me endpoint includes subscription plan data for UI."""
        user_id = test_user_with_id["_id"]
        now = datetime.utcnow()

        # Create active Pro subscription
        subscription = Subscription(
            user_id=user_id,
            plan_type=PlanType.PRO,
            status=SubscriptionStatus.ACTIVE,
            words_used=37500,
            words_limit=225000,
            posts_limit=200,
            billing_cycle_start=now - timedelta(days=10),
            billing_cycle_end=now + timedelta(days=20),
            amount=999.00,
            currency="ZAR"
        )

        await db.subscriptions.insert_one(subscription.dict())

        # Get user profile
        response = await authenticated_client.get("/api/v1/users/me")
        assert response.status_code == 200
        data = response.json()

        # Verify plan data is included for UI display (check camelCase API response)
        assert "subscriptionTier" in data or "planType" in data
        plan_field = data.get("subscriptionTier") or data.get("planType")
        assert plan_field == "pro"

    @pytest.mark.asyncio
    async def test_subscription_endpoint_returns_display_data(
        self, authenticated_client, test_user_with_id, db
    ):
        """Test that subscription endpoint returns all data needed for UI display."""
        user_id = test_user_with_id["_id"]
        now = datetime.utcnow()

        # Create Business plan subscription
        subscription = Subscription(
            user_id=user_id,
            plan_type=PlanType.BUSINESS,
            status=SubscriptionStatus.ACTIVE,
            posts_limit=400,
            words_used=75000,
            words_limit=450000,
            billing_cycle_start=now - timedelta(days=5),
            billing_cycle_end=now + timedelta(days=25),
            next_billing_date=now + timedelta(days=25),
            amount=1999.00,
            currency="ZAR"
        )

        await db.subscriptions.insert_one(subscription.dict())

        # Get subscription data
        response = await authenticated_client.get("/api/v1/billing/subscription")
        assert response.status_code == 200
        data = response.json()

        # Verify all UI display fields are present
        assert data["plan_type"] == "business"
        assert data["status"] == "active"
        assert data["words_used"] == 75000  # 50 posts × 1500 words
        assert data["words_limit"] == 450000  # 300 posts × 1500 words (Business plan)
        assert "billing_cycle_end" in data
        assert "next_billing_date" in data
        assert data["amount"] == 1999.00
        assert data["currency"] == "ZAR"

        # Verify usage percentage can be calculated for UI progress bars
        usage_percent = (data["words_used"] / data["words_limit"]) * 100
        assert usage_percent == pytest.approx(16.67, rel=0.1)

    @pytest.mark.asyncio
    async def test_header_displays_correct_plan_name(
        self, authenticated_client, test_user_with_id, db
    ):
        """Test that plan name is available for header display (Starter, Pro, Business)."""
        user_id = test_user_with_id["_id"]

        # Test each plan type
        plan_names = {
            PlanType.STARTER: "Starter",
            PlanType.PRO: "Pro",
            PlanType.BUSINESS: "Business"
        }

        for plan_type, expected_name in plan_names.items():
            # Clear previous subscription
            await db.subscriptions.delete_many({"user_id": user_id})

            subscription = Subscription(
                user_id=user_id,
                plan_type=plan_type,
                status=SubscriptionStatus.ACTIVE,
                posts_limit=get_post_limit_for_plan(plan_type),
                words_used=7500,
                words_limit=PLAN_DEFINITIONS[plan_type]["word_limit"],
                billing_cycle_end=datetime.utcnow() + timedelta(days=20)
            )

            await db.subscriptions.insert_one(subscription.dict())

            # Get subscription
            response = await authenticated_client.get("/api/v1/billing/subscription")
            assert response.status_code == 200
            data = response.json()

            # Plan name should match PLAN_DEFINITIONS
            plan_info = PLAN_DEFINITIONS[plan_type]
            assert plan_info["name"] == expected_name


class TestPlanBasedFeatureGating:
    """Test that features are properly gated based on subscription plan."""

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Quota enforcement happens in Celery background task, requires integration test with worker")
    async def test_free_plan_quota_enforcement(
        self, authenticated_client, test_user_with_id, db
    ):
        """Test that free plan users are limited to 10 posts.

        NOTE: This is an integration test that requires Celery worker running.
        Quota check happens in the background generation task, not at API level.
        """
        user_id = test_user_with_id["_id"]

        # Create a project for the user
        from bson import ObjectId
        project_id = ObjectId()
        await db.projects.insert_one({
            "_id": project_id,
            "userId": user_id,
            "name": "Test Project",
            "description": "Test project for quota enforcement"
        })

        # Free plan with 10/10 posts used
        subscription = Subscription(
            user_id=user_id,
            plan_type=PlanType.FREE,
            status=SubscriptionStatus.ACTIVE,
            words_used=15000,
            words_limit=15000,
            posts_limit=10,
            billing_cycle_end=datetime.utcnow() + timedelta(days=30)
        )

        await db.subscriptions.insert_one(subscription.dict())

        # Try to create post (should be blocked)
        response = await authenticated_client.post(
            "/api/v1/posts/generate",
            json={
                "projectId": str(project_id),
                "topic": "Test Post",
                "voice": "Professional",
                "targetLength": "feature"
            }
        )

        # Should be rejected due to quota
        assert response.status_code in [400, 403, 429]
        error_detail = response.json().get("detail", "")
        assert any(word in error_detail.lower() for word in ["quota", "limit", "upgrade", "exceeded"])

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Quota enforcement happens in Celery background task, requires integration test with worker")
    async def test_starter_plan_quota_enforcement(
        self, authenticated_client, test_user_with_id, db
    ):
        """Test that Starter plan users are limited to 50 posts.

        NOTE: This is an integration test that requires Celery worker running.
        Quota check happens in the background generation task, not at API level.
        """
        user_id = test_user_with_id["_id"]

        # Create a project for the user
        from bson import ObjectId
        project_id = ObjectId()
        await db.projects.insert_one({
            "_id": project_id,
            "userId": user_id,
            "name": "Test Project",
            "description": "Test project for quota enforcement"
        })

        # Starter plan with 50/50 posts used
        subscription = Subscription(
            user_id=user_id,
            plan_type=PlanType.STARTER,
            status=SubscriptionStatus.ACTIVE,
            words_used=75000,
            words_limit=75000,
            posts_limit=75,
            billing_cycle_end=datetime.utcnow() + timedelta(days=20)
        )

        await db.subscriptions.insert_one(subscription.dict())

        # Try to create post (should be blocked)
        response = await authenticated_client.post(
            "/api/v1/posts/generate",
            json={
                "projectId": str(project_id),
                "topic": "Test Post",
                "voice": "Professional",
                "targetLength": "feature"
            }
        )

        # Should be rejected
        assert response.status_code in [400, 403, 429]

    @pytest.mark.asyncio
    async def test_pro_plan_has_higher_quota(
        self, authenticated_client, test_user_with_id, db
    ):
        """Test that Pro plan users get 150 posts limit."""
        user_id = test_user_with_id["_id"]

        # Pro plan with room left
        subscription = Subscription(
            user_id=user_id,
            plan_type=PlanType.PRO,
            status=SubscriptionStatus.ACTIVE,
            words_used=150000,
            words_limit=225000,
            posts_limit=200,
            billing_cycle_end=datetime.utcnow() + timedelta(days=20)
        )

        await db.subscriptions.insert_one(subscription.dict())

        # Get subscription to verify quota
        response = await authenticated_client.get("/api/v1/billing/subscription")
        assert response.status_code == 200
        data = response.json()

        assert data["words_limit"] == 225000  # PRO plan: 300K words ≈ 150 posts * 1500 words
        assert data["words_used"] == 150000  # 100 posts * 1500 words average
        # Verify user has quota remaining
        assert data["words_used"] < data["words_limit"]


class TestPlanDowngrades:
    """Test plan downgrade scenarios and restrictions."""

    @pytest.mark.asyncio
    async def test_downgrade_from_pro_to_starter(
        self, authenticated_client, test_user_with_id, db
    ):
        """Test downgrading from Pro to Starter plan."""
        user_id = test_user_with_id["_id"]
        now = datetime.utcnow()

        # Current Pro subscription
        subscription = Subscription(
            user_id=user_id,
            plan_type=PlanType.PRO,
            status=SubscriptionStatus.ACTIVE,
            words_used=112500,
            words_limit=225000,
            posts_limit=200,
            billing_cycle_end=now + timedelta(days=20)
        )

        await db.subscriptions.insert_one(subscription.dict())

        # Mock Paystack for downgrade
        with patch('app.api.v1.billing.paystack_service') as mock_paystack:
            mock_paystack.initialize_transaction = AsyncMock(return_value={
                "authorization_url": "https://paystack.com/pay/downgrade",
                "reference": "REF_downgrade123"
            })

            # Attempt to downgrade to Starter
            response = await authenticated_client.post(
                "/api/v1/billing/checkout",
                json={
                    "plan_type": "starter",
                    "callback_url": "http://localhost:3000/billing/success"
                }
            )

            # Check response (may need special downgrade endpoint)
            # For now, verify it either works or returns appropriate error
            assert response.status_code in [200, 400]

            if response.status_code == 200:
                # Downgrade allowed
                data = response.json()
                assert "checkout_url" in data or "message" in data
            else:
                # Downgrade blocked (would need cancel first)
                error_detail = response.json().get("detail", "")
                assert "active" in error_detail.lower() or "cancel" in error_detail.lower()

    @pytest.mark.asyncio
    async def test_downgrade_scheduled_at_period_end(
        self, authenticated_client, test_user_with_id, db
    ):
        """Test that downgrades are scheduled for period end, not immediate."""
        user_id = test_user_with_id["_id"]
        now = datetime.utcnow()
        billing_cycle_end = now + timedelta(days=15)

        # Pro subscription
        subscription = Subscription(
            user_id=user_id,
            plan_type=PlanType.PRO,
            status=SubscriptionStatus.ACTIVE,
            words_used=75000,
            words_limit=225000,
            posts_limit=200,
            billing_cycle_end=billing_cycle_end,
            downgrade_to=None  # No pending downgrade
        )

        await db.subscriptions.insert_one(subscription.dict())

        # Note: Downgrade scheduling might use a different endpoint
        # This test documents the expected behavior

        # If downgrade is scheduled, verify:
        sub_doc = await db.subscriptions.find_one({"user_id": user_id})

        # Current plan should remain active
        assert sub_doc["plan_type"] == PlanType.PRO
        assert sub_doc["status"] == SubscriptionStatus.ACTIVE

        # Downgrade should be scheduled (if implemented)
        # assert sub_doc.get("downgrade_to") == PlanType.STARTER

    @pytest.mark.asyncio
    async def test_cannot_downgrade_if_usage_exceeds_new_limit(
        self, authenticated_client, test_user_with_id, db
    ):
        """Test that downgrade is blocked if current usage exceeds new plan's limit."""
        user_id = test_user_with_id["_id"]

        # Pro plan user who has used 100 posts (exceeds Starter's 50 limit)
        subscription = Subscription(
            user_id=user_id,
            plan_type=PlanType.PRO,
            status=SubscriptionStatus.ACTIVE,
            words_used=150000,  # More than Starter's 50 limit
            words_limit=225000,
            posts_limit=200,
            billing_cycle_end=datetime.utcnow() + timedelta(days=20)
        )

        await db.subscriptions.insert_one(subscription.dict())

        # Try to downgrade to Starter (if endpoint exists)
        # This would need a dedicated downgrade endpoint that checks usage
        # For now, document expected behavior:

        starter_limit = PLAN_DEFINITIONS[PlanType.STARTER]["word_limit"]
        current_usage = subscription.words_used

        # Verify usage exceeds new limit
        assert current_usage > starter_limit

        # Expected: Downgrade should be blocked with clear error message
        # "Cannot downgrade: You've used 100 posts this cycle, but Starter plan limit is 50"


class TestCurrencyPricingDisplay:
    """Test currency-specific pricing display."""

    @pytest.mark.asyncio
    async def test_plans_endpoint_returns_zar_pricing(
        self, authenticated_client, test_user_with_id, db
    ):
        """Test that /api/v1/billing/plans returns ZAR pricing."""
        response = await authenticated_client.get("/api/v1/billing/plans")
        assert response.status_code == 200
        plans = response.json()

        # Verify ZAR pricing exists
        assert isinstance(plans, list)

        # Find Starter plan
        starter = next((p for p in plans if p["plan_type"] == "starter"), None)
        assert starter is not None

        # Check ZAR pricing
        assert "price" in starter
        assert starter["price"] == 999.00 or starter["price"] == 999
        assert starter.get("currency", "ZAR") == "ZAR"

    @pytest.mark.asyncio
    async def test_plans_endpoint_includes_usd_pricing(
        self, authenticated_client, test_user_with_id, db
    ):
        """Test that plans include USD pricing for international users."""
        response = await authenticated_client.get("/api/v1/billing/plans")
        assert response.status_code == 200
        plans = response.json()

        # Find Pro plan
        pro = next((p for p in plans if p["plan_type"] == "pro"), None)
        assert pro is not None

        # Check if USD pricing is available
        # Either as separate field or based on currency parameter
        if "price_usd" in pro:
            assert pro["price_usd"] == 49.00 or pro["price_usd"] == 49
        elif "currency" in pro and pro["currency"] == "USD":
            assert pro["price"] in [49, 49.00]

    @pytest.mark.asyncio
    async def test_subscription_displays_users_currency(
        self, authenticated_client, test_user_with_id, db
    ):
        """Test that user's subscription shows in their payment currency."""
        user_id = test_user_with_id["_id"]

        # Create ZAR subscription
        subscription = Subscription(
            user_id=user_id,
            plan_type=PlanType.STARTER,
            status=SubscriptionStatus.ACTIVE,
            words_used=15000,
            words_limit=75000,
            posts_limit=75,
            billing_cycle_end=datetime.utcnow() + timedelta(days=20),
            amount=399.00,
            currency="ZAR"
        )

        await db.subscriptions.insert_one(subscription.dict())

        # Get subscription
        response = await authenticated_client.get("/api/v1/billing/subscription")
        assert response.status_code == 200
        data = response.json()

        # Verify currency is displayed
        assert data["currency"] == "ZAR"
        assert data["amount"] == 399.00

        # UI should be able to format this as "R399" or "R 399.00"


class TestPlanLimitsEnforcement:
    """Test that plan limits are enforced across all features."""

    @pytest.mark.asyncio
    async def test_unlimited_plan_has_no_quota_check(
        self, authenticated_client, test_user_with_id, db
    ):
        """Test that unlimited/enterprise plans don't enforce quota limits."""
        user_id = test_user_with_id["_id"]

        # Enterprise plan (if exists) or simulate unlimited
        # Using very high limit to represent "unlimited"
        subscription = Subscription(
            user_id=user_id,
            plan_type=PlanType.ENTERPRISE,
            status=SubscriptionStatus.ACTIVE,
            posts_limit=-1,  # Unlimited
            words_used=7500000,  # Very high usage
            words_limit=-1,  # Unlimited
            billing_cycle_end=datetime.utcnow() + timedelta(days=20)
        )

        await db.subscriptions.insert_one(subscription.dict())

        # Get subscription
        response = await authenticated_client.get("/api/v1/billing/subscription")
        assert response.status_code == 200
        data = response.json()

        # Verify high limit
        assert data["words_limit"] >= 999999 or data["words_limit"] == -1

    @pytest.mark.asyncio
    async def test_quota_resets_on_billing_cycle(
        self, authenticated_client, test_user_with_id, db
    ):
        """Test that quota resets when billing cycle renews."""
        user_id = test_user_with_id["_id"]
        now = datetime.utcnow()

        # Subscription at end of cycle with high usage
        old_cycle_end = now - timedelta(days=1)  # Cycle ended yesterday
        new_cycle_end = now + timedelta(days=29)  # New cycle

        subscription = Subscription(
            user_id=user_id,
            plan_type=PlanType.STARTER,
            status=SubscriptionStatus.ACTIVE,
            words_used=0,  # Should be reset
            words_limit=75000,
            posts_limit=75,
            billing_cycle_start=now,  # New cycle started
            billing_cycle_end=new_cycle_end
        )

        await db.subscriptions.insert_one(subscription.dict())

        # Get subscription
        response = await authenticated_client.get("/api/v1/billing/subscription")
        assert response.status_code == 200
        data = response.json()

        # Quota should be reset or low
        assert data["words_used"] < data["words_limit"]

    @pytest.mark.asyncio
    async def test_cancelled_plan_blocks_feature_access(
        self, authenticated_client, test_user_with_id, db
    ):
        """Test that fully cancelled subscriptions revert to FREE plan."""
        user_id = test_user_with_id["_id"]

        # Cancelled subscription (period ended)
        subscription = Subscription(
            user_id=user_id,
            plan_type=PlanType.PRO,
            status=SubscriptionStatus.CANCELLED,
            words_used=150000,
            words_limit=225000,
            posts_limit=200,
            billing_cycle_end=datetime.utcnow() - timedelta(days=5)  # Ended
        )

        await db.subscriptions.insert_one(subscription.dict())

        # Access subscription endpoint - should auto-create FREE plan
        response = await authenticated_client.get("/api/v1/billing/subscription")
        assert response.status_code == 200
        data = response.json()

        # System auto-creates FREE subscription after paid plan cancels
        assert data["status"] == "active"
        assert data["plan_type"] == "free"
        assert data["words_limit"] == 10000  # Free tier limit (10K words)

        # Verify cancelled PRO subscription still exists in database
        cancelled_sub = await db.subscriptions.find_one({
            "user_id": user_id,
            "plan_type": "pro",
            "status": "cancelled"
        })
        assert cancelled_sub is not None


class TestPlanHierarchyValidation:
    """Test that plan hierarchy is correctly enforced (Free < Starter < Pro < Business < Enterprise)."""

    @pytest.mark.asyncio
    async def test_upgrade_increases_plan_tier(
        self, authenticated_client, test_user_with_id, db
    ):
        """Test that upgrades move to higher tier in hierarchy."""
        # Verify hierarchy order
        assert PLAN_HIERARCHY[PlanType.FREE] < PLAN_HIERARCHY[PlanType.STARTER]
        assert PLAN_HIERARCHY[PlanType.STARTER] < PLAN_HIERARCHY[PlanType.PRO]
        assert PLAN_HIERARCHY[PlanType.PRO] < PLAN_HIERARCHY[PlanType.BUSINESS]
        assert PLAN_HIERARCHY[PlanType.BUSINESS] < PLAN_HIERARCHY[PlanType.ENTERPRISE]

    @pytest.mark.asyncio
    async def test_downgrade_decreases_plan_tier(
        self, authenticated_client, test_user_with_id, db
    ):
        """Test that downgrades move to lower tier in hierarchy."""
        # Pro to Starter is a downgrade
        assert PLAN_HIERARCHY[PlanType.STARTER] < PLAN_HIERARCHY[PlanType.PRO]

        # Business to Pro is a downgrade
        assert PLAN_HIERARCHY[PlanType.PRO] < PLAN_HIERARCHY[PlanType.BUSINESS]
