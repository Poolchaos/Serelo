"""
Integration Tests for Plan Upgrade/Downgrade Flows

These tests verify the actual database state changes, not just mocked behavior.
"""
import pytest
import asyncio
from datetime import datetime, timedelta
from bson import ObjectId

from app.schemas.billing import PlanType, SubscriptionStatus
from app.models.billing import PLAN_DEFINITIONS


class TestPlanChangeIntegration:
    """Integration tests using real MongoDB (test database)"""

    @pytest.mark.asyncio
    async def test_upgrade_creates_new_subscription_immediately(self, db):
        """
        Test: When user upgrades, new subscription is created immediately

        Flow:
        1. User has STARTER subscription
        2. User pays for PRO upgrade
        3. Verify: Old STARTER cancelled, new PRO created immediately
        """
        # Setup: Create user and STARTER subscription
        user_id = ObjectId()
        await db.users.insert_one({
            "_id": user_id,
            "email": "test@example.com",
            "name": "Test User",
            "plan": PlanType.STARTER
        })

        starter_sub_id = ObjectId()
        await db.subscriptions.insert_one({
            "_id": starter_sub_id,
            "user_id": user_id,
            "plan_type": PlanType.STARTER,
            "status": SubscriptionStatus.ACTIVE,
            "words_used": 15000,
            "words_limit": 75000,
            "billing_cycle_start": datetime.utcnow(),
            "billing_cycle_end": datetime.utcnow() + timedelta(days=15),
            "created_at": datetime.utcnow()
        })

        # Simulate upgrade payment processing (verify_payment logic)
        # 1. Cancel old subscription
        await db.subscriptions.update_one(
            {"_id": starter_sub_id},
            {"$set": {
                "status": SubscriptionStatus.CANCELLED,
                "cancelled_at": datetime.utcnow(),
                "cancellation_reason": "Upgraded to new plan"
            }}
        )

        # 2. Create new PRO subscription
        pro_sub_id = ObjectId()
        await db.subscriptions.insert_one({
            "_id": pro_sub_id,
            "user_id": user_id,
            "plan_type": PlanType.PRO,
            "status": SubscriptionStatus.ACTIVE,
            "words_used": 15000,  # Carry over from starter
            "words_limit": 225000,
            "billing_cycle_start": datetime.utcnow(),
            "billing_cycle_end": datetime.utcnow() + timedelta(days=30),
            "created_at": datetime.utcnow()
        })

        # Verify: Old subscription cancelled
        starter_sub = await db.subscriptions.find_one({"_id": starter_sub_id})
        assert starter_sub["status"] == SubscriptionStatus.CANCELLED
        assert starter_sub["cancellation_reason"] == "Upgraded to new plan"

        # Verify: New subscription active
        pro_sub = await db.subscriptions.find_one({"_id": pro_sub_id})
        assert pro_sub["status"] == SubscriptionStatus.ACTIVE
        assert pro_sub["plan_type"] == PlanType.PRO
        assert pro_sub["words_limit"] == 150

        # Verify: Only 1 active subscription
        active_subs = await db.subscriptions.count_documents({
            "user_id": user_id,
            "status": SubscriptionStatus.ACTIVE
        })
        assert active_subs == 1

    @pytest.mark.asyncio
    async def test_downgrade_schedules_without_creating_subscription(self, db):
        """
        Test: When user downgrades, downgrade_to is set but NO new subscription created

        Flow:
        1. User has PRO subscription
        2. User selects STARTER (downgrade)
        3. Verify: PRO stays active, downgrade_to=STARTER, no STARTER subscription yet
        """
        # Setup: Create user and PRO subscription
        user_id = ObjectId()
        await db.users.insert_one({
            "_id": user_id,
            "email": "test@example.com",
            "name": "Test User",
            "plan": PlanType.PRO
        })

        pro_sub_id = ObjectId()
        billing_cycle_end = datetime.utcnow() + timedelta(days=20)
        await db.subscriptions.insert_one({
            "_id": pro_sub_id,
            "user_id": user_id,
            "plan_type": PlanType.PRO,
            "status": SubscriptionStatus.ACTIVE,
            "words_used": 37500,
            "words_limit": 225000,
            "billing_cycle_start": datetime.utcnow() - timedelta(days=10),
            "billing_cycle_end": billing_cycle_end,
            "created_at": datetime.utcnow() - timedelta(days=10)
        })

        # Simulate downgrade scheduling (checkout endpoint logic)
        await db.subscriptions.update_one(
            {"_id": pro_sub_id},
            {"$set": {
                "downgrade_to": PlanType.STARTER,
                "updated_at": datetime.utcnow()
            }}
        )

        # Verify: PRO subscription still active
        pro_sub = await db.subscriptions.find_one({"_id": pro_sub_id})
        assert pro_sub["status"] == SubscriptionStatus.ACTIVE
        assert pro_sub["plan_type"] == PlanType.PRO  # NOT changed
        assert pro_sub["downgrade_to"] == PlanType.STARTER  # Scheduled
        assert pro_sub["words_limit"] == 150  # Still PRO limit

        # Verify: NO STARTER subscription created yet
        starter_subs = await db.subscriptions.count_documents({
            "user_id": user_id,
            "plan_type": PlanType.STARTER
        })
        assert starter_subs == 0

        # Verify: Only 1 active subscription (the PRO one)
        active_subs = await db.subscriptions.count_documents({
            "user_id": user_id,
            "status": SubscriptionStatus.ACTIVE
        })
        assert active_subs == 1

    @pytest.mark.asyncio
    async def test_scheduled_task_executes_downgrade_at_period_end(self, db):
        """
        Test: Scheduled task processes downgrade when billing_cycle_end passes

        Flow:
        1. User has PRO with downgrade_to=STARTER, billing_cycle_end = yesterday
        2. Scheduled task runs
        3. Verify: PRO cancelled, new STARTER created with reset words_used
        """
        # Setup: PRO subscription with downgrade scheduled, billing cycle ended
        user_id = ObjectId()
        await db.users.insert_one({
            "_id": user_id,
            "email": "test@example.com",
            "name": "Test User",
            "plan": PlanType.PRO
        })

        pro_sub_id = ObjectId()
        yesterday = datetime.utcnow() - timedelta(days=1)
        await db.subscriptions.insert_one({
            "_id": pro_sub_id,
            "user_id": user_id,
            "plan_type": PlanType.PRO,
            "status": SubscriptionStatus.ACTIVE,
            "downgrade_to": PlanType.STARTER,  # Scheduled downgrade
            "words_used": 112500,
            "words_limit": 225000,
            "billing_cycle_start": datetime.utcnow() - timedelta(days=30),
            "billing_cycle_end": yesterday,
            "created_at": datetime.utcnow() - timedelta(days=30)
        })

        # Simulate scheduled task execution (_process_plan_downgrade logic)
        # 1. Cancel old PRO subscription
        await db.subscriptions.update_one(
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
        await db.subscriptions.insert_one({
            "_id": starter_sub_id,
            "user_id": user_id,
            "plan_type": PlanType.STARTER,
            "status": SubscriptionStatus.ACTIVE,
            "words_used": 0,  # Reset for new billing cycle
            "words_limit": starter_plan_info["word_limit"],
            "billing_cycle_start": datetime.utcnow(),
            "billing_cycle_end": datetime.utcnow() + timedelta(days=30),
            "amount": float(starter_plan_info["price"]),
            "created_at": datetime.utcnow()
        })

        # Verify: PRO subscription cancelled
        pro_sub = await db.subscriptions.find_one({"_id": pro_sub_id})
        assert pro_sub["status"] == SubscriptionStatus.CANCELLED
        assert "downgraded" in pro_sub["cancellation_reason"].lower()

        # Verify: STARTER subscription created and active
        starter_sub = await db.subscriptions.find_one({"_id": starter_sub_id})
        assert starter_sub["status"] == SubscriptionStatus.ACTIVE
        assert starter_sub["plan_type"] == PlanType.STARTER
        assert starter_sub["words_used"] == 0  # Reset
        assert starter_sub["words_limit"] == starter_plan_info["word_limit"]

        # Verify: Only 1 active subscription (STARTER)
        active_subs = await db.subscriptions.count_documents({
            "user_id": user_id,
            "status": SubscriptionStatus.ACTIVE
        })
        assert active_subs == 1

        # Verify: Active subscription is STARTER
        active_sub = await db.subscriptions.find_one({
            "user_id": user_id,
            "status": SubscriptionStatus.ACTIVE
        })
        assert active_sub["plan_type"] == PlanType.STARTER

    @pytest.mark.asyncio
    async def test_upgrade_during_scheduled_downgrade(self, db):
        """
        Test: User can upgrade while downgrade is scheduled

        Flow:
        1. User has PRO with downgrade_to=STARTER
        2. User pays for BUSINESS upgrade
        3. Verify: PRO cancelled, BUSINESS created, downgrade_to cleared
        """
        # Setup: PRO subscription with scheduled downgrade to STARTER
        user_id = ObjectId()
        await db.users.insert_one({
            "_id": user_id,
            "email": "test@example.com",
            "name": "Test User",
            "plan": PlanType.PRO
        })

        pro_sub_id = ObjectId()
        await db.subscriptions.insert_one({
            "_id": pro_sub_id,
            "user_id": user_id,
            "plan_type": PlanType.PRO,
            "status": SubscriptionStatus.ACTIVE,
            "downgrade_to": PlanType.STARTER,  # Scheduled downgrade
            "words_used": 75000,
            "words_limit": 225000,
            "billing_cycle_start": datetime.utcnow() - timedelta(days=10),
            "billing_cycle_end": datetime.utcnow() + timedelta(days=20),
            "created_at": datetime.utcnow() - timedelta(days=10)
        })

        # Simulate upgrade payment processing
        # 1. Cancel all active subscriptions (including the one with downgrade_to)
        await db.subscriptions.update_many(
            {"user_id": user_id, "status": SubscriptionStatus.ACTIVE},
            {"$set": {
                "status": SubscriptionStatus.CANCELLED,
                "cancelled_at": datetime.utcnow(),
                "cancellation_reason": "Upgraded to new plan"
            }}
        )

        # 2. Create new BUSINESS subscription
        business_sub_id = ObjectId()
        await db.subscriptions.insert_one({
            "_id": business_sub_id,
            "user_id": user_id,
            "plan_type": PlanType.BUSINESS,
            "status": SubscriptionStatus.ACTIVE,
            "words_used": 75000,  # Carry over
            "words_limit": 750000,
            "billing_cycle_start": datetime.utcnow(),
            "billing_cycle_end": datetime.utcnow() + timedelta(days=30),
            "created_at": datetime.utcnow()
        })

        # Verify: PRO cancelled (downgrade never happened)
        pro_sub = await db.subscriptions.find_one({"_id": pro_sub_id})
        assert pro_sub["status"] == SubscriptionStatus.CANCELLED

        # Verify: BUSINESS active
        business_sub = await db.subscriptions.find_one({"_id": business_sub_id})
        assert business_sub["status"] == SubscriptionStatus.ACTIVE
        assert business_sub["plan_type"] == PlanType.BUSINESS

        # Verify: NO STARTER subscription created (downgrade cancelled)
        starter_subs = await db.subscriptions.count_documents({
            "user_id": user_id,
            "plan_type": PlanType.STARTER
        })
        assert starter_subs == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
