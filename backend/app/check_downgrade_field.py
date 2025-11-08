"""
Check if subscription has downgrade_to field
"""
import asyncio
import sys
import os
from motor.motor_asyncio import AsyncIOMotorClient

async def check_downgrade_field(email: str):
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
    print()

    # Find active subscription
    subscription = await subscriptions_collection.find_one({
        "user_id": user.get('_id'),
        "status": "active"
    })

    if not subscription:
        print("❌ NO ACTIVE SUBSCRIPTION")
        return

    print(f"📋 ACTIVE SUBSCRIPTION:")
    print(f"   Plan Type: {subscription.get('plan_type')}")
    print(f"   Status: {subscription.get('status')}")
    print(f"   Billing Cycle End: {subscription.get('billing_cycle_end')}")
    print(f"   Downgrade To: {subscription.get('downgrade_to', 'NOT SET')}")
    print(f"   Posts Limit: {subscription.get('posts_limit')}")
    print()

    client.close()

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python check_downgrade_field.py <email>")
        sys.exit(1)

    email = sys.argv[1]
    asyncio.run(check_downgrade_field(email))
