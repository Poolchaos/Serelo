# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Check quota in database"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId


async def check():
    client = AsyncIOMotorClient('mongodb://mongodb:27017')
    db = client.serelo

    quota = await db.social_media_quotas.find_one({'userId': ObjectId('68eba7744c9b578b2bfddece')})

    if quota:
        print('Quota Document:')
        print(f'  Max Connected Accounts: {quota.get("maxConnectedAccounts")}')
        print(f'  Max Posts Per Month: {quota.get("maxPostsPerMonth")}')
        print(f'  Max AI Images Per Month: {quota.get("maxAiImagesPerMonth")}')
        print(f'  Current Connected: {quota.get("currentConnectedAccounts", 0)}')
        print(f'  Posts Published This Month: {quota.get("postsPublishedThisMonth", 0)}')
        print(f'  Plan: {quota.get("plan", "unknown")}')
    else:
        print('No quota found for this user')

    client.close()


asyncio.run(check())
