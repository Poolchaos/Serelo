#!/usr/bin/env python3
"""Fix subscriptions missing words_limit for OAuth users.

This script adds missing words_limit fields to subscriptions that were
created during OAuth registration before the bug fix.
"""
import asyncio
import sys
from pathlib import Path

# Add backend directory to path
sys.path.insert(0, str(Path(__file__).parent))

from motor.motor_asyncio import AsyncIOMotorClient
from app.models.billing import PLAN_DEFINITIONS
from app.schemas.billing import PlanType


async def fix_subscriptions():
    """Fix subscriptions missing words_limit."""
    # Connect to MongoDB
    mongo_url = "mongodb://admin:serelo@localhost:27017"
    client = AsyncIOMotorClient(mongo_url)
    db = client.serelo

    try:
        # Find subscriptions without words_limit
        subscriptions_without_limit = await db.subscriptions.find({
            "words_limit": {"$exists": False}
        }).to_list(None)

        if not subscriptions_without_limit:
            print("✅ No subscriptions need fixing")
            return

        print(f"Found {len(subscriptions_without_limit)} subscriptions missing words_limit")

        # Fix each subscription
        for sub in subscriptions_without_limit:
            plan_type = sub.get("plan_type", "free")

            # Get correct word_limit for plan
            if plan_type in PLAN_DEFINITIONS:
                word_limit = PLAN_DEFINITIONS[PlanType(plan_type)]["word_limit"]
            else:
                # Default to FREE plan limit
                word_limit = PLAN_DEFINITIONS[PlanType.FREE]["word_limit"]
                print(f"⚠️  Unknown plan type '{plan_type}', using FREE plan limit")

            # Update subscription
            result = await db.subscriptions.update_one(
                {"_id": sub["_id"]},
                {
                    "$set": {
                        "words_limit": word_limit,
                        "words_used": sub.get("words_used", 0)  # Ensure words_used exists too
                    }
                }
            )

            if result.modified_count > 0:
                print(f"✅ Fixed subscription {sub['_id']} (plan: {plan_type}, limit: {word_limit})")
            else:
                print(f"❌ Failed to update subscription {sub['_id']}")

        print(f"\n✅ Fixed {len(subscriptions_without_limit)} subscriptions")

    finally:
        client.close()


if __name__ == "__main__":
    print("Fixing OAuth subscriptions...")
    asyncio.run(fix_subscriptions())
    print("Done!")
