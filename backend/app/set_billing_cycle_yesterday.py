"""
Manually set billing_cycle_end to yesterday to test downgrade execution
"""
import asyncio
import sys
import os
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime, timedelta

async def set_billing_cycle_end_to_yesterday(email: str):
    mongodb_url = os.getenv('MONGODB_URL', 'mongodb://localhost:27017')
    client = AsyncIOMotorClient(mongodb_url)
    db = client['serelo_db']

    users_collection = db['users']
    subscriptions_collection = db['subscriptions']

    # Find user
    user = await users_collection.find_one({"email": email})

    if not user:
        print(f"❌ USER NOT FOUND: {email}")
        return

    print(f"✅ USER: {user.get('email')}")

    # Find active subscription with downgrade_to
    subscription = await subscriptions_collection.find_one({
        "user_id": user.get('_id'),
        "status": "active",
        "downgrade_to": {"$exists": True, "$ne": None}
    })

    if not subscription:
        print("❌ NO ACTIVE SUBSCRIPTION WITH DOWNGRADE_TO FIELD")
        return

    print(f"\n📋 CURRENT SUBSCRIPTION:")
    print(f"   Plan Type: {subscription.get('plan_type')}")
    print(f"   Downgrade To: {subscription.get('downgrade_to')}")
    print(f"   Current Billing Cycle End: {subscription.get('billing_cycle_end')}")

    # Set billing_cycle_end to yesterday
    yesterday = datetime.utcnow() - timedelta(days=1)

    result = await subscriptions_collection.update_one(
        {"_id": subscription["_id"]},
        {"$set": {"billing_cycle_end": yesterday}}
    )

    if result.modified_count > 0:
        print(f"\n✅ UPDATED billing_cycle_end to: {yesterday}")
        print("   Now run: docker-compose exec api python -m app.tasks.subscription_tasks")
    else:
        print("\n❌ FAILED TO UPDATE")

    client.close()

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python set_billing_cycle_yesterday.py <email>")
        sys.exit(1)

    email = sys.argv[1]
    asyncio.run(set_billing_cycle_end_to_yesterday(email))
