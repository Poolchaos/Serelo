"""
Tests for scheduled post publishing endpoints.

Tests create, list, get, update, and cancel operations for scheduled posts.
"""

import pytest
from datetime import datetime, timedelta
from bson import ObjectId


@pytest.mark.asyncio
class TestScheduledPostCreation:
    """Tests for creating scheduled posts."""

    async def test_create_scheduled_post_success(self, authenticated_client, db, sample_user, mock_social_accounts):
        """Test successfully creating a scheduled post."""
        # Insert mock social accounts
        await db.social_accounts.insert_many([
            {
                "_id": ObjectId(),
                "user_id": sample_user["_id"],
                "platform": "linkedin",
                "account_name": "Test LinkedIn",
                "account_id": "linkedin_123",
                "access_token": "encrypted_token",
                "status": "active",
            },
            {
                "_id": ObjectId(),
                "user_id": sample_user["_id"],
                "platform": "facebook",
                "account_name": "Test Facebook",
                "account_id": "facebook_456",
                "access_token": "encrypted_token",
                "status": "active",
            }
        ])

        # Get account IDs
        accounts = await db.social_accounts.find({"user_id": sample_user["_id"]}).to_list(length=10)
        account_ids = [str(acc["_id"]) for acc in accounts]

        # Schedule post for 1 hour from now
        scheduled_time = (datetime.utcnow() + timedelta(hours=1)).isoformat()

        response = await authenticated_client.post(
            "/api/v1/social/schedule",
            json={
                "content": "This is a test post for LinkedIn and Facebook!",
                "accountIds": account_ids,
                "scheduledFor": scheduled_time,
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert data["content"] == "This is a test post for LinkedIn and Facebook!"
        assert data["status"] == "scheduled"
        assert len(data["accounts"]) == 2
        assert "id" in data

    async def test_create_scheduled_post_past_time(self, authenticated_client, db, sample_user, mock_social_accounts):
        """Test creating scheduled post with past time fails."""
        # Insert mock social account
        await db.social_accounts.insert_one({
            "_id": ObjectId(),
            "user_id": sample_user["_id"],
            "platform": "linkedin",
            "account_name": "Test LinkedIn",
            "account_id": "linkedin_123",
            "access_token": "encrypted_token",
            "status": "active",
        })

        accounts = await db.social_accounts.find({"user_id": sample_user["_id"]}).to_list(length=10)
        account_ids = [str(acc["_id"]) for acc in accounts]

        # Schedule post for 1 hour in the past
        past_time = (datetime.utcnow() - timedelta(hours=1)).isoformat()

        response = await authenticated_client.post(
            "/api/v1/social/schedule",
            json={
                "content": "This should fail",
                "accountIds": account_ids,
                "scheduledFor": past_time,
            }
        )

        assert response.status_code == 400
        assert "future" in response.json()["detail"].lower()

    async def test_create_scheduled_post_invalid_account(self, authenticated_client, db, sample_user):
        """Test creating scheduled post with invalid account ID fails."""
        # Use random ObjectId that doesn't exist
        fake_account_id = str(ObjectId())

        scheduled_time = (datetime.utcnow() + timedelta(hours=1)).isoformat()

        response = await authenticated_client.post(
            "/api/v1/social/schedule",
            json={
                "content": "This should fail",
                "accountIds": [fake_account_id],
                "scheduledFor": scheduled_time,
            }
        )

        assert response.status_code == 400
        assert "not found" in response.json()["detail"].lower()


@pytest.mark.asyncio
class TestScheduledPostListing:
    """Tests for listing scheduled posts."""

    async def test_list_scheduled_posts(self, authenticated_client, db, sample_user):
        """Test listing all scheduled posts for user."""
        # Insert test scheduled posts
        now = datetime.utcnow()
        await db.scheduled_posts.insert_many([
            {
                "_id": ObjectId(),
                "user_id": sample_user["_id"],
                "content": "Post 1",
                "account_ids": ["acc1"],
                "scheduled_for": now + timedelta(hours=1),
                "status": "scheduled",
                "publish_results": [],
                "created_at": now,
                "updated_at": now,
            },
            {
                "_id": ObjectId(),
                "user_id": sample_user["_id"],
                "content": "Post 2",
                "account_ids": ["acc2"],
                "scheduled_for": now + timedelta(hours=2),
                "status": "scheduled",
                "publish_results": [],
                "created_at": now,
                "updated_at": now,
            }
        ])

        response = await authenticated_client.get("/api/v1/social/schedule")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert data[0]["content"] == "Post 1"
        assert data[1]["content"] == "Post 2"

    async def test_list_scheduled_posts_with_status_filter(self, authenticated_client, db, sample_user):
        """Test filtering scheduled posts by status."""
        now = datetime.utcnow()
        await db.scheduled_posts.insert_many([
            {
                "_id": ObjectId(),
                "user_id": sample_user["_id"],
                "content": "Scheduled post",
                "account_ids": ["acc1"],
                "scheduled_for": now + timedelta(hours=1),
                "status": "scheduled",
                "publish_results": [],
                "created_at": now,
                "updated_at": now,
            },
            {
                "_id": ObjectId(),
                "user_id": sample_user["_id"],
                "content": "Published post",
                "account_ids": ["acc2"],
                "scheduled_for": now - timedelta(hours=1),
                "status": "published",
                "publish_results": [],
                "created_at": now,
                "updated_at": now,
                "published_at": now,
            }
        ])

        response = await authenticated_client.get("/api/v1/social/schedule?status=scheduled")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["status"] == "scheduled"


@pytest.mark.asyncio
class TestScheduledPostUpdate:
    """Tests for updating scheduled posts."""

    async def test_update_scheduled_post_time(self, authenticated_client, db, sample_user):
        """Test rescheduling a post to a new time."""
        now = datetime.utcnow()
        post_id = ObjectId()

        await db.scheduled_posts.insert_one({
            "_id": post_id,
            "user_id": sample_user["_id"],
            "content": "Test post",
            "account_ids": ["acc1"],
            "scheduled_for": now + timedelta(hours=1),
            "status": "scheduled",
            "publish_results": [],
            "created_at": now,
            "updated_at": now,
        })

        new_time = (now + timedelta(hours=3)).isoformat()

        response = await authenticated_client.put(
            f"/api/v1/social/schedule/{str(post_id)}",
            json={"scheduledFor": new_time}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["scheduledFor"] == new_time

    async def test_update_published_post_fails(self, authenticated_client, db, sample_user):
        """Test updating a published post fails."""
        now = datetime.utcnow()
        post_id = ObjectId()

        await db.scheduled_posts.insert_one({
            "_id": post_id,
            "user_id": sample_user["_id"],
            "content": "Test post",
            "account_ids": ["acc1"],
            "scheduled_for": now - timedelta(hours=1),
            "status": "published",
            "publish_results": [],
            "created_at": now,
            "updated_at": now,
            "published_at": now,
        })

        new_time = (now + timedelta(hours=3)).isoformat()

        response = await authenticated_client.put(
            f"/api/v1/social/schedule/{str(post_id)}",
            json={"scheduledFor": new_time}
        )

        assert response.status_code == 400
        assert "cannot update" in response.json()["detail"].lower()


@pytest.mark.asyncio
class TestScheduledPostCancellation:
    """Tests for cancelling scheduled posts."""

    async def test_cancel_scheduled_post(self, authenticated_client, db, sample_user):
        """Test cancelling a scheduled post."""
        now = datetime.utcnow()
        post_id = ObjectId()

        await db.scheduled_posts.insert_one({
            "_id": post_id,
            "user_id": sample_user["_id"],
            "content": "Test post",
            "account_ids": ["acc1"],
            "scheduled_for": now + timedelta(hours=1),
            "status": "scheduled",
            "publish_results": [],
            "created_at": now,
            "updated_at": now,
        })

        response = await authenticated_client.delete(f"/api/v1/social/schedule/{str(post_id)}")

        assert response.status_code == 200
        assert response.json()["success"] is True

        # Verify status changed
        post = await db.scheduled_posts.find_one({"_id": post_id})
        assert post["status"] == "cancelled"
        assert post["cancelled_at"] is not None

    async def test_cancel_published_post_fails(self, authenticated_client, db, sample_user):
        """Test cancelling a published post fails."""
        now = datetime.utcnow()
        post_id = ObjectId()

        await db.scheduled_posts.insert_one({
            "_id": post_id,
            "user_id": sample_user["_id"],
            "content": "Test post",
            "account_ids": ["acc1"],
            "scheduled_for": now - timedelta(hours=1),
            "status": "published",
            "publish_results": [],
            "created_at": now,
            "updated_at": now,
            "published_at": now,
        })

        response = await authenticated_client.delete(f"/api/v1/social/schedule/{str(post_id)}")

        assert response.status_code == 400
        assert "cannot cancel" in response.json()["detail"].lower()
