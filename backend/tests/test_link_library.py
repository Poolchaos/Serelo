# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Integration tests for link library management endpoints."""
import pytest
import pytest_asyncio
import io
from bson import ObjectId
from httpx import AsyncClient
from typing import AsyncGenerator
from datetime import datetime, timedelta

from app.main import app
from app.db.mongodb import get_database
from app.models.billing import PlanType, SubscriptionStatus


# Note: test_project fixture already exists in conftest.py, so we don't need to redefine it


@pytest_asyncio.fixture
async def starter_subscription(authenticated_client, db):
    """Create a STARTER subscription for the authenticated user."""
    # Get user ID from the authenticated client's token
    auth_header = authenticated_client.headers.get("Authorization", "")
    token = auth_header.replace("Bearer ", "")

    # Decode token to get user_id
    from jose import jwt
    from app.core.config import settings
    payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    user_id = ObjectId(payload["sub"])

    # Create STARTER subscription
    subscription = {
        "user_id": user_id,
        "plan_type": PlanType.STARTER,
        "status": SubscriptionStatus.ACTIVE,
        "words_used": 0,
        "words_limit": 150000,
        "billing_cycle_start": datetime.utcnow(),
        "billing_cycle_end": datetime.utcnow() + timedelta(days=30),
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
        "cancel_at_period_end": False
    }

    result = await db.subscriptions.insert_one(subscription)
    subscription["_id"] = result.inserted_id

    yield subscription

    # Cleanup
    await db.subscriptions.delete_one({"_id": subscription["_id"]})


@pytest_asyncio.fixture
async def second_user_subscription(second_user_client, db):
    """Create a STARTER subscription for the second user."""
    # Get user ID from the second user client's token
    auth_header = second_user_client.headers.get("Authorization", "")
    token = auth_header.replace("Bearer ", "")

    # Decode token to get user_id
    from jose import jwt
    from app.core.config import settings
    payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    user_id = ObjectId(payload["sub"])

    # Create STARTER subscription
    subscription = {
        "user_id": user_id,
        "plan_type": PlanType.STARTER,
        "status": SubscriptionStatus.ACTIVE,
        "words_used": 0,
        "words_limit": 150000,
        "billing_cycle_start": datetime.utcnow(),
        "billing_cycle_end": datetime.utcnow() + timedelta(days=30),
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
        "cancel_at_period_end": False
    }

    result = await db.subscriptions.insert_one(subscription)
    subscription["_id"] = result.inserted_id

    yield subscription

    # Cleanup
    await db.subscriptions.delete_one({"_id": subscription["_id"]})


@pytest_asyncio.fixture
async def test_link_data() -> dict:
    """Sample link data for testing."""
    return {
        "sourcePage": "OAuth 2.0 Guide",
        "targetUrl": "/guides/oauth",
        "anchorTexts": ["OAuth", "OAuth 2.0", "OAuth authentication"],
        "priority": "high"
    }


# ============================================================================
# Create Link Tests
# ============================================================================

@pytest.mark.asyncio
async def test_create_link_success(authenticated_client, starter_subscription, test_project, test_link_data):
    """Test creating a link opportunity successfully."""
    project_id = test_project["id"]

    response = await authenticated_client.post(
        f"/api/v1/projects/{project_id}/links",
        json=test_link_data
    )

    assert response.status_code == 201
    data = response.json()

    assert data["_id"] is not None
    assert data["projectId"] == project_id
    assert data["sourcePage"] == test_link_data["sourcePage"]
    assert data["targetUrl"] == test_link_data["targetUrl"]
    assert data["anchorTexts"] == test_link_data["anchorTexts"]
    assert data["priority"] == test_link_data["priority"]
    assert "createdAt" in data
    assert "updatedAt" in data


@pytest.mark.asyncio
async def test_create_link_duplicate_target_url(authenticated_client, starter_subscription, test_project, test_link_data):
    """Test that duplicate target URLs are rejected."""
    project_id = test_project["id"]

    # Create first link
    response1 = await authenticated_client.post(
        f"/api/v1/projects/{project_id}/links",
        json=test_link_data
    )
    assert response1.status_code == 201

    # Try to create duplicate
    response2 = await authenticated_client.post(
        f"/api/v1/projects/{project_id}/links",
        json=test_link_data
    )
    assert response2.status_code == 409
    assert "already exists" in response2.json()["detail"]


@pytest.mark.asyncio
async def test_create_link_invalid_url_format(authenticated_client, starter_subscription, test_project):
    """Test that invalid URL formats are rejected."""
    client = authenticated_client
    project_id = test_project["id"]

    response = await client.post(
        f"/api/v1/projects/{project_id}/links",
        json={
            "sourcePage": "Test Page",
            "targetUrl": "not-a-valid-url",  # Invalid
            "anchorTexts": ["test"],
            "priority": "medium"
        }
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_link_empty_anchor_texts(authenticated_client, starter_subscription, test_project):
    """Test that empty anchor texts are rejected."""
    client = authenticated_client
    project_id = test_project["id"]

    response = await client.post(
        f"/api/v1/projects/{project_id}/links",
        json={
            "sourcePage": "Test Page",
            "targetUrl": "/test",
            "anchorTexts": ["", "  "],  # Empty strings
            "priority": "medium"
        }
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_link_no_anchor_texts(authenticated_client, starter_subscription, test_project):
    """Test that at least one anchor text is required."""
    client = authenticated_client
    project_id = test_project["id"]

    response = await client.post(
        f"/api/v1/projects/{project_id}/links",
        json={
            "sourcePage": "Test Page",
            "targetUrl": "/test",
            "anchorTexts": [],  # Empty list
            "priority": "medium"
        }
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_link_project_not_found(authenticated_client, starter_subscription):
    """Test creating link with non-existent project."""
    client = authenticated_client
    fake_project_id = str(ObjectId())

    response = await client.post(
        f"/api/v1/projects/{fake_project_id}/links",
        json={
            "sourcePage": "Test Page",
            "targetUrl": "/test",
            "anchorTexts": ["test"],
            "priority": "medium"
        }
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_create_link_unauthorized(authenticated_client, test_link_data):
    """Test creating link without authentication."""
    # First create a project with auth
    project_response = await authenticated_client.post(
        "/api/v1/projects",
        json={"name": "Test Project", "description": "Test"}
    )
    project_id = project_response.json()["id"]

    # Now try to create link WITHOUT auth
    client = AsyncClient(app=app, base_url="http://test")
    response = await client.post(
        f"/api/v1/projects/{project_id}/links",
        json=test_link_data
    )

    # Should be 401 (Unauthorized) or 403 (Forbidden)
    assert response.status_code in [401, 403]
    await client.aclose()


# ============================================================================
# List Links Tests
# ============================================================================

@pytest.mark.asyncio
async def test_list_links_empty(authenticated_client, starter_subscription, test_project):
    """Test listing links when none exist."""
    client = authenticated_client
    project_id = test_project["id"]

    response = await client.get(f"/api/v1/projects/{project_id}/links")

    assert response.status_code == 200
    data = response.json()

    assert data["links"] == []
    assert data["total"] == 0
    assert data["page"] == 1
    assert data["hasMore"] is False


@pytest.mark.asyncio
async def test_list_links_with_data(authenticated_client, starter_subscription, test_project):
    """Test listing links with multiple entries."""
    client = authenticated_client
    project_id = test_project["id"]

    # Create 3 links
    links = [
        {
            "sourcePage": f"Page {i}",
            "targetUrl": f"/page-{i}",
            "anchorTexts": [f"link {i}"],
            "priority": "medium"
        }
        for i in range(3)
    ]

    for link in links:
        await client.post(f"/api/v1/projects/{project_id}/links", json=link)

    # List links
    response = await client.get(f"/api/v1/projects/{project_id}/links")

    assert response.status_code == 200
    data = response.json()

    assert len(data["links"]) == 3
    assert data["total"] == 3
    assert data["hasMore"] is False


@pytest.mark.asyncio
async def test_list_links_pagination(authenticated_client, starter_subscription, test_project):
    """Test pagination for links."""
    client = authenticated_client
    project_id = test_project["id"]

    # Create 10 links
    for i in range(10):
        await client.post(
            f"/api/v1/projects/{project_id}/links",
            json={
                "sourcePage": f"Page {i}",
                "targetUrl": f"/page-{i}",
                "anchorTexts": [f"link {i}"],
                "priority": "medium"
            }
        )

    # Get page 1 (page_size=5)
    response1 = await client.get(
        f"/api/v1/projects/{project_id}/links?page=1&page_size=5"
    )
    assert response1.status_code == 200
    data1 = response1.json()

    assert len(data1["links"]) == 5
    assert data1["total"] == 10
    assert data1["page"] == 1
    assert data1["hasMore"] is True

    # Get page 2
    response2 = await client.get(
        f"/api/v1/projects/{project_id}/links?page=2&page_size=5"
    )
    assert response2.status_code == 200
    data2 = response2.json()

    assert len(data2["links"]) == 5
    assert data2["page"] == 2
    assert data2["hasMore"] is False


@pytest.mark.asyncio
async def test_list_links_filter_by_priority(authenticated_client, starter_subscription, test_project):
    """Test filtering links by priority."""
    client = authenticated_client
    project_id = test_project["id"]

    # Create links with different priorities
    await client.post(
        f"/api/v1/projects/{project_id}/links",
        json={
            "sourcePage": "High Priority Page",
            "targetUrl": "/high",
            "anchorTexts": ["high"],
            "priority": "high"
        }
    )
    await client.post(
        f"/api/v1/projects/{project_id}/links",
        json={
            "sourcePage": "Low Priority Page",
            "targetUrl": "/low",
            "anchorTexts": ["low"],
            "priority": "low"
        }
    )

    # Filter by high priority
    response = await client.get(
        f"/api/v1/projects/{project_id}/links?priority=high"
    )

    assert response.status_code == 200
    data = response.json()

    assert len(data["links"]) == 1
    assert data["links"][0]["priority"] == "high"


@pytest.mark.asyncio
async def test_list_links_search(authenticated_client, starter_subscription, test_project):
    """Test searching links by source page or target URL."""
    client = authenticated_client
    project_id = test_project["id"]

    # Create links
    await client.post(
        f"/api/v1/projects/{project_id}/links",
        json={
            "sourcePage": "OAuth Guide",
            "targetUrl": "/oauth",
            "anchorTexts": ["oauth"],
            "priority": "high"
        }
    )
    await client.post(
        f"/api/v1/projects/{project_id}/links",
        json={
            "sourcePage": "API Security",
            "targetUrl": "/api-security",
            "anchorTexts": ["api"],
            "priority": "medium"
        }
    )

    # Search for "oauth"
    response = await client.get(
        f"/api/v1/projects/{project_id}/links?search=oauth"
    )

    assert response.status_code == 200
    data = response.json()

    assert len(data["links"]) == 1
    assert "oauth" in data["links"][0]["sourcePage"].lower()


# ============================================================================
# Get Single Link Tests
# ============================================================================

@pytest.mark.asyncio
async def test_get_link_success(authenticated_client, starter_subscription, test_project, test_link_data):
    """Test getting a single link."""
    client = authenticated_client
    project_id = test_project["id"]

    # Create link
    create_response = await client.post(
        f"/api/v1/projects/{project_id}/links",
        json=test_link_data
    )
    link_id = create_response.json()["_id"]

    # Get link
    response = await client.get(
        f"/api/v1/projects/{project_id}/links/{link_id}"
    )

    assert response.status_code == 200
    data = response.json()

    assert data["_id"] == link_id
    assert data["sourcePage"] == test_link_data["sourcePage"]


@pytest.mark.asyncio
async def test_get_link_not_found(authenticated_client, starter_subscription, test_project):
    """Test getting non-existent link."""
    client = authenticated_client
    project_id = test_project["id"]
    fake_link_id = str(ObjectId())

    response = await client.get(
        f"/api/v1/projects/{project_id}/links/{fake_link_id}"
    )

    assert response.status_code == 404


# ============================================================================
# Update Link Tests
# ============================================================================

@pytest.mark.asyncio
async def test_update_link_success(authenticated_client, starter_subscription, test_project, test_link_data):
    """Test updating a link."""
    client = authenticated_client
    project_id = test_project["id"]

    # Create link
    create_response = await client.post(
        f"/api/v1/projects/{project_id}/links",
        json=test_link_data
    )
    link_id = create_response.json()["_id"]

    # Update link
    update_data = {
        "sourcePage": "Updated OAuth Guide",
        "priority": "low"
    }
    response = await client.put(
        f"/api/v1/projects/{project_id}/links/{link_id}",
        json=update_data
    )

    assert response.status_code == 200
    data = response.json()

    assert data["sourcePage"] == update_data["sourcePage"]
    assert data["priority"] == update_data["priority"]
    assert data["targetUrl"] == test_link_data["targetUrl"]  # Unchanged


@pytest.mark.asyncio
async def test_update_link_duplicate_target_url(authenticated_client, starter_subscription, test_project):
    """Test that updating to duplicate target URL is rejected."""
    client = authenticated_client
    project_id = test_project["id"]

    # Create two links
    link1_response = await client.post(
        f"/api/v1/projects/{project_id}/links",
        json={
            "sourcePage": "Page 1",
            "targetUrl": "/page-1",
            "anchorTexts": ["page 1"],
            "priority": "medium"
        }
    )
    link1_id = link1_response.json()["_id"]

    await client.post(
        f"/api/v1/projects/{project_id}/links",
        json={
            "sourcePage": "Page 2",
            "targetUrl": "/page-2",
            "anchorTexts": ["page 2"],
            "priority": "medium"
        }
    )

    # Try to update link1 to use link2's target URL
    response = await client.put(
        f"/api/v1/projects/{project_id}/links/{link1_id}",
        json={"targetUrl": "/page-2"}
    )

    assert response.status_code == 409


@pytest.mark.asyncio
async def test_update_link_not_found(authenticated_client, starter_subscription, test_project):
    """Test updating non-existent link."""
    client = authenticated_client
    project_id = test_project["id"]
    fake_link_id = str(ObjectId())

    response = await client.put(
        f"/api/v1/projects/{project_id}/links/{fake_link_id}",
        json={"sourcePage": "Updated"}
    )

    assert response.status_code == 404


# ============================================================================
# Delete Link Tests
# ============================================================================

@pytest.mark.asyncio
async def test_delete_link_success(authenticated_client, starter_subscription, test_project, test_link_data):
    """Test deleting a link."""
    client = authenticated_client
    project_id = test_project["id"]

    # Create link
    create_response = await client.post(
        f"/api/v1/projects/{project_id}/links",
        json=test_link_data
    )
    link_id = create_response.json()["_id"]

    # Delete link
    response = await client.delete(
        f"/api/v1/projects/{project_id}/links/{link_id}"
    )

    assert response.status_code == 204

    # Verify deleted
    get_response = await client.get(
        f"/api/v1/projects/{project_id}/links/{link_id}"
    )
    assert get_response.status_code == 404


@pytest.mark.asyncio
async def test_delete_link_not_found(authenticated_client, starter_subscription, test_project):
    """Test deleting non-existent link."""
    client = authenticated_client
    project_id = test_project["id"]
    fake_link_id = str(ObjectId())

    response = await client.delete(
        f"/api/v1/projects/{project_id}/links/{fake_link_id}"
    )

    assert response.status_code == 404


# ============================================================================
# CSV Import Tests
# ============================================================================

@pytest.mark.asyncio
async def test_csv_import_success(authenticated_client, starter_subscription, test_project):
    """Test successful CSV import."""
    client = authenticated_client
    project_id = test_project["id"]

    csv_content = """sourcePage,targetUrl,anchorTexts,priority
OAuth Guide,/guides/oauth,OAuth|OAuth 2.0|OAuth authentication,high
API Security,/guides/api-security,API security|secure API,medium
Python Tutorial,/tutorials/python,Python|Python programming,low"""

    files = {"file": ("links.csv", io.BytesIO(csv_content.encode()), "text/csv")}

    response = await client.post(
        f"/api/v1/projects/{project_id}/links/import-csv",
        files=files
    )

    assert response.status_code == 200
    data = response.json()

    assert data["imported"] == 3
    assert data["skipped"] == 0
    assert len(data["errors"]) == 0

    # Verify links were created
    list_response = await client.get(f"/api/v1/projects/{project_id}/links")
    assert list_response.json()["total"] == 3


@pytest.mark.asyncio
async def test_csv_import_skip_duplicates(authenticated_client, starter_subscription, test_project):
    """Test CSV import skips duplicates."""
    client = authenticated_client
    project_id = test_project["id"]

    # First import
    csv_content1 = """sourcePage,targetUrl,anchorTexts,priority
OAuth Guide,/guides/oauth,OAuth,high"""

    files1 = {"file": ("links1.csv", io.BytesIO(csv_content1.encode()), "text/csv")}
    response1 = await client.post(
        f"/api/v1/projects/{project_id}/links/import-csv",
        files=files1
    )
    assert response1.json()["imported"] == 1

    # Second import with duplicate
    csv_content2 = """sourcePage,targetUrl,anchorTexts,priority
OAuth Guide,/guides/oauth,OAuth,high
API Security,/guides/api,API,medium"""

    files2 = {"file": ("links2.csv", io.BytesIO(csv_content2.encode()), "text/csv")}
    response2 = await client.post(
        f"/api/v1/projects/{project_id}/links/import-csv",
        files=files2
    )

    data2 = response2.json()
    assert data2["imported"] == 1  # Only API Security
    assert data2["skipped"] == 1  # OAuth Guide skipped


@pytest.mark.asyncio
async def test_csv_import_validation_errors(authenticated_client, starter_subscription, test_project):
    """Test CSV import with validation errors."""
    client = authenticated_client
    project_id = test_project["id"]

    csv_content = """sourcePage,targetUrl,anchorTexts,priority
,/guides/oauth,OAuth,high
Valid Page,invalid-url,Test,medium
Another Page,/valid,,high"""

    files = {"file": ("links.csv", io.BytesIO(csv_content.encode()), "text/csv")}

    response = await client.post(
        f"/api/v1/projects/{project_id}/links/import-csv",
        files=files
    )

    assert response.status_code == 200
    data = response.json()

    assert data["imported"] == 0
    assert data["skipped"] == 3
    assert len(data["errors"]) == 3


@pytest.mark.asyncio
async def test_csv_import_missing_headers(authenticated_client, starter_subscription, test_project):
    """Test CSV import with missing required headers."""
    client = authenticated_client
    project_id = test_project["id"]

    csv_content = """sourcePage,targetUrl
OAuth Guide,/guides/oauth"""

    files = {"file": ("links.csv", io.BytesIO(csv_content.encode()), "text/csv")}

    response = await client.post(
        f"/api/v1/projects/{project_id}/links/import-csv",
        files=files
    )

    assert response.status_code == 400
    assert "anchorTexts" in response.json()["detail"]


@pytest.mark.asyncio
async def test_csv_import_not_csv_file(authenticated_client, starter_subscription, test_project):
    """Test CSV import with non-CSV file."""
    client = authenticated_client
    project_id = test_project["id"]

    files = {"file": ("links.txt", io.BytesIO(b"not a csv"), "text/plain")}

    response = await client.post(
        f"/api/v1/projects/{project_id}/links/import-csv",
        files=files
    )

    assert response.status_code == 400
    assert "CSV" in response.json()["detail"]


# ============================================================================
# Authorization Tests
# ============================================================================

@pytest.mark.asyncio
async def test_access_other_users_links(authenticated_client, second_user_client, test_project, starter_subscription, second_user_subscription):
    """Test that users cannot access other users' links."""
    project_id = test_project["id"]

    # User 1 creates a link
    create_response = await authenticated_client.post(
        f"/api/v1/projects/{project_id}/links",
        json={
            "sourcePage": "Private Link",
            "targetUrl": "/private",
            "anchorTexts": ["private"],
            "priority": "high"
        }
    )
    assert create_response.status_code == 201
    link_id = create_response.json()["_id"]

    # User 2 tries to access user 1's link
    response = await second_user_client.get(
        f"/api/v1/projects/{project_id}/links/{link_id}"
    )

    # Should fail because user 2 doesn't own the project
    assert response.status_code == 404


# ============================================================================
# Plan Gating Tests - FREE users should not access Links feature
# ============================================================================

@pytest.mark.asyncio
async def test_free_user_blocked_from_listing_links(authenticated_client, test_project):
    """FREE users (no subscription) should get 403 when trying to list links."""
    project_id = test_project["id"]

    # Try to list links without a subscription (user is FREE tier)
    response = await authenticated_client.get(
        f"/api/v1/projects/{project_id}/links"
    )

    # Should be 403 Forbidden - feature requires STARTER+
    assert response.status_code == 403
    detail = response.json()["detail"]
    assert "upgrade" in detail.lower() or "plan" in detail.lower() or "starter" in detail.lower()


@pytest.mark.asyncio
async def test_free_user_blocked_from_creating_links(authenticated_client, test_project):
    """FREE users (no subscription) should get 403 when trying to create links."""
    project_id = test_project["id"]

    # Try to create link without a subscription
    response = await authenticated_client.post(
        f"/api/v1/projects/{project_id}/links",
        json={
            "sourcePage": "Test Page",
            "targetUrl": "/test",
            "anchorTexts": ["test"],
            "priority": "medium"
        }
    )

    # Should be 403 Forbidden - feature requires STARTER+
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_starter_user_can_access_links(authenticated_client, starter_subscription, test_project):
    """STARTER users should be able to access links feature."""
    project_id = test_project["id"]

    # List links should work for STARTER users
    response = await authenticated_client.get(
        f"/api/v1/projects/{project_id}/links"
    )

    assert response.status_code == 200
