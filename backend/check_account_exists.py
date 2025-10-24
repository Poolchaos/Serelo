# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Check if account exists"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId


async def check():
    client = AsyncIOMotorClient('mongodb://mongodb:27017')
    db = client.serelo

    account_id = "68f0fb44c92992ead866c23c"

    # Try to find by _id as ObjectId
    account = await db.connected_accounts.find_one({'_id': ObjectId(account_id)})

    if account:
        print(f'Found account:')
        print(f'  ID: {account["_id"]}')
        print(f'  Name: {account.get("accountName")}')
        print(f'  Platform: {account.get("platform")}')
        print(f'  User ID: {account.get("userId")}')
        print(f'  Status: {account.get("status")}')
    else:
        print(f'No account found with _id: {account_id}')

        # Check all accounts
        all_accounts = await db.connected_accounts.find({}).to_list(None)
        print(f'\nAll accounts in database: {len(all_accounts)}')
        for acc in all_accounts:
            print(f'  - {acc["_id"]} | {acc.get("accountName")} | {acc.get("platform")}')

    client.close()


asyncio.run(check())
