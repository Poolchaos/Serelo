# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Migration script to create subscription records for existing users.
This ensures all users have a subscription record for proper usage tracking.

Run this script once in Docker:
    docker-compose exec api python -m scripts.create_missing_subscriptions
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId
from datetime import datetime

# Copy these from your models
class PlanType:
    FREE = "free"
    STARTER = "starter"
    PRO = "pro"

class SubscriptionStatus:
    ACTIVE = "active"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    PENDING = "pending"

PLAN_DEFINITIONS = {
    PlanType.FREE: {
        "name": "Free",
        "price": 0,
        "post_limit": 100,
        "features": [],
    },
    PlanType.STARTER: {
        "name": "Starter",
        "price": 199,
        "post_limit": 1000,
        "features": [],
    },
    PlanType.PRO: {
        "name": "Professional",
        "price": 499,
        "post_limit": 5000,
        "features": [],
    },
}


async def create_missing_subscriptions():
    """Create subscription records for users who don't have one."""
    # Connect to MongoDB (using same settings as app)
    import os
    mongodb_url = os.getenv("MONGODB_URL", "mongodb://mongodb:27017")
    mongodb_db = os.getenv("MONGODB_DB_NAME", "serelo")

    client = AsyncIOMotorClient(mongodb_url)
    db = client[mongodb_db]

    print("🔍 Checking for users without subscriptions...")

    # Find all users
    users = await db.users.find({}).to_list(length=None)
    print(f"📊 Found {len(users)} total users")

    # Check which users don't have subscriptions
    users_without_subs = []

    for user in users:
        user_id = user["_id"]

        subscription = await db.subscriptions.find_one({
            "user_id": user_id,
            "status": {"$in": [SubscriptionStatus.ACTIVE, SubscriptionStatus.PENDING]}
        })

        if not subscription:
            users_without_subs.append(user)

    print(f"⚠️  Found {len(users_without_subs)} users without subscriptions")

    if not users_without_subs:
        print("✅ All users already have subscriptions!")
        return

    # Count posts for each user to set initial posts_used
    created_count = 0

    for user in users_without_subs:
        user_id = user["_id"]
        email = user.get("email", "unknown")

        # Count existing posts for this user
        posts_count = await db.posts.count_documents({"userId": user_id})

        # Create free plan subscription
        new_subscription = {
            "user_id": user_id,
            "plan_type": PlanType.FREE,
            "status": SubscriptionStatus.ACTIVE,
            "posts_used": posts_count,  # Set to current post count
            "posts_limit": PLAN_DEFINITIONS[PlanType.FREE]["post_limit"],
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        }

        await db.subscriptions.insert_one(new_subscription)
        created_count += 1

        print(f"✅ Created subscription for {email} (user_id: {user_id}, posts_used: {posts_count})")

    print(f"\n🎉 Successfully created {created_count} subscriptions!")
    print(f"📝 Users now have proper usage tracking enabled")

    client.close()


if __name__ == "__main__":
    asyncio.run(create_missing_subscriptions())
