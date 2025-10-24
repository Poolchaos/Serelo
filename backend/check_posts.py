# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

import asyncio
import os
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime

MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://mongodb:27017")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "serelo_db")

async def main():
    client = AsyncIOMotorClient(MONGODB_URL)
    db = client[MONGODB_DB_NAME]

    count = await db.scheduled_posts.count_documents({})
    print(f"Total scheduled posts: {count}")

    posts = await db.scheduled_posts.find({}).limit(5).to_list(5)
    print("\nSample posts:")
    for i, post in enumerate(posts, 1):
        content = post.get("content", "No content")[:50]
        status = post.get("status", "unknown")
        scheduled = post.get("scheduled_for", "N/A")
        print(f"{i}. [{status}] {content}... (scheduled: {scheduled})")

    client.close()

if __name__ == "__main__":
    asyncio.run(main())
