# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Reset social media quota count"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId


async def reset_quota():
    client = AsyncIOMotorClient('mongodb://mongodb:27017')
    db = client.serelo

    user_id = ObjectId('68eba7744c9b578b2bfddece')

    # Count actual connected accounts
    actual_count = await db.connected_accounts.count_documents({'userId': user_id})

    print(f'Actual connected accounts: {actual_count}')

    # Update quota to match reality
    result = await db.social_media_quotas.update_one(
        {'userId': user_id},
        {
            '$set': {
                'currentConnectedAccounts': actual_count,
                'connectedAccountsCount': actual_count
            }
        }
    )

    if result.matched_count > 0:
        print(f'✅ Updated quota - set count to {actual_count}')
    else:
        print('⚠️ No quota found for this user')

    # Show updated quota
    quota = await db.social_media_quotas.find_one({'userId': user_id})
    if quota:
        print(f'\nUpdated quota:')
        print(f'  Current accounts: {quota.get("currentConnectedAccounts", 0)}')
        print(f'  Max accounts: {quota.get("maxConnectedAccounts")}')

    client.close()


asyncio.run(reset_quota())
