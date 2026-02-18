# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Test user profile and settings endpoints.

Tests:
- GET /api/v1/users/me - Retrieve profile with statistics
- PUT /api/v1/users/me - Update profile (email)
- POST /api/v1/users/me/password - Change password
"""
import pytest
from datetime import datetime
from bson import ObjectId


@pytest.mark.asyncio
async def test_get_profile_success(authenticated_client, test_db):
    """Test successful profile retrieval with statistics."""
    users = await test_db.users.find().to_list(length=1)
    user_id = users[0]["_id"]

    project_id = ObjectId()
    await test_db.projects.insert_one({
        "_id": project_id,
        "userId": user_id,
        "name": "Test Project",
        "description": "Test",
        "created_at": datetime.utcnow()
    })

    source_id = ObjectId()
    await test_db.sources.insert_one({
        "_id": source_id,
        "userId": user_id,
        "projectId": project_id,
        "name": "test.pdf",
        "fileSize": 2048000,
        "mimeType": "application/pdf",
        "uploadUrl": "http://test.com/file.pdf",
        "created_at": datetime.utcnow()
    })

    post_id = ObjectId()
    await test_db.posts.insert_one({
        "_id": post_id,
        "userId": user_id,
        "projectId": project_id,
        "sourceId": source_id,
        "title": "Test Post",
        "content": "Test content",
        "status": "generated",
        "created_at": datetime.utcnow()
    })

    response = await authenticated_client.get("/api/v1/users/me")

    assert response.status_code == 200
    data = response.json()

    assert "id" in data
    assert "email" in data  # Email should be present
    assert data["plan"] == "free"
    assert "createdAt" in data
    assert "updatedAt" in data
    assert data["totalProjects"] == 1
    assert data["totalSources"] == 1
    assert data["totalPosts"] == 1
    assert data["storageUsedMb"] == pytest.approx(1.95, 0.1)


@pytest.mark.asyncio
async def test_get_profile_with_no_data(authenticated_client):
    """Test profile retrieval with no projects/sources/posts."""
    response = await authenticated_client.get("/api/v1/users/me")

    assert response.status_code == 200
    data = response.json()

    assert "email" in data  # Email should be present
    assert data["totalProjects"] == 0
    assert data["totalSources"] == 0
    assert data["totalPosts"] == 0
    assert data["storageUsedMb"] == 0.0


@pytest.mark.asyncio
async def test_get_profile_excludes_deleted_posts(authenticated_client, test_db):
    """Test that deleted posts are excluded from statistics."""
    users = await test_db.users.find().to_list(length=1)
    user_id = users[0]["_id"]

    project_id = ObjectId()
    await test_db.projects.insert_one({
        "_id": project_id,
        "userId": user_id,
        "name": "Test Project",
        "description": "Test",
        "created_at": datetime.utcnow()
    })

    await test_db.posts.insert_one({
        "_id": ObjectId(),
        "userId": user_id,
        "projectId": project_id,
        "title": "Active Post",
        "content": "Test",
        "status": "generated",
        "created_at": datetime.utcnow()
    })

    await test_db.posts.insert_one({
        "_id": ObjectId(),
        "userId": user_id,
        "projectId": project_id,
        "title": "Deleted Post",
        "content": "Test",
        "status": "generated",
        "deletedAt": datetime.utcnow(),
        "created_at": datetime.utcnow()
    })

    response = await authenticated_client.get("/api/v1/users/me")

    assert response.status_code == 200
    data = response.json()
    assert data["totalPosts"] == 1


@pytest.mark.asyncio
async def test_get_profile_unauthorized(client):
    """Test profile retrieval without authentication."""
    response = await client.get("/api/v1/users/me")

    assert response.status_code == 403
    assert "detail" in response.json()


@pytest.mark.asyncio
async def test_update_email_success(authenticated_client, test_db):
    """Test successful email update."""
    users = await test_db.users.find().to_list(length=1)
    user_id = users[0]["_id"]

    new_email = "newemail@example.com"

    response = await authenticated_client.put(
        "/api/v1/users/me",
        json={"email": new_email}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["email"] == new_email

    user = await test_db.users.find_one({"_id": user_id})
    assert user["email"] == new_email
    assert "updated_at" in user


@pytest.mark.asyncio
async def test_update_email_duplicate(authenticated_client, test_db):
    """Test email update with duplicate email fails."""
    await test_db.users.insert_one({
        "_id": ObjectId(),
        "email": "existing@example.com",
        "hashed_password": "hashedpass",
        "plan": "free",
        "created_at": datetime.utcnow()
    })

    response = await authenticated_client.put(
        "/api/v1/users/me",
        json={"email": "existing@example.com"}
    )

    assert response.status_code == 409
    assert "already in use" in response.json()["detail"]


@pytest.mark.asyncio
async def test_update_email_invalid_format(authenticated_client):
    """Test email update with invalid format fails."""
    response = await authenticated_client.put(
        "/api/v1/users/me",
        json={"email": "not-an-email"}
    )

    assert response.status_code == 422
    assert "detail" in response.json()


@pytest.mark.asyncio
async def test_update_profile_no_changes(authenticated_client):
    """Test profile update with no changes returns current profile."""
    response = await authenticated_client.put(
        "/api/v1/users/me",
        json={}
    )

    assert response.status_code == 200
    data = response.json()
    assert "email" in data  # Email should be present


@pytest.mark.asyncio
async def test_update_profile_unauthorized(client):
    """Test profile update without authentication."""
    response = await client.put(
        "/api/v1/users/me",
        json={"email": "new@example.com"}
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_change_password_success(authenticated_client, test_db):
    """Test successful password change."""
    users = await test_db.users.find().to_list(length=1)
    user_id = users[0]["_id"]

    response = await authenticated_client.post(
        "/api/v1/users/me/password",
        json={
            "currentPassword": "SecurePass123!",
            "newPassword": "NewSecurePass123!"
        }
    )

    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Password updated successfully"

    user = await test_db.users.find_one({"_id": user_id})
    assert user["hashed_password"] != "SecurePass123!"
    assert "updated_at" in user


@pytest.mark.asyncio
async def test_change_password_wrong_current(authenticated_client):
    """Test password change with wrong current password fails."""
    response = await authenticated_client.post(
        "/api/v1/users/me/password",
        json={
            "currentPassword": "wrongpassword",
            "newPassword": "NewPass123"
        }
    )

    assert response.status_code == 401
    assert "incorrect" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_change_password_weak_new_password(authenticated_client):
    """Test password change with weak new password fails."""
    response = await authenticated_client.post(
        "/api/v1/users/me/password",
        json={
            "currentPassword": "SecurePass123!",
            "newPassword": "Short1"
        }
    )
    assert response.status_code == 422

    response = await authenticated_client.post(
        "/api/v1/users/me/password",
        json={
            "currentPassword": "SecurePass123!",
            "newPassword": "nouppercase123"
        }
    )
    assert response.status_code == 422

    response = await authenticated_client.post(
        "/api/v1/users/me/password",
        json={
            "currentPassword": "SecurePass123!",
            "newPassword": "NOLOWERCASE123"
        }
    )
    assert response.status_code == 422

    response = await authenticated_client.post(
        "/api/v1/users/me/password",
        json={
            "currentPassword": "SecurePass123!",
            "newPassword": "NoDigitPass"
        }
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_change_password_unauthorized(client):
    """Test password change without authentication."""
    response = await client.post(
        "/api/v1/users/me/password",
        json={
            "currentPassword": "testpass123",
            "newPassword": "NewPass123"
        }
    )

    assert response.status_code == 403

