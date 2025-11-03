# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Reset posts used for test account"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId


async def reset_posts_quota():
    """Reset posts_used to 0 for test account"""
    client = AsyncIOMotorClient('mongodb://mongodb:27017')
    db = client.serelo

    # Find user by email (test account)
    user = await db.users.find_one({'email': 'test@example.com'})

    if not user:
        print('⚠️ Test user not found')
        client.close()
        return

    user_id = user['_id']
    print(f'Found user: {user["email"]} (ID: {user_id})')

    # Find their subscription
    subscription = await db.subscriptions.find_one({'user_id': user_id})

    if not subscription:
        print('⚠️ No subscription found for this user')
        client.close()
        return

    print(f'\nCurrent subscription:')
    print(f'  Plan: {subscription.get("plan_type")}')
    print(f'  Posts used: {subscription.get("posts_used")}/{subscription.get("posts_limit")}')

    # Reset posts_used to 0
    result = await db.subscriptions.update_one(
        {'user_id': user_id},
        {
            '$set': {
                'posts_used': 0
            }
        }
    )

    if result.matched_count > 0:
        print(f'\n✅ Reset posts_used to 0')

        # Show updated subscription
        updated_sub = await db.subscriptions.find_one({'user_id': user_id})
        print(f'\nUpdated subscription:')
        print(f'  Plan: {updated_sub.get("plan_type")}')
        print(f'  Posts used: {updated_sub.get("posts_used")}/{updated_sub.get("posts_limit")}')
        print(f'  Posts remaining: {updated_sub.get("posts_limit") - updated_sub.get("posts_used")}')
    else:
        print('⚠️ Failed to update subscription')

    client.close()


if __name__ == '__main__':
    asyncio.run(reset_posts_quota())
