#!/usr/bin/env python3
# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Update Subscription Plan Limits to Match PLAN_DEFINITIONS

This script updates all existing subscriptions to have the correct word limits
based on their plan_type, matching the PLAN_DEFINITIONS in billing.py.

Usage:
    python update_plan_limits.py

Or from Docker:
    docker exec serelo_api python update_plan_limits.py
"""

import asyncio
import sys
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime

# Import PLAN_DEFINITIONS
from app.models.billing import PLAN_DEFINITIONS
from app.schemas.billing import PlanType

async def update_subscription_limits():
    """Update all subscriptions with correct word limits based on plan type."""

    # Connect to MongoDB
    client = AsyncIOMotorClient("mongodb://mongodb:27017")
    db = client.serelo_db
    subscriptions_collection = db.subscriptions

    print("=" * 60)
    print("UPDATING SUBSCRIPTION PLAN LIMITS")
    print("=" * 60)
    print()

    # Get all subscriptions
    cursor = subscriptions_collection.find({})
    subscriptions = await cursor.to_list(length=None)

    print(f"Found {len(subscriptions)} subscriptions to check")
    print()

    updated_count = 0
    skipped_count = 0
    error_count = 0

    for sub in subscriptions:
        plan_type = sub.get('plan_type')
        current_limit = sub.get('words_limit')
        subscription_id = sub.get('_id')

        # Get correct limit from PLAN_DEFINITIONS
        if plan_type not in PLAN_DEFINITIONS:
            print(f"❌ Unknown plan type: {plan_type} for subscription {subscription_id}")
            error_count += 1
            continue

        plan_def = PLAN_DEFINITIONS[plan_type]
        correct_limit = plan_def['word_limit']

        # Check if update needed
        if current_limit == correct_limit:
            print(f"✓ Subscription {subscription_id} ({plan_type}): Already correct ({correct_limit} words)")
            skipped_count += 1
            continue

        # Update the subscription
        try:
            result = await subscriptions_collection.update_one(
                {'_id': subscription_id},
                {
                    '$set': {
                        'words_limit': correct_limit,
                        'updated_at': datetime.utcnow()
                    }
                }
            )

            if result.modified_count > 0:
                print(f"✅ Updated subscription {subscription_id} ({plan_type})")
                print(f"   {current_limit:,} words → {correct_limit:,} words")
                updated_count += 1
            else:
                print(f"⚠️  No changes made to subscription {subscription_id}")
                skipped_count += 1

        except Exception as e:
            print(f"❌ Error updating subscription {subscription_id}: {e}")
            error_count += 1

    print()
    print("=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Total subscriptions: {len(subscriptions)}")
    print(f"✅ Updated: {updated_count}")
    print(f"✓ Already correct: {skipped_count}")
    print(f"❌ Errors: {error_count}")
    print()

    # Show current PLAN_DEFINITIONS for reference
    print("=" * 60)
    print("CURRENT PLAN DEFINITIONS")
    print("=" * 60)
    for plan_type, plan_info in PLAN_DEFINITIONS.items():
        word_limit = plan_info['word_limit']
        limit_display = "Unlimited" if word_limit == -1 else f"{word_limit:,} words"
        price = plan_info.get('price')
        price_display = "Contact Sales" if price is None else f"R{price}"

        print(f"{plan_info['name']:12} ({plan_type:10}): {limit_display:20} - {price_display}")
    print()

    client.close()

    return updated_count, skipped_count, error_count


if __name__ == "__main__":
    try:
        updated, skipped, errors = asyncio.run(update_subscription_limits())

        if errors > 0:
            sys.exit(1)
        else:
            print("✅ Migration completed successfully!")
            sys.exit(0)

    except Exception as e:
        print(f"❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
