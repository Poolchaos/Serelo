# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Tests for calendar API endpoints and scheduled post retrieval.

Tests the GET /api/v1/social/schedule endpoint with various filters.
"""

import pytest
from datetime import datetime, timedelta
from bson import ObjectId


@pytest.mark.asyncio
class TestCalendarPostRetrieval:
    """Tests for retrieving scheduled posts for calendar view."""

    async def test_get_scheduled_posts_success(self, authenticated_client, db, sample_user):
        """Test successfully retrieving scheduled posts."""
        # Create mock social accounts
        linkedin_account = await db.social_accounts.insert_one({
            "user_id": sample_user["_id"],
            "platform": "linkedin",
            "account_name": "Test LinkedIn",
            "account_id": "linkedin_123",
            "access_token": "encrypted_token",
            "status": "active",
        })

        facebook_account = await db.social_accounts.insert_one({
            "user_id": sample_user["_id"],
            "platform": "facebook",
            "account_name": "Test Facebook Page",
            "account_id": "facebook_456",
            "access_token": "encrypted_token",
            "status": "active",
        })

        # Create scheduled posts
        base_time = datetime.utcnow()
        posts_data = [
            {
                "user_id": sample_user["_id"],
                "content": "Post 1 - LinkedIn only",
                "account_ids": [str(linkedin_account.inserted_id)],
                "scheduled_for": base_time + timedelta(days=1),
                "status": "scheduled",
                "publish_results": [],
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
            },
            {
                "user_id": sample_user["_id"],
                "content": "Post 2 - Facebook only",
                "account_ids": [str(facebook_account.inserted_id)],
                "scheduled_for": base_time + timedelta(days=2),
                "status": "scheduled",
                "publish_results": [],
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
            },
            {
                "user_id": sample_user["_id"],
                "content": "Post 3 - Both platforms",
                "account_ids": [str(linkedin_account.inserted_id), str(facebook_account.inserted_id)],
                "scheduled_for": base_time + timedelta(days=3),
                "status": "scheduled",
                "publish_results": [],
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
            },
        ]

        await db.scheduled_posts.insert_many(posts_data)

        # Fetch all posts
        response = await authenticated_client.get("/api/v1/social/schedule")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 3
        assert all("id" in post for post in data)
        assert all("content" in post for post in data)
        assert all("scheduledFor" in post for post in data)
        assert all("accounts" in post for post in data)

    async def test_get_scheduled_posts_with_date_filter(self, authenticated_client, db, sample_user):
        """Test retrieving posts with date range filter."""
        # Create mock account
        account = await db.social_accounts.insert_one({
            "user_id": sample_user["_id"],
            "platform": "linkedin",
            "account_name": "Test LinkedIn",
            "account_id": "linkedin_123",
            "access_token": "encrypted_token",
            "status": "active",
        })

        # Create posts at different times
        base_time = datetime.utcnow()
        posts_data = [
            {
                "user_id": sample_user["_id"],
                "content": "Post in range",
                "account_ids": [str(account.inserted_id)],
                "scheduled_for": base_time + timedelta(days=5),
                "status": "scheduled",
                "publish_results": [],
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
            },
            {
                "user_id": sample_user["_id"],
                "content": "Post out of range",
                "account_ids": [str(account.inserted_id)],
                "scheduled_for": base_time + timedelta(days=35),
                "status": "scheduled",
                "publish_results": [],
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
            },
        ]

        await db.scheduled_posts.insert_many(posts_data)

        # Query with date range (next 30 days)
        date_from = base_time.isoformat()
        date_to = (base_time + timedelta(days=30)).isoformat()

        response = await authenticated_client.get(
            f"/api/v1/social/schedule?dateFrom={date_from}&dateTo={date_to}"
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert "Post in range" in data[0]["content"]

    async def test_get_scheduled_posts_with_platform_filter(self, authenticated_client, db, sample_user):
        """Test retrieving posts filtered by platform."""
        # Create accounts
        linkedin_account = await db.social_accounts.insert_one({
            "user_id": sample_user["_id"],
            "platform": "linkedin",
            "account_name": "Test LinkedIn",
            "account_id": "linkedin_123",
            "access_token": "encrypted_token",
            "status": "active",
        })

        facebook_account = await db.social_accounts.insert_one({
            "user_id": sample_user["_id"],
            "platform": "facebook",
            "account_name": "Test Facebook",
            "account_id": "facebook_456",
            "access_token": "encrypted_token",
            "status": "active",
        })

        # Create posts
        base_time = datetime.utcnow()
        posts_data = [
            {
                "user_id": sample_user["_id"],
                "content": "LinkedIn post",
                "account_ids": [str(linkedin_account.inserted_id)],
                "scheduled_for": base_time + timedelta(days=1),
                "status": "scheduled",
                "publish_results": [],
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
            },
            {
                "user_id": sample_user["_id"],
                "content": "Facebook post",
                "account_ids": [str(facebook_account.inserted_id)],
                "scheduled_for": base_time + timedelta(days=2),
                "status": "scheduled",
                "publish_results": [],
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
            },
        ]

        await db.scheduled_posts.insert_many(posts_data)

        # Filter by LinkedIn
        response = await authenticated_client.get("/api/v1/social/schedule?platform=linkedin")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert "LinkedIn post" in data[0]["content"]
        assert data[0]["accounts"][0]["platform"] == "linkedin"

    async def test_get_scheduled_posts_with_status_filter(self, authenticated_client, db, sample_user):
        """Test retrieving posts filtered by status."""
        # Create account
        account = await db.social_accounts.insert_one({
            "user_id": sample_user["_id"],
            "platform": "linkedin",
            "account_name": "Test LinkedIn",
            "account_id": "linkedin_123",
            "access_token": "encrypted_token",
            "status": "active",
        })

        # Create posts with different statuses
        base_time = datetime.utcnow()
        posts_data = [
            {
                "user_id": sample_user["_id"],
                "content": "Scheduled post",
                "account_ids": [str(account.inserted_id)],
                "scheduled_for": base_time + timedelta(days=1),
                "status": "scheduled",
                "publish_results": [],
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
            },
            {
                "user_id": sample_user["_id"],
                "content": "Published post",
                "account_ids": [str(account.inserted_id)],
                "scheduled_for": base_time - timedelta(days=1),
                "status": "published",
                "publish_results": [],
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
                "published_at": base_time - timedelta(hours=23),
            },
            {
                "user_id": sample_user["_id"],
                "content": "Failed post",
                "account_ids": [str(account.inserted_id)],
                "scheduled_for": base_time - timedelta(hours=2),
                "status": "failed",
                "publish_results": [],
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
                "error_message": "Token expired",
            },
        ]

        await db.scheduled_posts.insert_many(posts_data)

        # Filter by scheduled status
        response = await authenticated_client.get("/api/v1/social/schedule?status=scheduled")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["status"] == "scheduled"
        assert "Scheduled post" in data[0]["content"]

    async def test_get_scheduled_posts_empty_result(self, authenticated_client, db, sample_user):
        """Test retrieving posts when none exist."""
        response = await authenticated_client.get("/api/v1/social/schedule")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 0

    async def test_get_scheduled_posts_user_isolation(self, authenticated_client, db, sample_user):
        """Test that users only see their own posts."""
        # Create another user
        other_user = await db.users.insert_one({
            "email": "other@example.com",
            "hashed_password": "hashedpw",
            "plan": "free",
        })

        # Create account for other user
        other_account = await db.social_accounts.insert_one({
            "user_id": other_user.inserted_id,
            "platform": "linkedin",
            "account_name": "Other LinkedIn",
            "account_id": "linkedin_999",
            "access_token": "encrypted_token",
            "status": "active",
        })

        # Create post for other user
        await db.scheduled_posts.insert_one({
            "user_id": other_user.inserted_id,
            "content": "Other user's post",
            "account_ids": [str(other_account.inserted_id)],
            "scheduled_for": datetime.utcnow() + timedelta(days=1),
            "status": "scheduled",
            "publish_results": [],
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        })

        # Create account for sample_user
        my_account = await db.social_accounts.insert_one({
            "user_id": sample_user["_id"],
            "platform": "linkedin",
            "account_name": "My LinkedIn",
            "account_id": "linkedin_123",
            "access_token": "encrypted_token",
            "status": "active",
        })

        # Create post for sample_user
        await db.scheduled_posts.insert_one({
            "user_id": sample_user["_id"],
            "content": "My post",
            "account_ids": [str(my_account.inserted_id)],
            "scheduled_for": datetime.utcnow() + timedelta(days=1),
            "status": "scheduled",
            "publish_results": [],
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        })

        # Fetch posts as sample_user
        response = await authenticated_client.get("/api/v1/social/schedule")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert "My post" in data[0]["content"]
        assert "Other user's post" not in str(data)

    async def test_get_scheduled_posts_sorting(self, authenticated_client, db, sample_user):
        """Test that posts are returned sorted by scheduled time."""
        # Create account
        account = await db.social_accounts.insert_one({
            "user_id": sample_user["_id"],
            "platform": "linkedin",
            "account_name": "Test LinkedIn",
            "account_id": "linkedin_123",
            "access_token": "encrypted_token",
            "status": "active",
        })

        # Create posts in random order
        base_time = datetime.utcnow()
        posts_data = [
            {
                "user_id": sample_user["_id"],
                "content": "Post 3 (latest)",
                "account_ids": [str(account.inserted_id)],
                "scheduled_for": base_time + timedelta(days=3),
                "status": "scheduled",
                "publish_results": [],
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
            },
            {
                "user_id": sample_user["_id"],
                "content": "Post 1 (earliest)",
                "account_ids": [str(account.inserted_id)],
                "scheduled_for": base_time + timedelta(days=1),
                "status": "scheduled",
                "publish_results": [],
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
            },
            {
                "user_id": sample_user["_id"],
                "content": "Post 2 (middle)",
                "account_ids": [str(account.inserted_id)],
                "scheduled_for": base_time + timedelta(days=2),
                "status": "scheduled",
                "publish_results": [],
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
            },
        ]

        await db.scheduled_posts.insert_many(posts_data)

        # Fetch posts
        response = await authenticated_client.get("/api/v1/social/schedule")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 3
        # Should be sorted by scheduled_for ascending
        assert "Post 1 (earliest)" in data[0]["content"]
        assert "Post 2 (middle)" in data[1]["content"]
        assert "Post 3 (latest)" in data[2]["content"]

    async def test_get_scheduled_posts_with_account_details(self, authenticated_client, db, sample_user):
        """Test that account details are properly populated."""
        # Create account with profile image
        account = await db.social_accounts.insert_one({
            "user_id": sample_user["_id"],
            "platform": "linkedin",
            "account_name": "John Doe",
            "account_id": "linkedin_123",
            "profile_image_url": "https://example.com/avatar.jpg",
            "access_token": "encrypted_token",
            "status": "active",
        })

        # Create post
        await db.scheduled_posts.insert_one({
            "user_id": sample_user["_id"],
            "content": "Test post",
            "account_ids": [str(account.inserted_id)],
            "scheduled_for": datetime.utcnow() + timedelta(days=1),
            "status": "scheduled",
            "publish_results": [],
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        })

        # Fetch posts
        response = await authenticated_client.get("/api/v1/social/schedule")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1

        post = data[0]
        assert len(post["accounts"]) == 1

        account_data = post["accounts"][0]
        assert account_data["platform"] == "linkedin"
        assert account_data["account_name"] == "John Doe"
        assert account_data["profile_image_url"] == "https://example.com/avatar.jpg"
        assert "id" in account_data

