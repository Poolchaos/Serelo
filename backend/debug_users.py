# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

import asyncio
import os
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId

MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://mongodb:27017")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "serelo_db")

async def main():
    client = AsyncIOMotorClient(MONGODB_URL)
    db = client[MONGODB_DB_NAME]

    # Get all users
    users = await db.users.find({}).to_list(100)
    print(f"Total users: {len(users)}")
    for user in users:
        print(f"  - {user['_id']}: {user.get('email', 'no email')}")

    print()

    # Get scheduled posts
    posts = await db.scheduled_posts.find({}).to_list(100)
    print(f"Total scheduled posts: {len(posts)}")

    # Group by user_id
    user_posts = {}
    for post in posts:
        user_id = str(post.get('user_id', 'unknown'))
        if user_id not in user_posts:
            user_posts[user_id] = 0
        user_posts[user_id] += 1

    print("\nPosts by user:")
    for user_id, count in user_posts.items():
        print(f"  - {user_id}: {count} posts")

    client.close()

if __name__ == "__main__":
    asyncio.run(main())
