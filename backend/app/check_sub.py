#!/usr/bin/env python3
"""Check user subscription status."""
import asyncio
import sys
import os
from motor.motor_asyncio import AsyncIOMotorClient

async def check_user(email):
    # Use the same MongoDB URL as the app
    mongodb_url = os.getenv('MONGODB_URL', 'mongodb://localhost:27017')
    client = AsyncIOMotorClient(mongodb_url)
    db = client.serelo_db

    # Find the user
    user = await db.users.find_one({"email": email})

    if not user:
        print(f"❌ User not found: {email}")
        await client.close()
        return

    print(f"\n✅ USER FOUND:")
    print(f"   Email: {user.get('email')}")
    print(f"   ID: {user.get('_id')}")
    print(f"   Plan: {user.get('plan')}")
    print(f"   Created: {user.get('created_at')}")

    # Find subscription
    sub = await db.subscriptions.find_one({'user_id': user['_id']})
    if not sub:
        print(f"\n❌ No subscription found for user")
        await client.close()
        return

    print(f"\n📋 SUBSCRIPTION:")
    print(f"   Plan Type: {sub.get('plan_type')}")
    print(f"   Status: {sub.get('status')}")
    print(f"   Posts Used: {sub.get('posts_used')}")
    print(f"   Posts Limit: {sub.get('posts_limit')}")
    print(f"   Cancelled At: {sub.get('cancelled_at')}")
    print(f"   Cancel At Period End: {sub.get('cancel_at_period_end')}")
    print(f"   Created: {sub.get('created_at')}")

    await client.close()

if __name__ == "__main__":
    email = sys.argv[1] if len(sys.argv) > 1 else "phillipjuanv@gmail.com"
    asyncio.run(check_user(email))
