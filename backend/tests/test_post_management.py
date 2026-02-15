# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Tests for Post Management API endpoints (Release 0.6).

Tests cover:
- Update post (PUT /posts/{id})
- Delete post (DELETE /posts/{id})
- Update status (PATCH /posts/{id}/status)
- Regenerate post (POST /posts/{id}/regenerate)
- Get versions (GET /posts/{id}/versions)
"""
import pytest
import pytest_asyncio
from unittest.mock import patch, MagicMock
from bson import ObjectId


@pytest_asyncio.fixture
async def generated_post(authenticated_client, test_project, test_db):
    """Create a generated post for testing."""
    from app.models.post import PostStatus
    from datetime import datetime
    from app.core.security import decode_token

    # Get user_id from authenticated client's JWT token
    auth_header = authenticated_client.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise Exception("No authentication token found")

    token = auth_header[7:]  # Remove "Bearer " prefix
    payload = decode_token(token)
    if not payload:
        raise Exception("Invalid token")

    user_id = ObjectId(payload["sub"])

    # Create active subscription for Pro plan (required for regenerate tests)
    await test_db.subscriptions.insert_one({
        "user_id": user_id,
        "plan_type": "pro",
        "status": "active",
        "createdAt": datetime.utcnow()
    })

    post_doc = {
        "projectId": ObjectId(test_project["id"]),
        "userId": user_id,
        "status": PostStatus.GENERATED.value,
        "title": "Original Test Post",
        "slug": "original-test-post",
        "bodyMd": "# Original Content\n\nThis is the original body.",
        "wordCount": 6,
        "generationConfig": {
            "topic": "Test Topic",
            "sourceIds": [],  # Empty array - sources validation would fail otherwise
            "voice": "Professional",
            "customInstructions": None,
        },
        "seoMetadata": {
            "seoTitle": "Original SEO Title",
            "metaDescription": "Original description",
            "urlSlug": "original-test-post",
        },
        "contentBlocks": [],
        "versions": [],
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "deletedAt": None,
    }

    result = await test_db.posts.insert_one(post_doc)

    return {
        "id": str(result.inserted_id),
        "user_id": user_id,
        **post_doc,
    }


# ============================================================================
# UPDATE POST TESTS
# ============================================================================

@pytest.mark.asyncio
async def test_update_post_success(authenticated_client, generated_post, test_db):
    """Test successful post update creates version snapshot."""
    response = await authenticated_client.put(
        f"/api/v1/posts/{generated_post['id']}",
        json={
            "title": "Updated Title",
            "bodyMd": "# Updated Content\n\nThis is the updated body with more words.",
            "seoMetadata": {
                "seoTitle": "Updated SEO Title",
                "metaDescription": "Updated description",
                "urlSlug": "updated-test-post",
            },
        },
    )

    assert response.status_code == 200
    data = response.json()

    # Check updated fields
    assert data["title"] == "Updated Title"
    assert "Updated Content" in data["bodyMd"]
    assert data["wordCount"] > 6  # Updated word count
    assert data["seoMetadata"]["seoTitle"] == "Updated SEO Title"

    # Verify version was created
    post = await test_db.posts.find_one({"_id": ObjectId(generated_post['id'])})
    assert len(post["versions"]) == 1

    version = post["versions"][0]
    assert version["versionNum"] == 1
    assert version["title"] == "Original Test Post"
    assert "Original Content" in version["bodyMd"]
    assert "title" in version["changedFields"]
    assert "bodyMd" in version["changedFields"]
    assert "seoMetadata" in version["changedFields"]


@pytest.mark.asyncio
async def test_update_post_seo_with_focus_keyword(authenticated_client, generated_post, test_db):
    """Test updating SEO metadata including focusKeyword field."""
    response = await authenticated_client.put(
        f"/api/v1/posts/{generated_post['id']}",
        json={
            "seoMetadata": {
                "seoTitle": "SEO Title with Focus Keyword",
                "metaDescription": "Description with focus keyword included",
                "urlSlug": "seo-focus-keyword-test",
                "focusKeyword": "test keyword",
            },
        },
    )

    assert response.status_code == 200
    data = response.json()

    # Check all SEO fields including focusKeyword
    assert data["seoMetadata"]["seoTitle"] == "SEO Title with Focus Keyword"
    assert data["seoMetadata"]["metaDescription"] == "Description with focus keyword included"
    assert data["seoMetadata"]["urlSlug"] == "seo-focus-keyword-test"
    assert data["seoMetadata"]["focusKeyword"] == "test keyword"

    # Verify stored in database
    post = await test_db.posts.find_one({"_id": ObjectId(generated_post['id'])})
    assert post["seoMetadata"]["focusKeyword"] == "test keyword"


@pytest.mark.asyncio
async def test_get_post_includes_social_metadata(authenticated_client, generated_post, test_db):
    """Test that fetching a post includes generated OG, Twitter, and Schema metadata."""
    # First update the post to have SEO metadata
    await authenticated_client.put(
        f"/api/v1/posts/{generated_post['id']}",
        json={
            "seoMetadata": {
                "seoTitle": "Social Metadata Test Title",
                "metaDescription": "A test description for social media sharing preview cards.",
                "urlSlug": "social-metadata-test",
                "focusKeyword": "social metadata",
            },
        },
    )

    # Now fetch the post
    response = await authenticated_client.get(f"/api/v1/posts/{generated_post['id']}")
    assert response.status_code == 200
    data = response.json()

    # Verify SEO metadata exists
    assert data["seoMetadata"]["seoTitle"] == "Social Metadata Test Title"

    # Verify Open Graph metadata is generated
    assert data["seoMetadata"]["ogJson"] is not None
    og = data["seoMetadata"]["ogJson"]
    assert og["og:title"] == "Social Metadata Test Title"
    assert og["og:description"] == "A test description for social media sharing preview cards."
    assert og["og:type"] == "article"

    # Verify Twitter Card metadata is generated
    assert data["seoMetadata"]["twitterJson"] is not None
    tc = data["seoMetadata"]["twitterJson"]
    assert tc["twitter:title"] == "Social Metadata Test Title"
    assert tc["twitter:card"] == "summary_large_image"

    # Verify Schema.org JSON-LD is generated
    assert data["seoMetadata"]["schemaJson"] is not None
    schema = data["seoMetadata"]["schemaJson"]
    assert schema["@type"] == "Article"
    assert schema["headline"] == "Social Metadata Test Title"
    assert schema["@context"] == "https://schema.org"


@pytest.mark.asyncio
async def test_update_post_partial(authenticated_client, generated_post, test_db):
    """Test updating only title (partial update)."""
    response = await authenticated_client.put(
        f"/api/v1/posts/{generated_post['id']}",
        json={"title": "Just Title Update"},
    )

    assert response.status_code == 200
    data = response.json()

    # Only title changed
    assert data["title"] == "Just Title Update"
    assert data["bodyMd"] == generated_post["bodyMd"]  # Unchanged

    # Verify version
    post = await test_db.posts.find_one({"_id": ObjectId(generated_post['id'])})
    version = post["versions"][0]
    assert version["changedFields"] == ["title"]


@pytest.mark.asyncio
async def test_update_post_no_changes(authenticated_client, generated_post, test_db):
    """Test update with no actual changes does not create version."""
    response = await authenticated_client.put(
        f"/api/v1/posts/{generated_post['id']}",
        json={},
    )

    assert response.status_code == 200

    # No version created
    post = await test_db.posts.find_one({"_id": ObjectId(generated_post['id'])})
    assert len(post["versions"]) == 0


@pytest.mark.asyncio
async def test_update_post_ownership_validation(authenticated_client, test_project, test_db):
    """Test cannot update another user's post."""
    from datetime import datetime

    # Create post owned by different user
    other_user_id = ObjectId()
    post_doc = {
        "projectId": ObjectId(test_project["id"]),
        "userId": other_user_id,
        "status": "generated",
        "title": "Other User's Post",
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "deletedAt": None,
    }

    result = await test_db.posts.insert_one(post_doc)
    other_post_id = str(result.inserted_id)

    # Try to update
    response = await authenticated_client.put(
        f"/api/v1/posts/{other_post_id}",
        json={"title": "Hacked Title"},
    )

    assert response.status_code == 404  # Returns 404, not 403


@pytest.mark.asyncio
async def test_update_post_not_found(authenticated_client):
    """Test update non-existent post returns 404."""
    fake_id = str(ObjectId())
    response = await authenticated_client.put(
        f"/api/v1/posts/{fake_id}",
        json={"title": "New Title"},
    )

    assert response.status_code == 404


# ============================================================================
# DELETE POST TESTS
# ============================================================================

@pytest.mark.asyncio
async def test_delete_post_success(authenticated_client, generated_post, test_db):
    """Test successful soft delete sets deletedAt timestamp."""
    response = await authenticated_client.delete(
        f"/api/v1/posts/{generated_post['id']}",
    )

    assert response.status_code == 204  # No Content

    # Verify soft delete
    post = await test_db.posts.find_one({"_id": ObjectId(generated_post['id'])})
    assert post["deletedAt"] is not None


@pytest.mark.asyncio
async def test_delete_post_ownership_validation(authenticated_client, test_project, test_db):
    """Test cannot delete another user's post."""
    from datetime import datetime

    # Create post owned by different user
    other_user_id = ObjectId()
    post_doc = {
        "projectId": ObjectId(test_project["id"]),
        "userId": other_user_id,
        "status": "generated",
        "title": "Other User's Post",
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "deletedAt": None,
    }

    result = await test_db.posts.insert_one(post_doc)
    other_post_id = str(result.inserted_id)

    # Try to delete
    response = await authenticated_client.delete(
        f"/api/v1/posts/{other_post_id}",
    )

    assert response.status_code == 404  # Returns 404, not 403


@pytest.mark.asyncio
async def test_delete_post_already_deleted(authenticated_client, generated_post, test_db):
    """Test deleting already-deleted post returns 404."""
    # Soft delete once
    await authenticated_client.delete(f"/api/v1/posts/{generated_post['id']}")

    # Try to delete again
    response = await authenticated_client.delete(
        f"/api/v1/posts/{generated_post['id']}",
    )

    assert response.status_code == 404


# ============================================================================
# UPDATE STATUS TESTS
# ============================================================================

@pytest.mark.asyncio
async def test_update_status_valid_transition(authenticated_client, generated_post, test_db):
    """Test valid status transition with workflow."""
    # generated -> review
    response = await authenticated_client.patch(
        f"/api/v1/posts/{generated_post['id']}/status",
        json={"status": "review"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "review"

    # Verify in database
    post_doc = await test_db.posts.find_one({"_id": ObjectId(generated_post["id"])})
    assert post_doc["status"] == "review"


@pytest.mark.asyncio
async def test_update_status_invalid_transition(authenticated_client, generated_post, test_db):
    """Test invalid status transition is rejected."""
    # generated -> scheduled (must go through review first)
    response = await authenticated_client.patch(
        f"/api/v1/posts/{generated_post['id']}/status",
        json={"status": "scheduled"},
    )

    assert response.status_code == 400
    assert "Invalid status transition" in response.json()["detail"]


@pytest.mark.asyncio
async def test_update_status_invalid_value(authenticated_client, generated_post, test_db):
    """Test updating to invalid status value."""
    response = await authenticated_client.patch(
        f"/api/v1/posts/{generated_post['id']}/status",
        json={"status": "invalid_status"},
    )

    assert response.status_code == 422  # Validation error


@pytest.mark.asyncio
async def test_update_status_invalid_transition(authenticated_client, generated_post):
    """Test invalid status transition returns 400."""
    response = await authenticated_client.patch(
        f"/api/v1/posts/{generated_post['id']}/status",
        json={"status": "published"},  # Cannot go directly from generated → published
    )

    assert response.status_code == 400
    assert "Cannot transition" in response.json()["detail"]


@pytest.mark.asyncio
async def test_update_status_invalid_value(authenticated_client, generated_post):
    """Test invalid status value returns 400."""
    response = await authenticated_client.patch(
        f"/api/v1/posts/{generated_post['id']}/status",
        json={"status": "invalid_status"},
    )

    assert response.status_code == 400
    assert "Invalid status" in response.json()["detail"]


@pytest.mark.asyncio
async def test_update_status_ownership_validation(authenticated_client, test_project, test_db):
    """Test cannot update another user's post status."""
    from datetime import datetime

    # Create post owned by different user
    other_user_id = ObjectId()
    post_doc = {
        "projectId": ObjectId(test_project["id"]),
        "userId": other_user_id,
        "status": "generated",
        "title": "Other User's Post",
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "deletedAt": None,
    }

    result = await test_db.posts.insert_one(post_doc)
    other_post_id = str(result.inserted_id)

    # Try to update status
    response = await authenticated_client.patch(
        f"/api/v1/posts/{other_post_id}/status",
        json={"status": "review"},
    )

    assert response.status_code == 404  # Returns 404, not 403


# ============================================================================
# REGENERATE POST TESTS
# ============================================================================

@pytest.mark.asyncio
async def test_regenerate_post_success(authenticated_client, generated_post, test_db):
    """Test successful post regeneration with mocked task."""
    with patch("app.api.v1.posts.generate_post") as mock_task:
        mock_task.apply_async.return_value = MagicMock(id="test-task-id")

        response = await authenticated_client.post(
            f"/api/v1/posts/{generated_post['id']}/regenerate",
            json={},  # Empty body uses original config
        )

        assert response.status_code == 202
        data = response.json()
        assert "jobId" in data
        assert "postId" in data
        assert data["postId"] != generated_post["id"]  # New post created

        # Verify new post exists
        new_post = await test_db.posts.find_one({"_id": ObjectId(data["postId"])})
        assert new_post is not None
        # Verify core config fields match (endpoint adds defaults for missing fields)
        assert new_post["generationConfig"]["topic"] == generated_post["generationConfig"]["topic"]
        assert new_post["generationConfig"]["sourceIds"] == generated_post["generationConfig"]["sourceIds"]
        assert new_post["generationConfig"]["voice"] == generated_post["generationConfig"]["voice"]
        assert new_post["generationConfig"]["customInstructions"] == generated_post["generationConfig"]["customInstructions"]


@pytest.mark.asyncio
async def test_regenerate_post_with_modified_config(authenticated_client, generated_post, test_db):
    """Test regeneration with modified configuration parameters."""
    with patch("app.api.v1.posts.generate_post") as mock_task:
        mock_task.apply_async.return_value = MagicMock(id="test-task-id")

        # Regenerate with modified config
        modified_config = {
            "topic": "Modified Topic",
            "voice": "Casual",
            "customInstructions": "Be more concise",
            "targetWordCount": 1000,
            "channel": "linkedin",
            "includeImagePlaceholder": True,
        }

        response = await authenticated_client.post(
            f"/api/v1/posts/{generated_post['id']}/regenerate",
            json=modified_config,
        )

        assert response.status_code == 202
        data = response.json()

        # Verify new post has modified config
        new_post = await test_db.posts.find_one({"_id": ObjectId(data["postId"])})
        assert new_post is not None
        assert new_post["generationConfig"]["topic"] == "Modified Topic"
        assert new_post["generationConfig"]["voice"] == "Casual"
        assert new_post["generationConfig"]["customInstructions"] == "Be more concise"
        assert new_post["generationConfig"]["targetWordCount"] == 1000
        assert new_post["generationConfig"]["channel"] == "linkedin"
        assert new_post["generationConfig"]["includeImagePlaceholder"] is True

        # Verify original fields are preserved if not modified
        assert new_post["generationConfig"]["sourceIds"] == generated_post["generationConfig"]["sourceIds"]


@pytest.mark.asyncio
async def test_regenerate_post_partial_config_override(authenticated_client, generated_post, test_db):
    """Test regeneration with only some config fields modified."""
    with patch("app.api.v1.posts.generate_post") as mock_task:
        mock_task.apply_async.return_value = MagicMock(id="test-task-id")

        # Only modify voice, keep everything else
        response = await authenticated_client.post(
            f"/api/v1/posts/{generated_post['id']}/regenerate",
            json={"voice": "Witty"},
        )

        assert response.status_code == 202
        data = response.json()

        # Verify new post has modified voice but original other fields
        new_post = await test_db.posts.find_one({"_id": ObjectId(data["postId"])})
        assert new_post["generationConfig"]["voice"] == "Witty"
        assert new_post["generationConfig"]["topic"] == generated_post["generationConfig"]["topic"]
        assert new_post["generationConfig"]["sourceIds"] == generated_post["generationConfig"]["sourceIds"]


@pytest.mark.asyncio
async def test_regenerate_post_no_config(authenticated_client, test_project, test_db):
    """Test regenerating manually-created post (no generationConfig) fails."""
    from datetime import datetime
    from app.core.security import decode_token

    # Get user_id from authenticated client's JWT token
    auth_header = authenticated_client.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise Exception("No authentication token found")

    token = auth_header[7:]  # Remove "Bearer " prefix
    payload = decode_token(token)
    if not payload:
        raise Exception("Invalid token")

    user_id = ObjectId(payload["sub"])

    # Create active subscription for Pro plan (required for regenerate tests)
    await test_db.subscriptions.insert_one({
        "user_id": user_id,
        "plan_type": "pro",
        "status": "active",
        "createdAt": datetime.utcnow()
    })

    # Create manual post without generationConfig
    post_doc = {
        "projectId": ObjectId(test_project["id"]),
        "userId": user_id,
        "status": "draft",
        "title": "Manual Post",
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "deletedAt": None,
    }

    result = await test_db.posts.insert_one(post_doc)
    manual_post_id = str(result.inserted_id)

    response = await authenticated_client.post(
        f"/api/v1/posts/{manual_post_id}/regenerate",
        json={}  # Empty body - all fields are optional
    )

    assert response.status_code == 400
    assert "does not have generation config" in response.json()["detail"]


@pytest.mark.asyncio
async def test_regenerate_post_ownership_validation(authenticated_client, test_project, test_db):
    """Test cannot regenerate another user's post."""
    from datetime import datetime

    # Get user_id and create subscription
    users = await test_db.users.find().to_list(length=1)
    user_id = users[0]["_id"]

    # Create active subscription for Pro plan (required for regenerate tests)
    await test_db.subscriptions.insert_one({
        "user_id": user_id,
        "plan_type": "pro",
        "status": "active",
        "createdAt": datetime.utcnow()
    })

    # Create post owned by different user
    other_user_id = ObjectId()
    post_doc = {
        "projectId": ObjectId(test_project["id"]),
        "userId": other_user_id,
        "status": "generated",
        "generationConfig": {
            "topic": "Test",
            "sourceIds": ["507f1f77bcf86cd799439011"],
            "voice": "Professional",
        },
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "deletedAt": None,
    }

    result = await test_db.posts.insert_one(post_doc)
    other_post_id = str(result.inserted_id)

    response = await authenticated_client.post(
        f"/api/v1/posts/{other_post_id}/regenerate",
        json={}  # Empty body - all fields are optional
    )

    assert response.status_code == 404  # Returns 404, not 403


# ============================================================================
# VERSION HISTORY TESTS
# ============================================================================

@pytest.mark.asyncio
async def test_get_versions_success(authenticated_client, generated_post, test_db):
    """Test retrieving version history."""
    # Make some edits to create versions
    await authenticated_client.put(
        f"/api/v1/posts/{generated_post['id']}",
        json={"title": "First Edit"},
    )
    await authenticated_client.put(
        f"/api/v1/posts/{generated_post['id']}",
        json={"title": "Second Edit"},
    )

    # Get versions
    response = await authenticated_client.get(
        f"/api/v1/posts/{generated_post['id']}/versions",
    )

    assert response.status_code == 200
    versions = response.json()
    assert len(versions) == 2

    # Sorted newest first
    assert versions[0]["versionNum"] == 2
    assert versions[1]["versionNum"] == 1

    # Check snapshot data
    assert versions[1]["title"] == "Original Test Post"


@pytest.mark.asyncio
async def test_get_versions_empty(authenticated_client, generated_post, test_db):
    """Test retrieving versions for post with no edits."""
    response = await authenticated_client.get(
        f"/api/v1/posts/{generated_post['id']}/versions",
    )

    assert response.status_code == 200
    versions = response.json()
    assert len(versions) == 0


@pytest.mark.asyncio
async def test_get_versions_ownership_validation(authenticated_client, test_project, test_db):
    """Test cannot view another user's post versions."""
    from datetime import datetime

    # Create post owned by different user
    other_user_id = ObjectId()
    post_doc = {
        "projectId": ObjectId(test_project["id"]),
        "userId": other_user_id,
        "status": "generated",
        "title": "Other User's Post",
        "versions": [],
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "deletedAt": None,
    }

    result = await test_db.posts.insert_one(post_doc)
    other_post_id = str(result.inserted_id)

    response = await authenticated_client.get(
        f"/api/v1/posts/{other_post_id}/versions",
    )

    assert response.status_code == 404  # Returns 404, not 403


