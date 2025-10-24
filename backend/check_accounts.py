# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Check all connected accounts in database"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient


async def check():
    client = AsyncIOMotorClient('mongodb://mongodb:27017')
    db = client.serelo

    accounts = await db.connected_accounts.find({}).to_list(None)
    print(f'Total accounts: {len(accounts)}')

    for acc in accounts:
        print(f'  - {acc.get("accountName", "Unknown")} ({acc.get("platform", "?")})')
        print(f'    User ID: {acc.get("userId", "?")}')
        print(f'    Account ID: {acc.get("accountId", "?")}')
        print(f'    Connected at: {acc.get("connectedAt", "?")}')
        print()

    client.close()


asyncio.run(check())
