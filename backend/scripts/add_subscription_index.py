"""
Add unique index to prevent duplicate active subscriptions.

Run this script once to add the index to the subscriptions collection.

Usage:
    python backend/scripts/add_subscription_index.py
"""

import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv

load_dotenv()

async def add_subscription_index():
    """Add unique index to subscriptions collection."""
    mongo_url = os.getenv("MONGODB_URL", "mongodb://mongo:27017")
    db_name = os.getenv("MONGODB_DB_NAME", "serelo")

    client = AsyncIOMotorClient(mongo_url)
    db = client[db_name]

    print(f"Connecting to {mongo_url}/{db_name}...")

    try:
        # Create unique index: only one active subscription per user
        result = await db.subscriptions.create_index(
            [("user_id", 1), ("status", 1)],
            unique=True,
            name="unique_active_subscription_per_user",
            partialFilterExpression={"status": "active"}
        )

        print(f"✅ Index created successfully: {result}")
        print("   - Prevents duplicate active subscriptions")
        print("   - Allows multiple cancelled/expired subscriptions")

    except Exception as e:
        if "duplicate key error" in str(e).lower():
            print(f"⚠️  Index already exists or duplicate data found: {e}")
            print("   - Check for users with multiple active subscriptions")
            print("   - Run: db.subscriptions.find({'status': 'active'}).pretty()")
        else:
            print(f"❌ Error creating index: {e}")

    finally:
        client.close()
        print("\nConnection closed.")

if __name__ == "__main__":
    asyncio.run(add_subscription_index())
