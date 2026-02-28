#!/usr/bin/env python3
"""
Migration script: Word-based to Post-based billing model.

Converts existing subscriptions from word quotas to post quotas.
Safe to run multiple times (idempotent).

Usage:
    python migrate_to_post_based_billing.py --dry-run  # Preview changes
    python migrate_to_post_based_billing.py             # Apply changes
"""
import asyncio
import sys
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId

from app.core.config import settings
from app.schemas.billing import PlanType


async def migrate_subscriptions(dry_run=True):
    """
    Migrate all subscriptions from word-based to post-based model.

    Changes:
    - Adds posts_generated field (calculated from words_used)
    - Adds posts_limit field (from new PLAN_DEFINITIONS)
    - Marks words_used/words_limit as deprecated
    """
    # Connect to MongoDB
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = client[settings.MONGODB_DB_NAME]

    # Plan limits mapping (posts per month)
    POST_LIMITS = {
        "free": 10,        # 10 posts/month (hard limit)
        "starter": -1,     # Unlimited (fair-use: ~200)
        "pro": -1,         # Unlimited (fair-use: ~500)
        "business": -1,    # Unlimited (fair-use: ~2000)
        "enterprise": -1,  # Unlimited (no limits)
    }

    # Fetch all subscriptions
    subscriptions = await db.subscriptions.find({}).to_list(length=None)

    print(f"\n{'='*60}")
    print(f"MIGRATION: Word-based → Post-based Billing")
    print(f"{'='*60}")
    print(f"Mode: {'DRY RUN (no changes)' if dry_run else 'LIVE (applying changes)'}")
    print(f"Found {len(subscriptions)} subscriptions to migrate\n")

    migrated_count = 0
    skipped_count = 0
    errors = []

    for sub in subscriptions:
        sub_id = str(sub["_id"])
        plan_type = sub.get("planType", "free")

        try:
            # Check if already migrated
            if "postsGenerated" in sub and "postsLimit" in sub:
                skipped_count += 1
                continue

            # Calculate posts from words (estimate: 2000 words per post)
            words_used = sub.get("wordsUsed", 0)
            posts_generated = words_used // 2000 if words_used > 0 else 0

            # Get new post limit for plan
            posts_limit = POST_LIMITS.get(plan_type, 10)

            # Build update
            update = {
                "$set": {
                    "postsGenerated": posts_generated,
                    "postsLimit": posts_limit,
                    "updatedAt": datetime.utcnow(),
                }
            }

            print(f"  [{sub_id}] {plan_type.upper()}")
            print(f"    Words: {words_used:,} → Posts: {posts_generated}")
            print(f"    New limit: {'Unlimited' if posts_limit == -1 else f'{posts_limit} posts/month'}")

            if not dry_run:
                result = await db.subscriptions.update_one(
                    {"_id": ObjectId(sub_id)},
                    update
                )
                if result.modified_count > 0:
                    print(f"    ✅ Migrated")
                else:
                    print(f"    ⚠️  No changes needed")
            else:
                print(f"    🔍 Would migrate")

            migrated_count += 1
            print()

        except Exception as e:
            error_msg = f"Subscription {sub_id}: {str(e)}"
            errors.append(error_msg)
            print(f"    ❌ ERROR: {str(e)}\n")

    # Summary
    print(f"\n{'='*60}")
    print(f"MIGRATION SUMMARY")
    print(f"{'='*60}")
    print(f"Total subscriptions: {len(subscriptions)}")
    print(f"Migrated: {migrated_count}")
    print(f"Already migrated (skipped): {skipped_count}")
    print(f"Errors: {len(errors)}")

    if errors:
        print(f"\nErrors encountered:")
        for error in errors:
            print(f"  - {error}")

    if dry_run:
        print(f"\n⚠️  DRY RUN - No changes were made")
        print(f"Run without --dry-run to apply changes")
    else:
        print(f"\n✅ Migration complete!")

    print(f"{'='*60}\n")

    # Close connection
    client.close()

    return migrated_count, skipped_count, len(errors)


async def verify_migration():
    """Verify migration was successful."""
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = client[settings.MONGODB_DB_NAME]

    total = await db.subscriptions.count_documents({})
    migrated = await db.subscriptions.count_documents({
        "postsGenerated": {"$exists": True},
        "postsLimit": {"$exists": True}
    })

    print(f"\nVerification:")
    print(f"  Total subscriptions: {total}")
    print(f"  Migrated: {migrated}")
    print(f"  Coverage: {(migrated/total*100):.1f}%")

    if migrated == total:
        print(f"  ✅ All subscriptions migrated successfully!")
    else:
        print(f"  ⚠️  {total - migrated} subscriptions not yet migrated")

    client.close()


def main():
    """Main entry point."""
    dry_run = "--dry-run" in sys.argv or "-n" in sys.argv
    verify_only = "--verify" in sys.argv

    if verify_only:
        asyncio.run(verify_migration())
        return

    try:
        migrated, skipped, errors = asyncio.run(migrate_subscriptions(dry_run=dry_run))

        # Exit code: 0 = success, 1 = errors
        sys.exit(0 if errors == 0 else 1)

    except KeyboardInterrupt:
        print("\n\nMigration cancelled by user")
        sys.exit(130)
    except Exception as e:
        print(f"\n\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
