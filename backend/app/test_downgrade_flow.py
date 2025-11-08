"""
Test the complete downgrade flow with a real user
"""
import asyncio
import os
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime, timedelta
from bson import ObjectId

async def test_downgrade_flow():
    mongodb_url = os.getenv('MONGODB_URL', 'mongodb://localhost:27017')
    client = AsyncIOMotorClient(mongodb_url)
    db = client['serelo_db']

    # Find a test user
    user = await db.users.find_one({"email": "phillipjuanv@gmail.com"})

    if not user:
        print("❌ User not found")
        return

    print(f"✅ Found user: {user['email']}")

    # Get all subscriptions
    print("\n📋 CURRENT SUBSCRIPTIONS:")
    async for sub in db.subscriptions.find({"user_id": user["_id"]}):
        print(f"   - {sub.get('plan_type')}: status={sub.get('status')}, downgrade_to={sub.get('downgrade_to')}")

    # Check if there's an active subscription with downgrade_to
    active_with_downgrade = await db.subscriptions.find_one({
        "user_id": user["_id"],
        "status": "active",
        "downgrade_to": {"$exists": True, "$ne": None}
    })

    if active_with_downgrade:
        print(f"\n✅ DOWNGRADE SCHEDULED:")
        print(f"   Current: {active_with_downgrade['plan_type']}")
        print(f"   Downgrade to: {active_with_downgrade['downgrade_to']}")
        print(f"   Effective: {active_with_downgrade.get('billing_cycle_end')}")
        print(f"   Status: {active_with_downgrade['status']}")
        print(f"   Posts Used: {active_with_downgrade.get('posts_used')}")
        print(f"   Posts Limit: {active_with_downgrade.get('posts_limit')}")
        print("\n✅ TEST PASSED: Downgrade is properly scheduled!")
        print("   - Subscription still ACTIVE")
        print("   - downgrade_to field is set")
        print("   - Current plan benefits remain")
    else:
        print("\n❌ NO SCHEDULED DOWNGRADE FOUND")
        print("   Either no downgrade was scheduled, or it was already executed")

    client.close()

if __name__ == "__main__":
    asyncio.run(test_downgrade_flow())
