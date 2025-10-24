# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Remove duplicate LinkedIn accounts for a user.
Keeps the most recently connected account.
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId


async def remove_duplicates():
    # Connect to MongoDB
    client = AsyncIOMotorClient('mongodb://mongodb:27017')
    db = client.serelo

    user_id = ObjectId('68eba7744c9b578b2bfddece')

    # Find all LinkedIn accounts for this user
    accounts = await db.connected_accounts.find({
        'userId': user_id,
        'platform': 'linkedin'
    }).to_list(None)

    print(f'Found {len(accounts)} LinkedIn account(s)')

    if len(accounts) > 1:
        # Sort by connection date (oldest first)
        accounts.sort(key=lambda x: x['connectedAt'])

        # Keep the most recent one
        keep = accounts[-1]
        remove_accounts = accounts[:-1]

        print(f'\nKeeping most recent account:')
        print(f'  - Account: {keep["accountName"]}')
        print(f'  - Connected at: {keep["connectedAt"]}')
        print(f'  - Account ID: {keep["accountId"]}')

        # Remove older duplicates
        remove_ids = [a['_id'] for a in remove_accounts]
        result = await db.connected_accounts.delete_many({'_id': {'$in': remove_ids}})

        print(f'\nRemoved {result.deleted_count} duplicate account(s):')
        for acc in remove_accounts:
            print(f'  - {acc["accountName"]} (connected at {acc["connectedAt"]})')

        print(f'\n✅ Cleanup complete!')
    else:
        print('No duplicates found.')

    client.close()


if __name__ == '__main__':
    asyncio.run(remove_duplicates())
