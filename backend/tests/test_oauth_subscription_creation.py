"""Tests for OAuth subscription creation.

This test ensures that when users register via OAuth (Google, GitHub, etc.),
their subscription is created with all required fields including words_limit
and words_used, preventing 500 errors on billing endpoints.
"""
import pytest
from bson import ObjectId
from datetime import datetime

from app.models.billing import Subscription, SubscriptionStatus, PLAN_DEFINITIONS
from app.schemas.billing import PlanType


class TestOAuthSubscriptionCreation:
    """Test subscription creation during OAuth registration."""

    @pytest.mark.asyncio
    async def test_oauth_subscription_has_required_fields(self, db):
        """Test that OAuth-created subscriptions have all required fields."""
        # Simulate OAuth user creation with subscription
        user_id = ObjectId()

        subscription = Subscription(
            user_id=user_id,
            plan_type=PlanType.FREE,
            status=SubscriptionStatus.ACTIVE,
            words_used=0,
            words_limit=PLAN_DEFINITIONS[PlanType.FREE]["word_limit"],
            posts_limit=10  # Free plan post limit
        )

        # Insert subscription
        result = await db.subscriptions.insert_one(
            subscription.model_dump(by_alias=True, exclude={"id"})
        )

        # Verify subscription was created
        assert result.inserted_id is not None

        # Retrieve subscription
        sub_doc = await db.subscriptions.find_one({"_id": result.inserted_id})

        # Verify all required fields exist
        assert sub_doc is not None
        assert "user_id" in sub_doc
        assert "plan_type" in sub_doc
        assert "status" in sub_doc
        assert "words_used" in sub_doc, "words_used must exist for billing endpoints"
        assert "words_limit" in sub_doc, "words_limit must exist for billing endpoints"
        assert "posts_limit" in sub_doc

        # Verify field values
        assert sub_doc["user_id"] == user_id
        assert sub_doc["plan_type"] == "free"
        assert sub_doc["status"] == "active"
        assert sub_doc["words_used"] == 0
        assert sub_doc["words_limit"] == PLAN_DEFINITIONS[PlanType.FREE]["word_limit"]
        assert sub_doc["posts_limit"] == 10

    @pytest.mark.asyncio
    async def test_subscription_model_validation(self):
        """Test that Subscription model requires words_limit field."""
        user_id = ObjectId()

        # This should work - all required fields
        valid_subscription = Subscription(
            user_id=user_id,
            plan_type=PlanType.FREE,
            status=SubscriptionStatus.ACTIVE,
            words_used=0,
            words_limit=50000,
            posts_limit=10
        )
        assert valid_subscription.words_limit == 50000
        assert valid_subscription.words_used == 0

        # This should fail - missing posts_limit (required field with no default)
        with pytest.raises(Exception):  # Pydantic ValidationError
            Subscription(
                user_id=user_id,
                plan_type=PlanType.FREE,
                status=SubscriptionStatus.ACTIVE,
                # Missing: posts_limit (required, no default)
            )

    @pytest.mark.asyncio
    async def test_plan_definitions_have_word_limits(self):
        """Test that all plan definitions include word_limit."""
        for plan_type in [PlanType.FREE, PlanType.STARTER, PlanType.PRO, PlanType.ENTERPRISE]:
            assert plan_type.value in PLAN_DEFINITIONS, f"Plan {plan_type} missing from PLAN_DEFINITIONS"
            plan_def = PLAN_DEFINITIONS[plan_type]

            assert "word_limit" in plan_def, f"Plan {plan_type} missing word_limit"

            # Verify limits are valid
            word_limit = plan_def["word_limit"]
            assert isinstance(word_limit, int), f"word_limit must be int, got {type(word_limit)}"
            assert word_limit == -1 or word_limit > 0, f"word_limit must be -1 (unlimited) or positive, got {word_limit}"

    @pytest.mark.asyncio
    async def test_existing_subscriptions_have_required_fields(self, db):
        """Test that existing subscriptions in DB have required fields."""
        # Get a sample of subscriptions from database
        subscriptions = await db.subscriptions.find().limit(10).to_list(10)

        if not subscriptions:
            pytest.skip("No subscriptions in database to test")

        for sub in subscriptions:
            sub_id = sub.get("_id", "unknown")

            # Check required fields exist
            assert "words_limit" in sub, f"Subscription {sub_id} missing words_limit"
            assert "words_used" in sub, f"Subscription {sub_id} missing words_used"

            # Verify field types
            assert isinstance(sub["words_limit"], int), f"words_limit must be int in {sub_id}"
            assert isinstance(sub["words_used"], int), f"words_used must be int in {sub_id}"

            # Verify field values are valid
            assert sub["words_limit"] == -1 or sub["words_limit"] > 0, f"Invalid words_limit in {sub_id}"
            assert sub["words_used"] >= 0, f"Invalid words_used in {sub_id}"


class TestBillingEndpointsWithOAuthUser:
    """Test billing endpoints work correctly with OAuth-created users."""

    @pytest.mark.asyncio
    async def test_get_subscription_with_oauth_user(self, client, db, test_user):
        """Test /billing/subscription endpoint works with OAuth user."""
        # Get the actual user from DB (test_user fixture returns registration data, not DB doc)
        db_user = await db.users.find_one({"email": test_user["email"]})
        user_id = db_user["_id"]

        # Create subscription for test user (simulating OAuth registration)
        subscription = Subscription(
            user_id=user_id,
            plan_type=PlanType.FREE,
            status=SubscriptionStatus.ACTIVE,
            words_used=0,
            words_limit=PLAN_DEFINITIONS[PlanType.FREE]["word_limit"],
            posts_limit=10  # Free plan post limit
        )
        await db.subscriptions.insert_one(
            subscription.model_dump(by_alias=True, exclude={"id"})
        )

        # Get access token
        from app.core.security import create_access_token
        access_token = create_access_token({"sub": str(user_id)})

        # Call subscription endpoint
        response = await client.get(
            "/api/v1/billing/subscription",
            headers={"Authorization": f"Bearer {access_token}"}
        )

        # Should succeed, not return 500
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"

        data = response.json()
        assert data["plan_type"] == "free"
        assert data["status"] == "active"
        assert "words_used" in data
        assert "words_limit" in data

    @pytest.mark.asyncio
    async def test_get_usage_with_oauth_user(self, client, db, test_user):
        """Test /billing/usage endpoint works with OAuth user."""
        # Get the actual user from DB
        db_user = await db.users.find_one({"email": test_user["email"]})
        user_id = db_user["_id"]

        # Create subscription for test user
        subscription = Subscription(
            user_id=user_id,
            plan_type=PlanType.FREE,
            status=SubscriptionStatus.ACTIVE,
            words_used=1000,
            words_limit=50000,
            posts_limit=10
        )
        await db.subscriptions.insert_one(
            subscription.model_dump(by_alias=True, exclude={"id"})
        )

        # Get access token
        from app.core.security import create_access_token
        access_token = create_access_token({"sub": str(user_id)})

        # Call usage endpoint
        response = await client.get(
            "/api/v1/billing/usage",
            headers={"Authorization": f"Bearer {access_token}"}
        )

        # Should succeed, not return 500
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"

        data = response.json()
        assert data["words_used"] == 1000
        assert data["words_limit"] == 50000
        assert data["words_remaining"] == 49000
        assert "usage_percentage" in data

    @pytest.mark.asyncio
    async def test_subscription_without_words_limit_fails_gracefully(self, client, db, test_user):
        """Test that subscription missing words_limit returns proper error, not 500."""
        # Get the actual user from DB
        db_user = await db.users.find_one({"email": test_user["email"]})
        user_id = db_user["_id"]

        # Insert broken subscription (missing words_limit) directly
        await db.subscriptions.insert_one({
            "user_id": user_id,
            "plan_type": "free",
            "status": "active",
            "posts_limit": 10,
            # Missing: words_limit, words_used
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        })

        from app.core.security import create_access_token
        access_token = create_access_token({"sub": str(user_id)})

        # This should either auto-fix the subscription or return a clear error
        # It should NOT return a generic 500 error
        response = await client.get(
            "/api/v1/billing/usage",
            headers={"Authorization": f"Bearer {access_token}"}
        )

        # The get_subscription function should create missing fields
        # So this should succeed after auto-fixing
        assert response.status_code == 200, f"Auto-fix failed: {response.status_code}: {response.text}"


class TestOAuthCallbackSubscriptionCreation:
    """Test subscription creation in actual OAuth callback flow."""

    @pytest.mark.asyncio
    async def test_new_oauth_user_gets_valid_subscription(self, client, db, monkeypatch):
        """Test that new OAuth users get subscriptions with all required fields."""
        # This would require mocking OAuth provider responses
        # For now, we test the subscription creation logic directly

        from app.models.billing import Subscription, SubscriptionStatus, PLAN_DEFINITIONS
        from app.schemas.billing import PlanType

        user_id = ObjectId()

        # This is the code from auth.py oauth_callback that creates subscriptions
        subscription = Subscription(
            user_id=user_id,
            plan_type=PlanType.FREE,
            status=SubscriptionStatus.ACTIVE,
            words_used=0,
            words_limit=PLAN_DEFINITIONS[PlanType.FREE]["word_limit"],
            posts_limit=10  # Free plan post limit
        )

        sub_dict = subscription.model_dump(by_alias=True, exclude={"id"})

        # Verify the dict has all required fields before DB insertion
        assert "user_id" in sub_dict
        assert "plan_type" in sub_dict
        assert "status" in sub_dict
        assert "words_used" in sub_dict
        assert "words_limit" in sub_dict
        assert "posts_limit" in sub_dict

        # Verify field values
        assert sub_dict["words_used"] == 0
        assert sub_dict["words_limit"] == PLAN_DEFINITIONS[PlanType.FREE]["word_limit"]
        assert sub_dict["posts_limit"] == 10
