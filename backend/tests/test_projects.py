# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Integration tests for project management endpoints."""
import pytest
import pytest_asyncio
from bson import ObjectId
from httpx import AsyncClient
from typing import AsyncGenerator

from app.main import app


@pytest_asyncio.fixture
async def auth_client_with_user_data(test_db, redis) -> AsyncGenerator[tuple[AsyncClient, dict], None]:
    """Create an authenticated client with user data.

    This uses the same CSRF-aware approach as the global authenticated_client fixture.

    Args:
        test_db: Test database fixture
        redis: Redis fixture

    Yields:
        Tuple of (authenticated client, user_data with user info)
    """
    import uuid

    unique_email = f"test-{uuid.uuid4().hex[:8]}@example.com"

    # Create AsyncClient
    ac = AsyncClient(app=app, base_url="http://test")

    try:
        # Register user (with accepted_terms for CSRF)
        register_response = await ac.post(
            "/api/v1/auth/register",
            json={
                "email": unique_email,
                "password": "SecurePass123!",
                "first_name": "Test",
                "last_name": "User",
                "accepted_terms": True,
            },
        )
        assert register_response.status_code == 201, f"Registration failed: {register_response.text}"

        # Login to get token
        login_response = await ac.post(
            "/api/v1/auth/login",
            json={
                "email": unique_email,
                "password": "SecurePass123!",
            },
        )
        assert login_response.status_code == 200, f"Login failed: {login_response.text}"

        token = login_response.json()["access_token"]
        ac.headers.update({"Authorization": f"Bearer {token}"})

        # Get user info
        me_response = await ac.get("/api/v1/users/me")
        assert me_response.status_code == 200
        user_info = me_response.json()

        # Create user_data structure
        user_data = {"user": user_info}

        yield ac, user_data

    finally:
        await ac.aclose()


# Alias the new fixture to the old name for backward compatibility
authenticated_client = auth_client_with_user_data


@pytest_asyncio.fixture
async def second_user_client(test_db, redis) -> AsyncGenerator[tuple[AsyncClient, dict], None]:
    """Create a second authenticated user for ownership tests.

    Args:
        test_db: Test database fixture
        redis: Redis fixture

    Yields:
        Tuple of (authenticated client, user_data)
    """
    import uuid
    unique_email = f"test-second-{uuid.uuid4().hex[:8]}@example.com"

    # Create AsyncClient
    client = AsyncClient(app=app, base_url="http://test")

    try:
        # Register second test user
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": unique_email,
                "password": "SecurePass456!",
                "first_name": "Second",
                "last_name": "User",
                "accepted_terms": True,
            },
        )
        assert register_response.status_code == 201, f"Registration failed: {register_response.text}"

        # Login to get tokens
        login_response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": unique_email,
                "password": "SecurePass456!",
            },
        )
        assert login_response.status_code == 200, f"Login failed: {login_response.text}"

        token_data = login_response.json()
        client.headers["Authorization"] = f"Bearer {token_data['access_token']}"

        # Get user info
        me_response = await client.get("/api/v1/users/me")
        assert me_response.status_code == 200
        user_info = me_response.json()

        # Create user_data structure
        user_data = {"user": user_info}

        yield client, user_data

    finally:
        await client.aclose()


@pytest.mark.asyncio
class TestProjectCreation:
    """Tests for POST /api/v1/projects endpoint."""

    async def test_create_project_success(self, authenticated_client):
        """Test successful project creation."""
        client, user_data = authenticated_client

        response = await client.post(
            "/api/v1/projects",
            json={
                "name": "My First Project",
                "description": "A project for testing content generation",
            },
        )

        assert response.status_code == 201
        data = response.json()

        assert data["name"] == "My First Project"
        assert data["description"] == "A project for testing content generation"
        assert data["userId"] == user_data["user"]["id"]
        assert "id" in data
        assert ObjectId.is_valid(data["id"])
        assert "createdAt" in data
        assert "updatedAt" in data

    async def test_create_project_minimal(self, authenticated_client):
        """Test project creation with only required fields."""
        client, user_data = authenticated_client

        response = await client.post(
            "/api/v1/projects",
            json={
                "name": "Minimal Project",
            },
        )

        assert response.status_code == 201
        data = response.json()

        assert data["name"] == "Minimal Project"
        assert data["description"] is None
        assert data["userId"] == user_data["user"]["id"]

    async def test_create_project_name_too_short(self, authenticated_client):
        """Test project creation fails with name too short."""
        client, _ = authenticated_client

        response = await client.post(
            "/api/v1/projects",
            json={
                "name": "",  # Empty name
            },
        )

        assert response.status_code == 422  # Validation error

    async def test_create_project_name_too_long(self, authenticated_client):
        """Test project creation fails with name too long."""
        client, _ = authenticated_client

        response = await client.post(
            "/api/v1/projects",
            json={
                "name": "A" * 201,  # 201 characters (max is 200)
            },
        )

        assert response.status_code == 422  # Validation error

    async def test_create_project_description_too_long(self, authenticated_client):
        """Test project creation fails with description too long."""
        client, _ = authenticated_client

        response = await client.post(
            "/api/v1/projects",
            json={
                "name": "Valid Name",
                "description": "A" * 1001,  # 1001 characters (max is 1000)
            },
        )

        assert response.status_code == 422  # Validation error

    async def test_create_project_unauthorized(self, client):
        """Test project creation fails without authentication."""
        response = await client.post(
            "/api/v1/projects",
            json={
                "name": "Unauthorized Project",
            },
        )

        assert response.status_code == 403  # HTTPBearer returns 403 when no auth provided


@pytest.mark.asyncio
class TestProjectListing:
    """Tests for GET /api/v1/projects endpoint."""

    async def test_list_projects_empty(self, authenticated_client):
        """Test listing projects when user has none."""
        client, _ = authenticated_client

        response = await client.get("/api/v1/projects")

        assert response.status_code == 200
        data = response.json()

        assert data["projects"] == []
        assert data["total"] == 0

    async def test_list_projects_multiple(self, authenticated_client):
        """Test listing multiple projects for a user."""
        client, user_data = authenticated_client

        # Create three projects
        project_names = ["Project Alpha", "Project Beta", "Project Gamma"]
        for name in project_names:
            create_response = await client.post(
                "/api/v1/projects",
                json={"name": name},
            )
            assert create_response.status_code == 201

        # List all projects
        response = await client.get("/api/v1/projects")

        assert response.status_code == 200
        data = response.json()

        assert data["total"] == 3
        assert len(data["projects"]) == 3

        # Verify all projects belong to this user
        for project in data["projects"]:
            assert project["userId"] == user_data["user"]["id"]

        # Verify reverse chronological order (newest first)
        returned_names = [p["name"] for p in data["projects"]]
        assert returned_names == ["Project Gamma", "Project Beta", "Project Alpha"]

    async def test_list_projects_isolation(self, authenticated_client, second_user_client):
        """Test that users only see their own projects."""
        client1, user1_data = authenticated_client
        client2, user2_data = second_user_client

        # User 1 creates projects
        await client1.post("/api/v1/projects", json={"name": "User 1 Project A"})
        await client1.post("/api/v1/projects", json={"name": "User 1 Project B"})

        # User 2 creates projects
        await client2.post("/api/v1/projects", json={"name": "User 2 Project A"})

        # User 1 lists projects
        response1 = await client1.get("/api/v1/projects")
        assert response1.status_code == 200
        data1 = response1.json()
        assert data1["total"] == 2
        assert all(p["userId"] == user1_data["user"]["id"] for p in data1["projects"])

        # User 2 lists projects
        response2 = await client2.get("/api/v1/projects")
        assert response2.status_code == 200
        data2 = response2.json()
        assert data2["total"] == 1
        assert all(p["userId"] == user2_data["user"]["id"] for p in data2["projects"])

    async def test_list_projects_unauthorized(self, client):
        """Test listing projects fails without authentication."""
        response = await client.get("/api/v1/projects")

        assert response.status_code == 403  # HTTPBearer returns 403 when no auth provided


@pytest.mark.asyncio
class TestProjectRetrieval:
    """Tests for GET /api/v1/projects/{project_id} endpoint."""

    async def test_get_project_success(self, authenticated_client):
        """Test retrieving a single project by ID."""
        client, user_data = authenticated_client

        # Create a project
        create_response = await client.post(
            "/api/v1/projects",
            json={
                "name": "Retrievable Project",
                "description": "Testing GET by ID",
            },
        )
        assert create_response.status_code == 201
        created_project = create_response.json()
        project_id = created_project["id"]

        # Retrieve the project
        response = await client.get(f"/api/v1/projects/{project_id}")

        assert response.status_code == 200
        data = response.json()

        assert data["id"] == project_id
        assert data["name"] == "Retrievable Project"
        assert data["description"] == "Testing GET by ID"
        assert data["userId"] == user_data["user"]["id"]

    async def test_get_project_not_found(self, authenticated_client):
        """Test retrieving a non-existent project returns 404."""
        client, _ = authenticated_client

        fake_id = str(ObjectId())  # Valid ObjectId format, but doesn't exist
        response = await client.get(f"/api/v1/projects/{fake_id}")

        assert response.status_code == 404
        data = response.json()
        assert data["detail"]["code"] == "PROJECT_NOT_FOUND"

    async def test_get_project_invalid_id_format(self, authenticated_client):
        """Test retrieving with invalid ObjectId format returns 404."""
        client, _ = authenticated_client

        response = await client.get("/api/v1/projects/invalid-id-format")

        assert response.status_code == 404
        data = response.json()
        assert data["detail"]["code"] == "PROJECT_NOT_FOUND"

    async def test_get_project_unauthorized_access(self, authenticated_client, second_user_client):
        """Test that users cannot access other users' projects."""
        client1, _ = authenticated_client
        client2, _ = second_user_client

        # User 1 creates a project
        create_response = await client1.post(
            "/api/v1/projects",
            json={"name": "User 1 Private Project"},
        )
        assert create_response.status_code == 201
        project_id = create_response.json()["id"]

        # User 2 tries to access User 1's project
        response = await client2.get(f"/api/v1/projects/{project_id}")

        # Should return 404 (not 403) to avoid leaking existence
        assert response.status_code == 404
        data = response.json()
        assert data["detail"]["code"] == "PROJECT_NOT_FOUND"

    async def test_get_project_unauthorized(self, client, authenticated_client):
        """Test retrieving project fails without authentication."""
        # Create a project first
        auth_client, _ = authenticated_client
        create_response = await auth_client.post(
            "/api/v1/projects",
            json={"name": "Test Project"},
        )
        project_id = create_response.json()["id"]

        # Try to access without auth
        response = await client.get(f"/api/v1/projects/{project_id}")

        assert response.status_code == 403  # HTTPBearer returns 403 when no auth provided


@pytest.mark.asyncio
class TestProjectUpdate:
    """Tests for PUT /api/v1/projects/{project_id} endpoint."""

    async def test_update_project_success(self, authenticated_client):
        """Test successful project update with both name and description."""
        client, _ = authenticated_client

        # Create a project
        create_response = await client.post(
            "/api/v1/projects",
            json={"name": "Original Name", "description": "Original description"},
        )
        assert create_response.status_code == 201
        project_id = create_response.json()["id"]
        original_created_at = create_response.json()["createdAt"]

        # Update the project
        response = await client.put(
            f"/api/v1/projects/{project_id}",
            json={"name": "Updated Name", "description": "Updated description"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == project_id
        assert data["name"] == "Updated Name"
        assert data["description"] == "Updated description"
        assert data["createdAt"] == original_created_at
        assert data["updatedAt"] > original_created_at  # Updated timestamp changed

    async def test_update_project_name_only(self, authenticated_client):
        """Test updating only the project name."""
        client, _ = authenticated_client

        # Create a project
        create_response = await client.post(
            "/api/v1/projects",
            json={"name": "Original Name", "description": "Keep this description"},
        )
        assert create_response.status_code == 201
        project_id = create_response.json()["id"]

        # Update only the name
        response = await client.put(
            f"/api/v1/projects/{project_id}",
            json={"name": "New Name Only"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "New Name Only"
        assert data["description"] == "Keep this description"  # Unchanged

    async def test_update_project_description_only(self, authenticated_client):
        """Test updating only the project description."""
        client, _ = authenticated_client

        # Create a project
        create_response = await client.post(
            "/api/v1/projects",
            json={"name": "Keep this name", "description": "Original description"},
        )
        assert create_response.status_code == 201
        project_id = create_response.json()["id"]

        # Update only the description
        response = await client.put(
            f"/api/v1/projects/{project_id}",
            json={"description": "New description only"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Keep this name"  # Unchanged
        assert data["description"] == "New description only"

    async def test_update_project_no_fields(self, authenticated_client):
        """Test updating with no fields returns 400."""
        client, _ = authenticated_client

        # Create a project
        create_response = await client.post(
            "/api/v1/projects",
            json={"name": "Test Project"},
        )
        assert create_response.status_code == 201
        project_id = create_response.json()["id"]

        # Try to update with empty body
        response = await client.put(
            f"/api/v1/projects/{project_id}",
            json={},
        )

        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["code"] == "NO_FIELDS_TO_UPDATE"

    async def test_update_project_not_found(self, authenticated_client):
        """Test updating a non-existent project returns 404."""
        client, _ = authenticated_client

        fake_id = str(ObjectId())  # Valid ObjectId format, but doesn't exist
        response = await client.put(
            f"/api/v1/projects/{fake_id}",
            json={"name": "Updated Name"},
        )

        assert response.status_code == 404
        data = response.json()
        assert data["detail"]["code"] == "PROJECT_NOT_FOUND"

    async def test_update_project_invalid_id(self, authenticated_client):
        """Test updating with invalid ObjectId format returns 404."""
        client, _ = authenticated_client

        response = await client.put(
            "/api/v1/projects/invalid-id",
            json={"name": "Updated Name"},
        )

        assert response.status_code == 404
        data = response.json()
        assert data["detail"]["code"] == "PROJECT_NOT_FOUND"

    async def test_update_project_unauthorized_access(self, authenticated_client, second_user_client):
        """Test that users cannot update other users' projects."""
        client1, _ = authenticated_client
        client2, _ = second_user_client

        # User 1 creates a project
        create_response = await client1.post(
            "/api/v1/projects",
            json={"name": "User 1 Project"},
        )
        assert create_response.status_code == 201
        project_id = create_response.json()["id"]

        # User 2 tries to update User 1's project
        response = await client2.put(
            f"/api/v1/projects/{project_id}",
            json={"name": "Hacked Name"},
        )

        # Should return 404 (not 403) to avoid leaking existence
        assert response.status_code == 404
        data = response.json()
        assert data["detail"]["code"] == "PROJECT_NOT_FOUND"

        # Verify User 1's project is unchanged
        get_response = await client1.get(f"/api/v1/projects/{project_id}")
        assert get_response.status_code == 200
        assert get_response.json()["name"] == "User 1 Project"

    async def test_update_project_unauthorized(self, client, authenticated_client):
        """Test updating project fails without authentication."""
        # Create a project first
        auth_client, _ = authenticated_client
        create_response = await auth_client.post(
            "/api/v1/projects",
            json={"name": "Test Project"},
        )
        project_id = create_response.json()["id"]

        # Try to update without auth
        response = await client.put(
            f"/api/v1/projects/{project_id}",
            json={"name": "Updated Name"},
        )

        assert response.status_code == 403  # HTTPBearer returns 403 when no auth provided


@pytest.mark.asyncio
class TestProjectDeletion:
    """Tests for DELETE /api/v1/projects/{project_id} endpoint."""

    async def test_delete_project_success(self, authenticated_client):
        """Test successful project deletion."""
        client, _ = authenticated_client

        # Create a project
        create_response = await client.post(
            "/api/v1/projects",
            json={"name": "Project to Delete"},
        )
        assert create_response.status_code == 201
        project_id = create_response.json()["id"]

        # Delete the project
        response = await client.delete(f"/api/v1/projects/{project_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["deleted_id"] == project_id
        assert "message" in data

        # Verify project is actually deleted
        get_response = await client.get(f"/api/v1/projects/{project_id}")
        assert get_response.status_code == 404

    async def test_delete_project_not_found(self, authenticated_client):
        """Test deleting a non-existent project returns 404."""
        client, _ = authenticated_client

        fake_id = str(ObjectId())
        response = await client.delete(f"/api/v1/projects/{fake_id}")

        assert response.status_code == 404
        data = response.json()
        assert data["detail"]["code"] == "PROJECT_NOT_FOUND"

    async def test_delete_project_invalid_id_format(self, authenticated_client):
        """Test deleting with invalid ObjectId format returns 404."""
        client, _ = authenticated_client

        response = await client.delete("/api/v1/projects/invalid-id-format")

        assert response.status_code == 404
        data = response.json()
        assert data["detail"]["code"] == "PROJECT_NOT_FOUND"

    async def test_delete_project_unauthorized_access(self, authenticated_client, second_user_client):
        """Test that users cannot delete other users' projects."""
        client1, _ = authenticated_client
        client2, _ = second_user_client

        # User 1 creates a project
        create_response = await client1.post(
            "/api/v1/projects",
            json={"name": "User 1 Protected Project"},
        )
        assert create_response.status_code == 201
        project_id = create_response.json()["id"]

        # User 2 tries to delete User 1's project
        response = await client2.delete(f"/api/v1/projects/{project_id}")

        # Should return 404 (not 403) to avoid leaking existence
        assert response.status_code == 404
        data = response.json()
        assert data["detail"]["code"] == "PROJECT_NOT_FOUND"

        # Verify User 1 can still access the project
        get_response = await client1.get(f"/api/v1/projects/{project_id}")
        assert get_response.status_code == 200

    async def test_delete_project_unauthorized(self, client, authenticated_client):
        """Test deleting project fails without authentication."""
        # Create a project first
        auth_client, _ = authenticated_client
        create_response = await auth_client.post(
            "/api/v1/projects",
            json={"name": "Test Project"},
        )
        project_id = create_response.json()["id"]

        # Try to delete without auth
        response = await client.delete(f"/api/v1/projects/{project_id}")

        assert response.status_code == 403  # HTTPBearer returns 403 when no auth provided


