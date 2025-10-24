# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Update social media quota to match user's current subscription plan.
Run this script to sync quota limits with subscription data.
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId

# Plan quotas
PLAN_QUOTAS = {
    "free": {
        "max_connected_accounts": 0,
        "max_posts_per_month": 0,
        "max_ai_images_per_month": 0,
    },
    "starter": {
        "max_connected_accounts": 2,
        "max_posts_per_month": 10,
        "max_ai_images_per_month": 0,
    },
    "pro": {
        "max_connected_accounts": -1,
        "max_posts_per_month": -1,
        "max_ai_images_per_month": 50,
    },
    "professional": {  # Alternative name for pro
        "max_connected_accounts": -1,
        "max_posts_per_month": -1,
        "max_ai_images_per_month": 50,
    },
    "enterprise": {
        "max_connected_accounts": -1,
        "max_posts_per_month": -1,
        "max_ai_images_per_month": -1,
    },
}


async def update_quotas():
    """Update all user quotas based on their subscription plans."""
    client = AsyncIOMotorClient("mongodb://mongodb:27017")
    db = client.serelo

    # Get all users
    users = await db.users.find({}).to_list(length=None)

    for user in users:
        user_id = user["_id"]

        # Get user's subscription
        subscription = await db.subscriptions.find_one({
            "user_id": user_id,
            "status": {"$in": ["active", "pending"]}
        })

        # Determine plan
        if subscription and "plan_type" in subscription:
            plan = subscription["plan_type"]
        else:
            plan = user.get("plan", "free")

        print(f"User {user.get('email')}: plan={plan}")

        # Get plan limits
        limits = PLAN_QUOTAS.get(plan, PLAN_QUOTAS["free"])

        # Update or create quota
        result = await db.social_media_quotas.update_one(
            {"user_id": user_id},
            {
                "$set": {
                    "max_connected_accounts": limits["max_connected_accounts"],
                    "max_posts_per_month": limits["max_posts_per_month"],
                    "max_ai_images_per_month": limits["max_ai_images_per_month"],
                }
            },
            upsert=True
        )

        if result.modified_count > 0:
            print(f"  ✓ Updated quota: {limits}")
        elif result.upserted_id:
            print(f"  ✓ Created quota: {limits}")
        else:
            print(f"  - Quota already up to date")

    client.close()
    print("\n✅ All quotas updated!")


if __name__ == "__main__":
    asyncio.run(update_quotas())
