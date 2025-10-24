# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Database initialization for Social Publishing Suite.

This migration creates the necessary collections and indexes for
social media account management, publishing profiles, scheduled posts,
and quota tracking.
"""
from motor.motor_asyncio import AsyncIOMotorDatabase


async def create_social_media_collections(db: AsyncIOMotorDatabase):
    """
    Create collections and indexes for Social Publishing Suite.

    Collections created:
    - connected_accounts: OAuth-connected social media accounts
    - publishing_profiles: User-defined account groups
    - scheduled_posts: Posts scheduled for future publication
    - social_media_quotas: Usage tracking for plan limits
    """

    # ============================================================================
    # Collection: connected_accounts
    # ============================================================================
    print("Creating 'connected_accounts' collection...")

    # Create indexes for connected_accounts
    await db.connected_accounts.create_index([("user_id", 1), ("platform", 1), ("status", 1)])
    await db.connected_accounts.create_index([("user_id", 1), ("status", 1)])
    await db.connected_accounts.create_index([("token_expires_at", 1)])  # For token refresh job
    await db.connected_accounts.create_index([("org_id", 1), ("status", 1)])
    await db.connected_accounts.create_index([("account_id", 1), ("platform", 1)])  # Unique per platform

    print("✓ 'connected_accounts' indexes created")

    # ============================================================================
    # Collection: publishing_profiles
    # ============================================================================
    print("Creating 'publishing_profiles' collection...")

    # Create indexes for publishing_profiles
    await db.publishing_profiles.create_index([("user_id", 1), ("is_active", 1)])
    await db.publishing_profiles.create_index([("connected_account_ids", 1)])
    await db.publishing_profiles.create_index([("org_id", 1), ("is_active", 1)])

    print("✓ 'publishing_profiles' indexes created")

    # ============================================================================
    # Collection: scheduled_posts
    # ============================================================================
    print("Creating 'scheduled_posts' collection...")

    # Create indexes for scheduled_posts
    await db.scheduled_posts.create_index([("scheduled_for", 1), ("status", 1)])  # Critical for scheduler
    await db.scheduled_posts.create_index([("user_id", 1), ("status", 1), ("scheduled_for", -1)])
    await db.scheduled_posts.create_index([("target_account_id", 1), ("status", 1)])
    await db.scheduled_posts.create_index([("publishing_profile_id", 1)])
    await db.scheduled_posts.create_index([("post_content_id", 1)])
    await db.scheduled_posts.create_index([("status", 1), ("scheduled_for", 1)])  # Compound for worker

    print("✓ 'scheduled_posts' indexes created")

    # ============================================================================
    # Collection: social_media_quotas
    # ============================================================================
    print("Creating 'social_media_quotas' collection...")

    # Create indexes for social_media_quotas
    await db.social_media_quotas.create_index([("user_id", 1)], unique=True)
    await db.social_media_quotas.create_index([("quota_period_end", 1)])  # For monthly reset job

    print("✓ 'social_media_quotas' indexes created")

    print("\n✅ All Social Publishing Suite collections initialized successfully!")
    print("\nCollections created:")
    print("  - connected_accounts (5 indexes)")
    print("  - publishing_profiles (3 indexes)")
    print("  - scheduled_posts (6 indexes)")
    print("  - social_media_quotas (2 indexes)")


async def drop_social_media_collections(db: AsyncIOMotorDatabase):
    """
    Drop all Social Publishing Suite collections.
    USE WITH CAUTION - This deletes all data!
    """
    print("⚠️  WARNING: Dropping Social Publishing Suite collections...")

    collections = [
        "connected_accounts",
        "publishing_profiles",
        "scheduled_posts",
        "social_media_quotas",
    ]

    for collection in collections:
        await db[collection].drop()
        print(f"  ✓ Dropped '{collection}'")

    print("\n✅ All Social Publishing Suite collections dropped")


# Example usage in main.py startup event
"""
from app.db.database import get_database
from app.db.migrations.social_media_setup import create_social_media_collections

@app.on_event("startup")
async def startup_event():
    db = await get_database()
    await create_social_media_collections(db)
"""
