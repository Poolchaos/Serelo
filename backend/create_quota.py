# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Create social media quota for user"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId
from datetime import datetime


async def create_quota():
    client = AsyncIOMotorClient('mongodb://mongodb:27017')
    db = client.serelo

    user_id = ObjectId('68eba7744c9b578b2bfddece')

    # Check subscription
    subscription = await db.subscriptions.find_one({
        'user_id': user_id,
        'status': {'$in': ['active', 'pending']}
    })

    if subscription:
        plan = subscription.get('plan_type', 'starter')
        print(f'Found subscription: {plan}')
    else:
        plan = 'starter'
        print(f'No subscription found, using: {plan}')

    # Plan limits for starter
    if plan == 'starter':
        max_accounts = 2
        max_posts = 10
    else:
        max_accounts = 0
        max_posts = 0

    # Count actual connected accounts
    actual_count = await db.connected_accounts.count_documents({'userId': user_id})

    # Create or update quota
    quota_doc = {
        'userId': user_id,
        'maxConnectedAccounts': max_accounts,
        'maxPostsPerMonth': max_posts,
        'maxAiImagesPerMonth': 0,
        'currentConnectedAccounts': actual_count,
        'connectedAccountsCount': actual_count,
        'postsPublishedThisMonth': 0,
        'aiImagesGeneratedThisMonth': 0,
        'lastResetAt': datetime.utcnow(),
        'createdAt': datetime.utcnow(),
        'updatedAt': datetime.utcnow()
    }

    result = await db.social_media_quotas.update_one(
        {'userId': user_id},
        {'$set': quota_doc},
        upsert=True
    )

    if result.upserted_id:
        print(f'✅ Created quota for {plan} plan')
    else:
        print(f'✅ Updated quota for {plan} plan')

    print(f'   Max accounts: {max_accounts}')
    print(f'   Current accounts: {actual_count}')
    print(f'   Max posts/month: {max_posts}')

    client.close()


asyncio.run(create_quota())
