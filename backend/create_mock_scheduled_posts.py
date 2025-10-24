# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Create mock scheduled posts for testing the calendar UI.

This script creates sample scheduled posts in the database so you can test
the calendar features without needing approved Facebook permissions.

Usage:
    python create_mock_scheduled_posts.py
"""

import asyncio
import os
from datetime import datetime, timedelta
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId

# Database connection
MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "serelo_db")


async def create_mock_posts(user_id: str):
    """Create mock scheduled posts for a user."""
    client = AsyncIOMotorClient(MONGODB_URL)
    db = client[MONGODB_DB_NAME]

    try:
        # Clear existing test posts
        print("Clearing existing mock posts...")
        await db.scheduled_posts.delete_many({"content": {"$regex": "^\\[MOCK\\]"}})

        # Create mock social accounts if they don't exist
        linkedin_account = await db.social_accounts.find_one({
            "user_id": ObjectId(user_id),
            "platform": "linkedin"
        })

        if not linkedin_account:
            print("Creating mock LinkedIn account...")
            linkedin_result = await db.social_accounts.insert_one({
                "user_id": ObjectId(user_id),
                "platform": "linkedin",
                "account_id": "mock-linkedin-123",
                "account_name": "John Doe (Mock)",
                "account_type": "personal",
                "profile_image_url": "https://ui-avatars.com/api/?name=John+Doe&background=0A66C2&color=fff",
                "status": "active",
                "scopes": ["openid", "profile", "w_member_social"],
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
            })
            linkedin_account_id = str(linkedin_result.inserted_id)
        else:
            linkedin_account_id = str(linkedin_account["_id"])

        facebook_account = await db.social_accounts.find_one({
            "user_id": ObjectId(user_id),
            "platform": "facebook"
        })

        if not facebook_account:
            print("Creating mock Facebook account...")
            facebook_result = await db.social_accounts.insert_one({
                "user_id": ObjectId(user_id),
                "platform": "facebook",
                "account_id": "mock-facebook-456",
                "account_name": "My Business Page (Mock)",
                "account_type": "page",
                "profile_image_url": "https://ui-avatars.com/api/?name=Business&background=1877F2&color=fff",
                "status": "active",
                "scopes": ["public_profile", "email"],
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
            })
            facebook_account_id = str(facebook_result.inserted_id)
        else:
            facebook_account_id = str(facebook_account["_id"])

        print(f"Mock accounts ready:")
        print(f"  - LinkedIn: {linkedin_account_id}")
        print(f"  - Facebook: {facebook_account_id}")

        # Create scheduled posts for the next 30 days
        # Start from tomorrow at 9 AM to ensure all posts are in the future
        base_date = datetime.utcnow().replace(hour=9, minute=0, second=0, microsecond=0) + timedelta(days=1)
        posts = []

        post_templates = [
            {
                "title": "Product Launch Announcement",
                "content": "[MOCK] 🚀 Exciting news! We're launching our new product next week. Stay tuned for updates! #ProductLaunch #Innovation",
                "platforms": ["linkedin", "facebook"],
            },
            {
                "title": "Weekly Tips",
                "content": "[MOCK] 💡 Tip of the week: Consistency is key in content marketing. Plan ahead with our scheduling tool! #MarketingTips",
                "platforms": ["linkedin"],
            },
            {
                "title": "Customer Success Story",
                "content": "[MOCK] ⭐ Customer Spotlight: How @Company increased engagement by 300% using our platform. Read the full story! #Success",
                "platforms": ["facebook"],
            },
            {
                "title": "Industry Insights",
                "content": "[MOCK] 📊 Latest industry report shows 75% of marketers prioritize social media scheduling. Are you ready? #Marketing #SocialMedia",
                "platforms": ["linkedin", "facebook"],
            },
            {
                "title": "Behind the Scenes",
                "content": "[MOCK] 🎬 Behind the scenes at our office! Our team is working hard to bring you the best features. #TeamWork #Culture",
                "platforms": ["facebook"],
            },
        ]

        # Create posts for various dates
        for i in range(20):  # 20 posts over the next 30 days
            template = post_templates[i % len(post_templates)]

            # Random day in the next 30 days
            days_ahead = (i * 1.5) % 30
            # Random hour (9 AM to 5 PM)
            hour = 9 + (i % 8)

            scheduled_time = base_date + timedelta(days=days_ahead, hours=hour)

            # Determine account IDs based on platforms
            account_ids = []
            if "linkedin" in template["platforms"]:
                account_ids.append(linkedin_account_id)
            if "facebook" in template["platforms"]:
                account_ids.append(facebook_account_id)

            # Determine status (all scheduled for future posts)
            # We'll create a few "published" posts dated in the past
            if i < 2:
                # Create past published posts (yesterday and 2 days ago)
                scheduled_time = base_date - timedelta(days=i+1)
                post_status = "published"
                published_at = scheduled_time + timedelta(minutes=5)
                publish_results = [
                    {
                        "accountId": acc_id,
                        "platform": "linkedin" if "linkedin" in template["platforms"] else "facebook",
                        "success": True,
                        "platformPostId": f"mock-post-{i}-{acc_id[:8]}",
                        "publishedAt": published_at.isoformat(),
                    }
                    for acc_id in account_ids
                ]
            elif i == 2:
                # Create one failed post from yesterday
                scheduled_time = base_date - timedelta(days=1, hours=3)
                post_status = "failed"
                publish_results = [
                    {
                        "accountId": acc_id,
                        "platform": "linkedin" if "linkedin" in template["platforms"] else "facebook",
                        "success": True,
                        "platformPostId": f"mock-post-{i}-{acc_id[:8]}",
                        "publishedAt": published_at.isoformat(),
                    }
                    for acc_id in account_ids
                ]
            elif i == 2:
                scheduled_time = base_date - timedelta(days=1, hours=3)
                post_status = "failed"
                publish_results = [
                    {
                        "accountId": acc_id,
                        "platform": "linkedin" if "linkedin" in template["platforms"] else "facebook",
                        "success": False,
                        "error": "Mock API error - token expired",
                    }
                    for acc_id in account_ids
                ]
                published_at = None
            else:
                # All other posts are scheduled for the future
                post_status = "scheduled"
                publish_results = []
                published_at = None

            post = {
                "user_id": ObjectId(user_id),
                "content": template["content"],
                "account_ids": account_ids,
                "scheduled_for": scheduled_time,
                "status": post_status,
                "publish_results": publish_results,
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
            }

            if published_at:
                post["published_at"] = published_at

            posts.append(post)

        # Insert all posts
        if posts:
            result = await db.scheduled_posts.insert_many(posts)
            print(f"\n✅ Created {len(result.inserted_ids)} mock scheduled posts!")
            print(f"   - {sum(1 for p in posts if p['status'] == 'scheduled')} scheduled")
            print(f"   - {sum(1 for p in posts if p['status'] == 'published')} published")
            print(f"   - {sum(1 for p in posts if p['status'] == 'failed')} failed")
            print("\n🎉 You can now view them in the calendar at http://localhost:3000/calendar")

    finally:
        client.close()


async def get_most_recent_user_id() -> str:
    """Get the most recently created user ID from the database."""
    client = AsyncIOMotorClient(MONGODB_URL)
    db = client[MONGODB_DB_NAME]

    try:
        # Get most recently created user (likely the one you're using)
        user = await db.users.find_one({}, sort=[("_id", -1)])
        if not user:
            raise ValueError("No users found in database. Please register a user first.")
        return str(user["_id"])
    finally:
        client.close()


async def main():
    """Main entry point."""
    print("Mock Scheduled Posts Creator")
    print("=" * 50)
    print()

    # Auto-detect most recent user (likely currently logged in)
    try:
        user_id = await get_most_recent_user_id()
        print(f"Using most recent user ID: {user_id}")

        # Also show user email
        client = AsyncIOMotorClient(MONGODB_URL)
        db = client[MONGODB_DB_NAME]
        user = await db.users.find_one({"_id": ObjectId(user_id)})
        if user:
            print(f"User email: {user.get('email', 'unknown')}")
        client.close()
        print()
    except ValueError as e:
        print(f"❌ {e}")
        return

    await create_mock_posts(user_id)
if __name__ == "__main__":
    asyncio.run(main())
