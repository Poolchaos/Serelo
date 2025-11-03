#!/usr/bin/env python3
"""
Migration script to fix 'infinite' plan values.

Corrects any instances of plan='infinite' to plan='enterprise' in:
- users collection (plan field)
- subscriptions collection (plan_type field)

The 'infinite' value was meant only for display purposes (showing "-1" as "Unlimited"),
not as an actual plan type value.
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime


async def fix_infinite_plans():
    """Fix all infinite plan values in the database."""
    # Connect to MongoDB
    client = AsyncIOMotorClient("mongodb://mongodb:27017")
    db = client.serelo

    print("🔍 Checking for 'infinite' plan values...\n")

    # Fix users collection
    users_result = await db.users.update_many(
        {"plan": "infinite"},
        {
            "$set": {
                "plan": "enterprise",
                "updatedAt": datetime.utcnow()
            }
        }
    )

    if users_result.modified_count > 0:
        print(f"✅ Updated {users_result.modified_count} user(s) from plan='infinite' to plan='enterprise'")
    else:
        print("ℹ️  No users found with plan='infinite'")

    # Fix subscriptions collection
    subscriptions_result = await db.subscriptions.update_many(
        {"plan_type": "infinite"},
        {
            "$set": {
                "plan_type": "enterprise",
                "updated_at": datetime.utcnow()
            }
        }
    )

    if subscriptions_result.modified_count > 0:
        print(f"✅ Updated {subscriptions_result.modified_count} subscription(s) from plan_type='infinite' to plan_type='enterprise'")
    else:
        print("ℹ️  No subscriptions found with plan_type='infinite'")

    # Verify the fix
    print("\n🔍 Verifying changes...")

    users_with_infinite = await db.users.count_documents({"plan": "infinite"})
    subs_with_infinite = await db.subscriptions.count_documents({"plan_type": "infinite"})

    if users_with_infinite == 0 and subs_with_infinite == 0:
        print("✅ Verification passed: No 'infinite' plan values found")
    else:
        print(f"⚠️  Still found: {users_with_infinite} users and {subs_with_infinite} subscriptions with 'infinite'")

    # Show current plan distribution
    print("\n📊 Current plan distribution:")
    print("\nUsers:")
    user_plans = await db.users.aggregate([
        {"$group": {"_id": "$plan", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]).to_list(None)
    for plan_doc in user_plans:
        plan = plan_doc["_id"] or "null"
        count = plan_doc["count"]
        print(f"  {plan}: {count}")

    print("\nSubscriptions:")
    sub_plans = await db.subscriptions.aggregate([
        {"$group": {"_id": "$plan_type", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]).to_list(None)

    if sub_plans:
        for plan_doc in sub_plans:
            plan = plan_doc["_id"] or "null"
            count = plan_doc["count"]
            print(f"  {plan}: {count}")
    else:
        print("  (no subscriptions)")

    print("\n✅ Migration complete!")

    client.close()


if __name__ == "__main__":
    asyncio.run(fix_infinite_plans())
