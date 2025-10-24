# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Delete quota record"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId


async def delete():
    client = AsyncIOMotorClient('mongodb://mongodb:27017')
    db = client.serelo

    result = await db.social_media_quotas.delete_many({'userId': ObjectId('68eba7744c9b578b2bfddece')})
    print(f'Deleted {result.deleted_count} camelCase quota records')

    result2 = await db.social_media_quotas.delete_many({'user_id': ObjectId('68eba7744c9b578b2bfddece')})
    print(f'Deleted {result2.deleted_count} snake_case quota records')

    client.close()


asyncio.run(delete())
