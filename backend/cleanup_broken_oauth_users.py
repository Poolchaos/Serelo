# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

#!/usr/bin/env python3
"""
Cleanup script for broken OAuth users created during testing.
These users have None/null _id fields and cause authentication errors.

Usage:
    python cleanup_broken_oauth_users.py [--dry-run]
"""
import os
import sys
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

async def cleanup_broken_users(dry_run=True):
    """Remove users and subscriptions with broken/null IDs."""

    # Connect to MongoDB
    mongo_url = os.getenv("MONGODB_URL", "mongodb://serelo-mongo:27017")
    db_name = os.getenv("MONGODB_DB_NAME", "serelo_prod")

    print(f"Connecting to MongoDB: {mongo_url}")
    print(f"Database: {db_name}")
    print(f"Mode: {'DRY RUN' if dry_run else 'LIVE DELETE'}\n")

    client = AsyncIOMotorClient(mongo_url)
    db = client[db_name]

    try:
        # Find users with None/null _id or without _id field
        print("🔍 Finding broken users...")
        broken_users_cursor = db.users.find({
            "$or": [
                {"_id": None},
                {"_id": {"$exists": False}}
            ]
        })

        broken_users = await broken_users_cursor.to_list(length=None)

        if not broken_users:
            print("✅ No broken users found!")
            return

        print(f"Found {len(broken_users)} broken user(s):\n")

        for user in broken_users:
            print(f"  📧 Email: {user.get('email', 'N/A')}")
            print(f"     ID: {user.get('_id', 'NULL/NONE')}")
            print(f"     Created: {user.get('created_at', 'N/A')}")
            if user.get('social_connections'):
                providers = [conn.get('provider') for conn in user['social_connections']]
                print(f"     OAuth: {', '.join(providers)}")
            print()

        if dry_run:
            print("⚠️  DRY RUN MODE - No changes will be made")
            print("   Run with --execute to actually delete these users")
            return

        # Delete broken users
        print(f"🗑️  Deleting {len(broken_users)} broken user(s)...")
        result = await db.users.delete_many({
            "$or": [
                {"_id": None},
                {"_id": {"$exists": False}}
            ]
        })
        print(f"   Deleted {result.deleted_count} user(s)")

        # Find and delete orphaned subscriptions
        print("\n🔍 Finding orphaned subscriptions...")
        orphaned_subs = await db.subscriptions.find({
            "$or": [
                {"user_id": None},
                {"user_id": {"$exists": False}}
            ]
        }).to_list(length=None)

        if orphaned_subs:
            print(f"   Found {len(orphaned_subs)} orphaned subscription(s)")
            result = await db.subscriptions.delete_many({
                "$or": [
                    {"user_id": None},
                    {"user_id": {"$exists": False}}
                ]
            })
            print(f"   Deleted {result.deleted_count} subscription(s)")
        else:
            print("   No orphaned subscriptions found")

        print("\n✅ Cleanup complete!")

    except Exception as e:
        print(f"\n❌ Error during cleanup: {e}")
        raise
    finally:
        client.close()

if __name__ == "__main__":
    dry_run = "--execute" not in sys.argv

    if not dry_run:
        print("⚠️  WARNING: This will permanently delete data!")
        print("   Press Ctrl+C within 5 seconds to cancel...\n")
        import time
        time.sleep(5)

    asyncio.run(cleanup_broken_users(dry_run=dry_run))
