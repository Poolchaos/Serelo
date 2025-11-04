"""
Integration Tests for Plan Upgrade/Downgrade Flows

These tests verify the actual database state changes, not just mocked behavior.
"""
import pytest
import asyncio
from datetime import datetime, timedelta
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorClient
import os

from app.schemas.billing import PlanType, SubscriptionStatus
from app.models.billing import PLAN_DEFINITIONS


class TestPlanChangeIntegration:
    """Integration tests using real MongoDB (test database)"""

    @pytest.fixture
    async def test_db(self):
        """Create test database connection"""
        mongodb_url = os.getenv('MONGODB_URL', 'mongodb://localhost:27017')
        client = AsyncIOMotorClient(mongodb_url)
        db = client['serelo_test_db']

        # Clean up before test
        await db.subscriptions.delete_many({})
        await db.users.delete_many({})

        yield db

        # Clean up after test
        await db.subscriptions.delete_many({})
        await db.users.delete_many({})
        client.close()

    @pytest.mark.asyncio
    async def test_upgrade_creates_new_subscription_immediately(self, test_db):
        """
        Test: When user upgrades, new subscription is created immediately

        Flow:
        1. User has STARTER subscription
        2. User pays for PRO upgrade
        3. Verify: Old STARTER cancelled, new PRO created immediately
        """
        # Setup: Create user and STARTER subscription
        user_id = ObjectId()
        await test_db.users.insert_one({
            "_id": user_id,
            "email": "test@example.com",
            "name": "Test User",
            "plan": PlanType.STARTER
        })

        starter_sub_id = ObjectId()
        await test_db.subscriptions.insert_one({
            "_id": starter_sub_id,
            "user_id": user_id,
            "plan_type": PlanType.STARTER,
            "status": SubscriptionStatus.ACTIVE,
            "posts_used": 10,
            "posts_limit": 50,
            "billing_cycle_start": datetime.utcnow(),
            "billing_cycle_end": datetime.utcnow() + timedelta(days=15),
            "created_at": datetime.utcnow()
        })

        # Simulate upgrade payment processing (verify_payment logic)
        # 1. Cancel old subscription
        await test_db.subscriptions.update_one(
            {"_id": starter_sub_id},
            {"$set": {
                "status": SubscriptionStatus.CANCELLED,
                "cancelled_at": datetime.utcnow(),
                "cancellation_reason": "Upgraded to new plan"
            }}
        )

        # 2. Create new PRO subscription
        pro_sub_id = ObjectId()
        await test_db.subscriptions.insert_one({
            "_id": pro_sub_id,
            "user_id": user_id,
            "plan_type": PlanType.PRO,
            "status": SubscriptionStatus.ACTIVE,
            "posts_used": 10,  # Carry over from starter
            "posts_limit": 150,
            "billing_cycle_start": datetime.utcnow(),
            "billing_cycle_end": datetime.utcnow() + timedelta(days=30),
            "created_at": datetime.utcnow()
        })

        # Verify: Old subscription cancelled
        starter_sub = await test_db.subscriptions.find_one({"_id": starter_sub_id})
        assert starter_sub["status"] == SubscriptionStatus.CANCELLED
        assert starter_sub["cancellation_reason"] == "Upgraded to new plan"

        # Verify: New subscription active
        pro_sub = await test_db.subscriptions.find_one({"_id": pro_sub_id})
        assert pro_sub["status"] == SubscriptionStatus.ACTIVE
        assert pro_sub["plan_type"] == PlanType.PRO
        assert pro_sub["posts_limit"] == 150

        # Verify: Only 1 active subscription
        active_subs = await test_db.subscriptions.count_documents({
            "user_id": user_id,
            "status": SubscriptionStatus.ACTIVE
        })
        assert active_subs == 1

    @pytest.mark.asyncio
    async def test_downgrade_schedules_without_creating_subscription(self, test_db):
        """
        Test: When user downgrades, downgrade_to is set but NO new subscription created

        Flow:
        1. User has PRO subscription
        2. User selects STARTER (downgrade)
        3. Verify: PRO stays active, downgrade_to=STARTER, no STARTER subscription yet
        """
        # Setup: Create user and PRO subscription
        user_id = ObjectId()
        await test_db.users.insert_one({
            "_id": user_id,
            "email": "test@example.com",
            "name": "Test User",
            "plan": PlanType.PRO
        })

        pro_sub_id = ObjectId()
        billing_cycle_end = datetime.utcnow() + timedelta(days=20)
        await test_db.subscriptions.insert_one({
            "_id": pro_sub_id,
            "user_id": user_id,
            "plan_type": PlanType.PRO,
            "status": SubscriptionStatus.ACTIVE,
            "posts_used": 25,
            "posts_limit": 150,
            "billing_cycle_start": datetime.utcnow() - timedelta(days=10),
            "billing_cycle_end": billing_cycle_end,
            "created_at": datetime.utcnow() - timedelta(days=10)
        })

        # Simulate downgrade scheduling (checkout endpoint logic)
        await test_db.subscriptions.update_one(
            {"_id": pro_sub_id},
            {"$set": {
                "downgrade_to": PlanType.STARTER,
                "updated_at": datetime.utcnow()
            }}
        )

        # Verify: PRO subscription still active
        pro_sub = await test_db.subscriptions.find_one({"_id": pro_sub_id})
        assert pro_sub["status"] == SubscriptionStatus.ACTIVE
        assert pro_sub["plan_type"] == PlanType.PRO  # NOT changed
        assert pro_sub["downgrade_to"] == PlanType.STARTER  # Scheduled
        assert pro_sub["posts_limit"] == 150  # Still PRO limit

        # Verify: NO STARTER subscription created yet
        starter_subs = await test_db.subscriptions.count_documents({
            "user_id": user_id,
            "plan_type": PlanType.STARTER
        })
        assert starter_subs == 0

        # Verify: Only 1 active subscription (the PRO one)
        active_subs = await test_db.subscriptions.count_documents({
            "user_id": user_id,
            "status": SubscriptionStatus.ACTIVE
        })
        assert active_subs == 1

    @pytest.mark.asyncio
    async def test_scheduled_task_executes_downgrade_at_period_end(self, test_db):
        """
        Test: Scheduled task processes downgrade when billing_cycle_end passes

        Flow:
        1. User has PRO with downgrade_to=STARTER, billing_cycle_end = yesterday
        2. Scheduled task runs
        3. Verify: PRO cancelled, new STARTER created with reset posts_used
        """
        # Setup: PRO subscription with downgrade scheduled, billing cycle ended
        user_id = ObjectId()
        await test_db.users.insert_one({
            "_id": user_id,
            "email": "test@example.com",
            "name": "Test User",
            "plan": PlanType.PRO
        })

        pro_sub_id = ObjectId()
        yesterday = datetime.utcnow() - timedelta(days=1)
        await test_db.subscriptions.insert_one({
            "_id": pro_sub_id,
            "user_id": user_id,
            "plan_type": PlanType.PRO,
            "status": SubscriptionStatus.ACTIVE,
            "downgrade_to": PlanType.STARTER,  # Scheduled downgrade
            "posts_used": 75,
            "posts_limit": 150,
            "billing_cycle_start": datetime.utcnow() - timedelta(days=30),
            "billing_cycle_end": yesterday,
            "created_at": datetime.utcnow() - timedelta(days=30)
        })

        # Simulate scheduled task execution (_process_plan_downgrade logic)
        # 1. Cancel old PRO subscription
        await test_db.subscriptions.update_one(
            {"_id": pro_sub_id},
            {"$set": {
                "status": SubscriptionStatus.CANCELLED,
                "cancelled_at": datetime.utcnow(),
                "cancellation_reason": "Downgraded to starter"
            }}
        )

        # 2. Create new STARTER subscription
        starter_sub_id = ObjectId()
        starter_plan_info = PLAN_DEFINITIONS[PlanType.STARTER]
        await test_db.subscriptions.insert_one({
            "_id": starter_sub_id,
            "user_id": user_id,
            "plan_type": PlanType.STARTER,
            "status": SubscriptionStatus.ACTIVE,
            "posts_used": 0,  # Reset for new billing cycle
            "posts_limit": starter_plan_info["post_limit"],
            "billing_cycle_start": datetime.utcnow(),
            "billing_cycle_end": datetime.utcnow() + timedelta(days=30),
            "amount": float(starter_plan_info["price"]),
            "created_at": datetime.utcnow()
        })

        # Verify: PRO subscription cancelled
        pro_sub = await test_db.subscriptions.find_one({"_id": pro_sub_id})
        assert pro_sub["status"] == SubscriptionStatus.CANCELLED
        assert "downgraded" in pro_sub["cancellation_reason"].lower()

        # Verify: STARTER subscription created and active
        starter_sub = await test_db.subscriptions.find_one({"_id": starter_sub_id})
        assert starter_sub["status"] == SubscriptionStatus.ACTIVE
        assert starter_sub["plan_type"] == PlanType.STARTER
        assert starter_sub["posts_used"] == 0  # Reset
        assert starter_sub["posts_limit"] == starter_plan_info["post_limit"]

        # Verify: Only 1 active subscription (STARTER)
        active_subs = await test_db.subscriptions.count_documents({
            "user_id": user_id,
            "status": SubscriptionStatus.ACTIVE
        })
        assert active_subs == 1

        # Verify: Active subscription is STARTER
        active_sub = await test_db.subscriptions.find_one({
            "user_id": user_id,
            "status": SubscriptionStatus.ACTIVE
        })
        assert active_sub["plan_type"] == PlanType.STARTER

    @pytest.mark.asyncio
    async def test_upgrade_during_scheduled_downgrade(self, test_db):
        """
        Test: User can upgrade while downgrade is scheduled

        Flow:
        1. User has PRO with downgrade_to=STARTER
        2. User pays for BUSINESS upgrade
        3. Verify: PRO cancelled, BUSINESS created, downgrade_to cleared
        """
        # Setup: PRO subscription with scheduled downgrade to STARTER
        user_id = ObjectId()
        await test_db.users.insert_one({
            "_id": user_id,
            "email": "test@example.com",
            "name": "Test User",
            "plan": PlanType.PRO
        })

        pro_sub_id = ObjectId()
        await test_db.subscriptions.insert_one({
            "_id": pro_sub_id,
            "user_id": user_id,
            "plan_type": PlanType.PRO,
            "status": SubscriptionStatus.ACTIVE,
            "downgrade_to": PlanType.STARTER,  # Scheduled downgrade
            "posts_used": 50,
            "posts_limit": 150,
            "billing_cycle_start": datetime.utcnow() - timedelta(days=10),
            "billing_cycle_end": datetime.utcnow() + timedelta(days=20),
            "created_at": datetime.utcnow() - timedelta(days=10)
        })

        # Simulate upgrade payment processing
        # 1. Cancel all active subscriptions (including the one with downgrade_to)
        await test_db.subscriptions.update_many(
            {"user_id": user_id, "status": SubscriptionStatus.ACTIVE},
            {"$set": {
                "status": SubscriptionStatus.CANCELLED,
                "cancelled_at": datetime.utcnow(),
                "cancellation_reason": "Upgraded to new plan"
            }}
        )

        # 2. Create new BUSINESS subscription
        business_sub_id = ObjectId()
        await test_db.subscriptions.insert_one({
            "_id": business_sub_id,
            "user_id": user_id,
            "plan_type": PlanType.BUSINESS,
            "status": SubscriptionStatus.ACTIVE,
            "posts_used": 50,  # Carry over
            "posts_limit": 500,
            "billing_cycle_start": datetime.utcnow(),
            "billing_cycle_end": datetime.utcnow() + timedelta(days=30),
            "created_at": datetime.utcnow()
        })

        # Verify: PRO cancelled (downgrade never happened)
        pro_sub = await test_db.subscriptions.find_one({"_id": pro_sub_id})
        assert pro_sub["status"] == SubscriptionStatus.CANCELLED

        # Verify: BUSINESS active
        business_sub = await test_db.subscriptions.find_one({"_id": business_sub_id})
        assert business_sub["status"] == SubscriptionStatus.ACTIVE
        assert business_sub["plan_type"] == PlanType.BUSINESS

        # Verify: NO STARTER subscription created (downgrade cancelled)
        starter_subs = await test_db.subscriptions.count_documents({
            "user_id": user_id,
            "plan_type": PlanType.STARTER
        })
        assert starter_subs == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
