#!/usr/bin/env python3
"""Fix cancelled subscription status."""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient

async def fix_subscription():
    client = AsyncIOMotorClient('mongodb://mongo:27017')
    db = client.serelo_db

    # Find all subscriptions with cancelled status
    cancelled_subs = await db.subscriptions.find({'status': 'cancelled'}).to_list(None)
    print(f"Found {len(cancelled_subs)} cancelled subscriptions")

    for sub in cancelled_subs:
        print(f"  - User: {sub.get('user_id')}, Plan: {sub.get('plan_type')}, Status: {sub.get('status')}")

    # Update Enterprise subscriptions to active
    result = await db.subscriptions.update_many(
        {'status': 'cancelled', 'plan_type': 'ENTERPRISE'},
        {'$set': {'status': 'active', 'cancelled_at': None}}
    )
    print(f"\nUpdated {result.modified_count} Enterprise subscriptions to active")

    await client.close()

if __name__ == '__main__':
    asyncio.run(fix_subscription())
