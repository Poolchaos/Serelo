# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Integration tests for prompt template endpoints (Release 3.0)."""
import pytest
import pytest_asyncio
from bson import ObjectId
from datetime import datetime, timedelta
from httpx import AsyncClient
from typing import AsyncGenerator

from app.main import app
from app.db.mongodb import get_database


async def _create_subscription(user_id: str, plan_type: str = "starter"):
    """Helper to create an active subscription for a test user."""
    db = get_database()
    await db.subscriptions.insert_one({
        "user_id": ObjectId(user_id),
        "plan_type": plan_type,
        "status": "active",
        "created_at": datetime.utcnow(),
        "current_period_start": datetime.utcnow(),
        "current_period_end": datetime.utcnow() + timedelta(days=30),
    })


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
        # Register and login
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

        login_response = await ac.post(
            "/api/v1/auth/login",
            json={
                "email": unique_email,
                "password": "SecurePass123!",
            },
        )
        assert login_response.status_code == 200, f"Login failed: {login_response.text}"

        token_data = login_response.json()
        ac.headers["Authorization"] = f"Bearer {token_data['access_token']}"

        me_response = await ac.get("/api/v1/users/me")
        assert me_response.status_code == 200
        user_info = me_response.json()

        # Create a STARTER subscription so the user can create prompt templates
        await _create_subscription(user_info["id"], "starter")

        user_data = {"user": user_info}

        yield ac, user_data

    finally:
        await ac.aclose()


# Alias the new fixture to the old name for backward compatibility
authenticated_client = auth_client_with_user_data


@pytest_asyncio.fixture
async def second_user_client(test_db, redis) -> AsyncGenerator[tuple[AsyncClient, dict], None]:
    """Create a second authenticated user for ownership tests."""
    import uuid
    unique_email = f"test-second-{uuid.uuid4().hex[:8]}@example.com"

    client = AsyncClient(app=app, base_url="http://test")

    try:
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
        me_response = await client.get("/api/v1/users/me")
        assert me_response.status_code == 200
        user_info = me_response.json()

        # Create a STARTER subscription so the user can create prompt templates
        await _create_subscription(user_info["id"], "starter")

        user_data = {"user": user_info}

        yield client, user_data

    finally:
        await client.aclose()


# Create Template Tests


@pytest.mark.asyncio
async def test_create_user_template_success(authenticated_client):
    """Test creating a user-scoped prompt template successfully."""
    client, user_data = authenticated_client

    response = await client.post(
        "/api/v1/prompt-templates",
        json={
            "name": "Blog Outline Generator",
            "description": "Generate structured blog post outline",
            "template_text": "Create an outline for: {{topic}}\n\nAudience: {{audience}}\nTone: {{tone}}",
            "variables": [
                {"name": "topic", "label": "Topic", "type": "text", "required": True},
                {"name": "audience", "label": "Target Audience", "type": "text", "required": True},
                {"name": "tone", "label": "Tone", "type": "select", "required": True, "options": ["Professional", "Casual"]}
            ],
            "scope": "user",
            "llm_provider": "openai",
            "temperature": 0.7,
            "max_tokens": 2000,
            "tags": ["blog", "outline"]
        }
    )

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Blog Outline Generator"
    assert data["scope"] == "user"
    assert data["user_id"] == user_data["user"]["id"]
    assert data["organization_id"] is None
    assert data["llm_provider"] == "openai"
    assert data["temperature"] == 0.7
    assert data["usage_count"] == 0
    assert len(data["variables"]) == 3
    assert "_id" in data


@pytest.mark.asyncio
async def test_create_template_with_undefined_variables_fails(authenticated_client):
    """Test that creating a template with undefined variables fails."""
    client, _ = authenticated_client

    response = await client.post(
        "/api/v1/prompt-templates",
        json={
            "name": "Invalid Template",
            "description": "Template with undefined variable",
            "template_text": "Generate content about {{topic}} with {{undefined_var}}",
            "variables": [
                {"name": "topic", "label": "Topic", "type": "text", "required": True}
            ],
            "scope": "user"
        }
    )

    assert response.status_code == 422  # Validation error
    error_data = response.json()
    assert "undefined_var" in error_data["detail"].lower()


@pytest.mark.asyncio
async def test_create_duplicate_template_name_fails(authenticated_client):
    """Test that creating a template with duplicate name fails."""
    client, _ = authenticated_client

    # Create first template
    first_response = await client.post(
        "/api/v1/prompt-templates",
        json={
            "name": "Unique Template",
            "description": "First template",
            "template_text": "Content: {{text}}",
            "variables": [{"name": "text", "label": "Text", "type": "text", "required": True}],
            "scope": "user"
        }
    )
    assert first_response.status_code == 201

    # Try to create second with same name
    second_response = await client.post(
        "/api/v1/prompt-templates",
        json={
            "name": "Unique Template",
            "description": "Second template (should fail)",
            "template_text": "Different content: {{text}}",
            "variables": [{"name": "text", "label": "Text", "type": "text", "required": True}],
            "scope": "user"
        }
    )
    assert second_response.status_code == 409  # Conflict


@pytest.mark.asyncio
async def test_create_system_template_fails_for_non_admin(authenticated_client):
    """Test that non-admin users cannot create system templates."""
    client, _ = authenticated_client

    response = await client.post(
        "/api/v1/prompt-templates",
        json={
            "name": "System Template",
            "description": "Should not be allowed",
            "template_text": "Content: {{text}}",
            "variables": [{"name": "text", "label": "Text", "type": "text", "required": True}],
            "scope": "system"
        }
    )

    assert response.status_code == 403  # Forbidden


@pytest.mark.asyncio
async def test_create_system_template_success_for_admin(test_db):
    """Test that admin users can create system templates."""
    from app.models.user import UserRole
    from app.db.mongodb import get_database
    import uuid

    # Create admin user with unique email
    unique_id = str(uuid.uuid4())[:8]
    client = AsyncClient(app=app, base_url="http://test")
    admin_data = {
        "email": f"superuser-{unique_id}@test.com",
        "password": "SecurePass123!@#",
        "first_name": "Super",
        "last_name": "User"
    }

    # Register admin user
    register_response = await client.post(
        "/api/v1/auth/register",
        json={**admin_data, "accepted_terms": True}
    )
    assert register_response.status_code == 201

    # Manually set role to admin (in production this would be done differently)
    db = get_database()
    users_collection = db.get_collection("users")
    await users_collection.update_one(
        {"email": admin_data["email"]},
        {"$set": {"role": UserRole.ADMIN.value}}
    )

    # Login as admin
    login_response = await client.post(
        "/api/v1/auth/login",
        json={"email": admin_data["email"], "password": admin_data["password"]}
    )
    assert login_response.status_code == 200
    token = login_response.json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"

    # Create system template with unique name
    template_name = f"Admin System Template {unique_id}"
    response = await client.post(
        "/api/v1/prompt-templates",
        json={
            "name": template_name,
            "description": "Global template created by admin",
            "template_text": "System prompt: {{instruction}}",
            "variables": [{"name": "instruction", "label": "Instruction", "type": "text", "required": True}],
            "scope": "system",
            "llm_provider": "openai",
            "tags": ["system", "admin-created"]
        }
    )

    assert response.status_code == 201
    data = response.json()
    assert data["scope"] == "system"
    assert data["name"] == template_name
    assert data["user_id"] is None  # System templates have no user_id

    await client.aclose()




# List Templates Tests


@pytest.mark.asyncio
async def test_list_templates_success(authenticated_client):
    """Test listing accessible templates."""
    client, _ = authenticated_client

    # Create a few templates
    for i in range(3):
        await client.post(
            "/api/v1/prompt-templates",
            json={
                "name": f"Template {i}",
                "description": f"Description {i}",
                "template_text": f"Content: {{{{var{i}}}}}",
                "variables": [{"name": f"var{i}", "label": f"Var {i}", "type": "text", "required": True}],
                "scope": "user",
                "tags": ["test", f"tag{i}"]
            }
        )

    response = await client.get("/api/v1/prompt-templates")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 3  # At least our 3 templates
    assert len(data["templates"]) >= 3
    assert data["skip"] == 0
    assert data["limit"] == 50


@pytest.mark.asyncio
async def test_list_templates_with_filters(authenticated_client):
    """Test listing templates with scope and provider filters."""
    client, _ = authenticated_client

    # Create templates with different providers
    await client.post(
        "/api/v1/prompt-templates",
        json={
            "name": "OpenAI Template",
            "description": "For OpenAI",
            "template_text": "Content: {{text}}",
            "variables": [{"name": "text", "label": "Text", "type": "text", "required": True}],
            "scope": "user",
            "llm_provider": "openai"
        }
    )

    await client.post(
        "/api/v1/prompt-templates",
        json={
            "name": "Anthropic Template",
            "description": "For Anthropic",
            "template_text": "Content: {{text}}",
            "variables": [{"name": "text", "label": "Text", "type": "text", "required": True}],
            "scope": "user",
            "llm_provider": "anthropic"
        }
    )

    # Filter by provider
    response = await client.get("/api/v1/prompt-templates?llm_provider=openai")

    assert response.status_code == 200
    data = response.json()
    openai_templates = [t for t in data["templates"] if t["llm_provider"] == "openai"]
    assert len(openai_templates) >= 1


@pytest.mark.asyncio
async def test_list_templates_pagination(authenticated_client):
    """Test template list pagination."""
    client, _ = authenticated_client

    # Create 10 templates
    for i in range(10):
        await client.post(
            "/api/v1/prompt-templates",
            json={
                "name": f"Paginated Template {i}",
                "description": f"Description {i}",
                "template_text": f"Content: {{{{var{i}}}}}",
                "variables": [{"name": f"var{i}", "label": f"Var {i}", "type": "text", "required": True}],
                "scope": "user"
            }
        )

    # Get first page (limit 5)
    response = await client.get("/api/v1/prompt-templates?limit=5&skip=0")
    assert response.status_code == 200
    data = response.json()
    assert len(data["templates"]) == 5
    assert data["skip"] == 0
    assert data["limit"] == 5

    # Get second page
    response = await client.get("/api/v1/prompt-templates?limit=5&skip=5")
    assert response.status_code == 200
    data = response.json()
    assert len(data["templates"]) >= 5
    assert data["skip"] == 5


# Get Template Tests


@pytest.mark.asyncio
async def test_get_template_success(authenticated_client):
    """Test getting a specific template by ID."""
    client, user_data = authenticated_client

    # Create template
    create_response = await client.post(
        "/api/v1/prompt-templates",
        json={
            "name": "Get Test Template",
            "description": "Template for get test",
            "template_text": "Content: {{text}}",
            "variables": [{"name": "text", "label": "Text", "type": "text", "required": True}],
            "scope": "user"
        }
    )
    assert create_response.status_code == 201
    template_id = create_response.json()["_id"]

    # Get template
    response = await client.get(f"/api/v1/prompt-templates/{template_id}")

    assert response.status_code == 200
    data = response.json()
    assert data["_id"] == template_id
    assert data["name"] == "Get Test Template"
    assert data["user_id"] == user_data["user"]["id"]


@pytest.mark.asyncio
async def test_get_template_not_found(authenticated_client):
    """Test getting a non-existent template returns 404."""
    client, _ = authenticated_client

    fake_id = str(ObjectId())
    response = await client.get(f"/api/v1/prompt-templates/{fake_id}")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_other_users_template_fails(authenticated_client, second_user_client):
    """Test that users cannot access other users' private templates."""
    client1, _ = authenticated_client
    client2, _ = second_user_client

    # User 1 creates template
    create_response = await client1.post(
        "/api/v1/prompt-templates",
        json={
            "name": "Private Template",
            "description": "Should not be accessible to user 2",
            "template_text": "Content: {{text}}",
            "variables": [{"name": "text", "label": "Text", "type": "text", "required": True}],
            "scope": "user"
        }
    )
    assert create_response.status_code == 201
    template_id = create_response.json()["_id"]

    # User 2 tries to get it
    response = await client2.get(f"/api/v1/prompt-templates/{template_id}")

    assert response.status_code == 404  # Security: don't reveal existence


# Update Template Tests


@pytest.mark.asyncio
async def test_update_template_success(authenticated_client):
    """Test updating a template successfully."""
    client, _ = authenticated_client

    # Create template
    create_response = await client.post(
        "/api/v1/prompt-templates",
        json={
            "name": "Original Name",
            "description": "Original description",
            "template_text": "Content: {{text}}",
            "variables": [{"name": "text", "label": "Text", "type": "text", "required": True}],
            "scope": "user"
        }
    )
    assert create_response.status_code == 201
    template_id = create_response.json()["_id"]

    # Update template
    response = await client.put(
        f"/api/v1/prompt-templates/{template_id}",
        json={
            "name": "Updated Name",
            "description": "Updated description",
            "temperature": 0.9
        }
    )

    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Updated Name"
    assert data["description"] == "Updated description"
    assert data["temperature"] == 0.9
    assert data["template_text"] == "Content: {{text}}"  # Unchanged


@pytest.mark.asyncio
async def test_update_other_users_template_fails(authenticated_client, second_user_client):
    """Test that users cannot update other users' templates."""
    client1, _ = authenticated_client
    client2, _ = second_user_client

    # User 1 creates template
    create_response = await client1.post(
        "/api/v1/prompt-templates",
        json={
            "name": "User 1 Template",
            "description": "Owned by user 1",
            "template_text": "Content: {{text}}",
            "variables": [{"name": "text", "label": "Text", "type": "text", "required": True}],
            "scope": "user"
        }
    )
    assert create_response.status_code == 201
    template_id = create_response.json()["_id"]

    # User 2 tries to update it
    response = await client2.put(
        f"/api/v1/prompt-templates/{template_id}",
        json={"name": "Hacked Name"}
    )

    assert response.status_code in [403, 404]  # Forbidden or not found


@pytest.mark.asyncio
async def test_update_template_duplicate_name_fails(authenticated_client):
    """Test that updating to a duplicate name fails."""
    client, _ = authenticated_client

    # Create two templates
    await client.post(
        "/api/v1/prompt-templates",
        json={
            "name": "Template A",
            "description": "First template",
            "template_text": "Content: {{text}}",
            "variables": [{"name": "text", "label": "Text", "type": "text", "required": True}],
            "scope": "user"
        }
    )

    create_response = await client.post(
        "/api/v1/prompt-templates",
        json={
            "name": "Template B",
            "description": "Second template",
            "template_text": "Content: {{text}}",
            "variables": [{"name": "text", "label": "Text", "type": "text", "required": True}],
            "scope": "user"
        }
    )
    template_b_id = create_response.json()["_id"]

    # Try to rename B to A (should fail)
    response = await client.put(
        f"/api/v1/prompt-templates/{template_b_id}",
        json={"name": "Template A"}
    )

    assert response.status_code == 409  # Conflict


# Delete Template Tests


@pytest.mark.asyncio
async def test_delete_template_success(authenticated_client):
    """Test deleting a template successfully (soft delete)."""
    client, _ = authenticated_client

    # Create template
    create_response = await client.post(
        "/api/v1/prompt-templates",
        json={
            "name": "To Delete",
            "description": "Will be deleted",
            "template_text": "Content: {{text}}",
            "variables": [{"name": "text", "label": "Text", "type": "text", "required": True}],
            "scope": "user"
        }
    )
    assert create_response.status_code == 201
    template_id = create_response.json()["_id"]

    # Delete template
    response = await client.delete(f"/api/v1/prompt-templates/{template_id}")

    assert response.status_code == 204

    # Verify template no longer accessible
    get_response = await client.get(f"/api/v1/prompt-templates/{template_id}")
    assert get_response.status_code == 404


@pytest.mark.asyncio
async def test_delete_other_users_template_fails(authenticated_client, second_user_client):
    """Test that users cannot delete other users' templates."""
    client1, _ = authenticated_client
    client2, _ = second_user_client

    # User 1 creates template
    create_response = await client1.post(
        "/api/v1/prompt-templates",
        json={
            "name": "User 1 Template",
            "description": "Owned by user 1",
            "template_text": "Content: {{text}}",
            "variables": [{"name": "text", "label": "Text", "type": "text", "required": True}],
            "scope": "user"
        }
    )
    assert create_response.status_code == 201
    template_id = create_response.json()["_id"]

    # User 2 tries to delete it
    response = await client2.delete(f"/api/v1/prompt-templates/{template_id}")

    assert response.status_code in [403, 404]  # Forbidden or not found


# Render Template Tests


@pytest.mark.asyncio
async def test_render_template_success(authenticated_client):
    """Test rendering a template with variable substitution."""
    client, _ = authenticated_client

    # Create template
    create_response = await client.post(
        "/api/v1/prompt-templates",
        json={
            "name": "Render Test",
            "description": "Template for render test",
            "template_text": "Generate content about {{topic}} for {{audience}} with {{tone}} tone.",
            "variables": [
                {"name": "topic", "label": "Topic", "type": "text", "required": True},
                {"name": "audience", "label": "Audience", "type": "text", "required": True},
                {"name": "tone", "label": "Tone", "type": "text", "required": True}
            ],
            "scope": "user"
        }
    )
    assert create_response.status_code == 201
    template_id = create_response.json()["_id"]

    # Render template
    response = await client.post(
        f"/api/v1/prompt-templates/{template_id}/render",
        json={
            "variable_values": {
                "topic": "AI Content Generation",
                "audience": "content marketers",
                "tone": "professional"
            }
        }
    )

    assert response.status_code == 200
    data = response.json()
    assert data["template_id"] == template_id
    assert "AI Content Generation" in data["rendered_text"]
    assert "content marketers" in data["rendered_text"]
    assert "professional" in data["rendered_text"]


@pytest.mark.asyncio
async def test_render_template_missing_required_variable_fails(authenticated_client):
    """Test that rendering without required variables fails."""
    client, _ = authenticated_client

    # Create template
    create_response = await client.post(
        "/api/v1/prompt-templates",
        json={
            "name": "Required Vars",
            "description": "Has required variables",
            "template_text": "Content about {{topic}} and {{detail}}",
            "variables": [
                {"name": "topic", "label": "Topic", "type": "text", "required": True},
                {"name": "detail", "label": "Detail", "type": "text", "required": True}
            ],
            "scope": "user"
        }
    )
    template_id = create_response.json()["_id"]

    # Try to render with missing variable
    response = await client.post(
        f"/api/v1/prompt-templates/{template_id}/render",
        json={
            "variable_values": {
                "topic": "AI"
                # Missing "detail"
            }
        }
    )

    assert response.status_code == 400
    error_data = response.json()
    assert "detail" in error_data["detail"].lower()


@pytest.mark.asyncio
async def test_render_template_increments_usage_count(authenticated_client):
    """Test that rendering a template increments usage counter."""
    client, _ = authenticated_client

    # Create template
    create_response = await client.post(
        "/api/v1/prompt-templates",
        json={
            "name": "Usage Test",
            "description": "Track usage",
            "template_text": "Content: {{text}}",
            "variables": [{"name": "text", "label": "Text", "type": "text", "required": True}],
            "scope": "user"
        }
    )
    template_id = create_response.json()["_id"]

    # Get initial usage count
    get_response = await client.get(f"/api/v1/prompt-templates/{template_id}")
    initial_count = get_response.json()["usage_count"]

    # Render template 3 times
    for _ in range(3):
        await client.post(
            f"/api/v1/prompt-templates/{template_id}/render",
            json={"variable_values": {"text": "test"}}
        )

    # Check usage count increased
    get_response = await client.get(f"/api/v1/prompt-templates/{template_id}")
    final_count = get_response.json()["usage_count"]

    assert final_count == initial_count + 3


# ============================================================
# Plan Gating Tests
# ============================================================


@pytest.mark.asyncio
async def test_free_user_cannot_create_prompt_template(test_db, redis):
    """FREE plan users should be blocked from creating prompt templates."""
    import uuid

    unique_email = f"test-free-{uuid.uuid4().hex[:8]}@example.com"
    ac = AsyncClient(app=app, base_url="http://test")

    try:
        # Register and login — no subscription => defaults to FREE
        await ac.post(
            "/api/v1/auth/register",
            json={
                "email": unique_email,
                "password": "SecurePass123!",
                "first_name": "Free",
                "last_name": "User",
                "accepted_terms": True,
            },
        )
        login_resp = await ac.post(
            "/api/v1/auth/login",
            json={"email": unique_email, "password": "SecurePass123!"},
        )
        ac.headers["Authorization"] = f"Bearer {login_resp.json()['access_token']}"

        response = await ac.post(
            "/api/v1/prompt-templates",
            json={
                "name": "Should Fail",
                "description": "Free user attempt",
                "template_text": "Hello {{name}}",
                "variables": [{"name": "name", "label": "Name", "type": "text", "required": True}],
                "scope": "user",
            },
        )
        assert response.status_code == 403
        assert "upgrade" in response.json()["detail"].lower()
    finally:
        await ac.aclose()


@pytest.mark.asyncio
async def test_starter_user_prompt_template_limit_enforcement(test_db, redis):
    """STARTER plan users should be limited to 5 prompt templates."""
    import uuid

    unique_email = f"test-limit-{uuid.uuid4().hex[:8]}@example.com"
    ac = AsyncClient(app=app, base_url="http://test")

    try:
        await ac.post(
            "/api/v1/auth/register",
            json={
                "email": unique_email,
                "password": "SecurePass123!",
                "first_name": "Starter",
                "last_name": "User",
                "accepted_terms": True,
            },
        )
        login_resp = await ac.post(
            "/api/v1/auth/login",
            json={"email": unique_email, "password": "SecurePass123!"},
        )
        ac.headers["Authorization"] = f"Bearer {login_resp.json()['access_token']}"

        me_resp = await ac.get("/api/v1/users/me")
        user_id = me_resp.json()["id"]
        await _create_subscription(user_id, "starter")

        # Create 5 templates (the STARTER limit)
        for i in range(5):
            resp = await ac.post(
                "/api/v1/prompt-templates",
                json={
                    "name": f"Template {i + 1}",
                    "description": f"Template number {i + 1}",
                    "template_text": f"Content {{{{var{i}}}}}",
                    "variables": [{"name": f"var{i}", "label": f"Var {i}", "type": "text", "required": True}],
                    "scope": "user",
                },
            )
            assert resp.status_code == 201, f"Failed to create template {i + 1}: {resp.text}"

        # 6th template should be rejected
        resp = await ac.post(
            "/api/v1/prompt-templates",
            json={
                "name": "Template 6 - Over Limit",
                "description": "Should be rejected",
                "template_text": "Content {{extra}}",
                "variables": [{"name": "extra", "label": "Extra", "type": "text", "required": True}],
                "scope": "user",
            },
        )
        assert resp.status_code == 403
        assert "limit" in resp.json()["detail"].lower()
    finally:
        await ac.aclose()


@pytest.mark.asyncio
async def test_list_response_includes_plan_limits(authenticated_client):
    """List endpoint should return prompt_template_count and prompt_template_limit."""
    client, _ = authenticated_client

    # Create one template first
    await client.post(
        "/api/v1/prompt-templates",
        json={
            "name": "Limit Check",
            "description": "Check limits in list",
            "template_text": "Hello {{name}}",
            "variables": [{"name": "name", "label": "Name", "type": "text", "required": True}],
            "scope": "user",
        },
    )

    response = await client.get("/api/v1/prompt-templates")
    assert response.status_code == 200
    data = response.json()

    assert "prompt_template_count" in data
    assert "prompt_template_limit" in data
    assert data["prompt_template_count"] >= 1
    assert data["prompt_template_limit"] == 5  # STARTER limit


@pytest.mark.asyncio
async def test_pro_user_has_higher_limit(test_db, redis):
    """PRO plan users should have a limit of 25 prompt templates."""
    import uuid

    unique_email = f"test-pro-{uuid.uuid4().hex[:8]}@example.com"
    ac = AsyncClient(app=app, base_url="http://test")

    try:
        await ac.post(
            "/api/v1/auth/register",
            json={
                "email": unique_email,
                "password": "SecurePass123!",
                "first_name": "Pro",
                "last_name": "User",
                "accepted_terms": True,
            },
        )
        login_resp = await ac.post(
            "/api/v1/auth/login",
            json={"email": unique_email, "password": "SecurePass123!"},
        )
        ac.headers["Authorization"] = f"Bearer {login_resp.json()['access_token']}"

        me_resp = await ac.get("/api/v1/users/me")
        user_id = me_resp.json()["id"]
        await _create_subscription(user_id, "pro")

        # PRO user should see limit of 25
        response = await ac.get("/api/v1/prompt-templates")
        assert response.status_code == 200
        data = response.json()
        assert data["prompt_template_limit"] == 25

        # Should be able to create at least 6 (more than STARTER's 5)
        for i in range(6):
            resp = await ac.post(
                "/api/v1/prompt-templates",
                json={
                    "name": f"Pro Template {i + 1}",
                    "description": f"Pro template {i + 1}",
                    "template_text": f"Pro {{{{var{i}}}}}",
                    "variables": [{"name": f"var{i}", "label": f"Var {i}", "type": "text", "required": True}],
                    "scope": "user",
                },
            )
            assert resp.status_code == 201, f"PRO user should create 6+ templates but failed at {i + 1}: {resp.text}"
    finally:
        await ac.aclose()
