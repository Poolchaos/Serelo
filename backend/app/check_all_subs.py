"""
Check all subscriptions for a user
"""
import asyncio
import sys
import os
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime

async def check_all_subscriptions(email: str):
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

    print(f"✅ USER FOUND:")
    print(f"   Email: {user.get('email')}")
    print(f"   User ID: {user.get('_id')}")
    print(f"   Plan: {user.get('plan')}")
    print()

    # Find ALL subscriptions for this user
    all_subs = []
    async for sub in subscriptions_collection.find({"user_id": user.get('_id')}):
        all_subs.append(sub)

    print(f"📋 TOTAL SUBSCRIPTIONS: {len(all_subs)}")
    print()

    for i, sub in enumerate(all_subs, 1):
        print(f"--- Subscription {i} ---")
        print(f"   Plan Type: {sub.get('plan_type')}")
        print(f"   Status: {sub.get('status')}")
        print(f"   Cancelled At: {sub.get('cancelled_at')}")
        print(f"   Created At: {sub.get('created_at')}")
        print(f"   Billing Cycle End: {sub.get('billing_cycle_end')}")
        print(f"   Posts Used: {sub.get('posts_used', 0)}")
        print(f"   Posts Limit: {sub.get('posts_limit')}")
        print()

    client.close()

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python check_all_subs.py <email>")
        sys.exit(1)

    email = sys.argv[1]
    asyncio.run(check_all_subscriptions(email))
