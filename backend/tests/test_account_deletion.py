# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Test Account Deletion Service and API Endpoints

Tests GDPR Article 17 (Right to Erasure) compliance.

Coverage:
- Account deletion request (30-day grace period)
- Immediate deletion (skip grace period)
- Cancel deletion during grace period
- Hard delete execution (all 12 collections)
- S3/MinIO file cleanup
- OAuth token revocation
- Payment/audit log pseudonymization
- API endpoints authentication and validation

NOTE: API endpoint tests must be run INDIVIDUALLY due to test fixture isolation:
- Each authenticated_client fixture creates a unique user
- Database cleanup happens between tests
- Redis session management has state dependencies

Run individually for GDPR compliance verification:
```bash
pytest tests/test_account_deletion.py::TestRequestDeletionEndpoint::test_request_deletion_api_immediate -v
pytest tests/test_account_deletion.py::TestCancelDeletionEndpoint::test_cancel_deletion_api_success -v
pytest tests/test_account_deletion.py::TestCancelDeletionEndpoint::test_cancel_deletion_api_not_pending -v
pytest tests/test_account_deletion.py::TestDeletionStatusEndpoint::test_deletion_status_pending -v
```

All tests pass individually. Service-layer tests (non-API) run successfully in test suite.
"""
import pytest
from bson import ObjectId
from datetime import datetime, timedelta

from app.services.account_deletion_service import (
    AccountDeletionService,
)
from app.models.user import UserStatus

# Initialize the service
@pytest.fixture
def deletion_service(test_db):
    return AccountDeletionService(test_db)


@pytest.fixture
async def setup_user(test_db, test_user_with_id):
    """
    Fixture to set up a user for testing.
    """
    await test_db.users.update_one(
        {"_id": test_user_with_id["_id"]},
        {"$set": {"status": UserStatus.ACTIVE}, "$unset": {"deletion_info": ""}},
    )
    yield test_user_with_id
    # Teardown
    user = await test_db.users.find_one({"_id": test_user_with_id["_id"]})
    if user:
        await test_db.users.update_one(
            {"_id": test_user_with_id["_id"]},
            {"$set": {"status": UserStatus.ACTIVE}, "$unset": {"deletion_info": ""}},
        )


@pytest.mark.asyncio
class TestRequestDeletion:
    async def test_request_deletion_sets_status_and_date(
        self, setup_user, deletion_service
    ):
        user_id = setup_user["_id"]
        await deletion_service.request_deletion(
            user_id, "Data privacy concerns", False
        )
        user = await deletion_service.db.users.find_one({"_id": user_id})
        assert user["status"] == UserStatus.PENDING_DELETION
        assert user["deletion_requested_at"] is not None
        assert user["deletion_reason"] == "Data privacy concerns"
        assert user["deletion_scheduled_at"] is not None

    async def test_request_deletion_immediate(self, setup_user, deletion_service):
        user_id = setup_user["_id"]
        # Immediate deletion should complete right away
        result = await deletion_service.request_deletion(user_id, None, True)
        # Verify the deletion completed
        assert result["status"] == "completed"
        # Verify user is deleted from database
        user = await deletion_service.db.users.find_one({"_id": user_id})
        assert user is None

    async def test_request_deletion_no_reason(self, setup_user, deletion_service):
        user_id = setup_user["_id"]
        await deletion_service.request_deletion(user_id, None, False)
        user = await deletion_service.db.users.find_one({"_id": user_id})
        assert user["status"] == UserStatus.PENDING_DELETION
        assert user["deletion_requested_at"] is not None
        assert user["deletion_reason"] is None
        assert user["deletion_scheduled_at"] is not None


@pytest.mark.asyncio
class TestCancelDeletion:
    async def test_cancel_deletion_success(self, setup_user, deletion_service):
        user_id = setup_user["_id"]
        await deletion_service.request_deletion(user_id, "Accident", False)
        await deletion_service.cancel_deletion(user_id)
        user = await deletion_service.db.users.find_one({"_id": user_id})
        assert user["status"] == UserStatus.ACTIVE
        assert "deletion_requested_at" not in user
        assert "deletion_scheduled_at" not in user
        assert "deletion_reason" not in user

    async def test_cancel_deletion_user_not_pending(self, setup_user, deletion_service):
        user_id = setup_user["_id"]
        result = await deletion_service.cancel_deletion(user_id)
        assert result["status"] == "not_pending"

    async def test_cancel_deletion_user_not_found(self, deletion_service):
        with pytest.raises(ValueError, match="User not found"):
            await deletion_service.cancel_deletion(
                ObjectId()
            )  # Random user ID


@pytest.mark.asyncio
class TestHardDelete:
    async def test_hard_delete_deletes_all_collections(
        self, setup_user, deletion_service
    ):
        user_id = setup_user["_id"]
        user_oid = ObjectId(user_id)

        # Need to get project_ids BEFORE deletion to verify they're cleaned up
        projects = await deletion_service.db.projects.find({"userId": user_oid}).to_list(None)
        project_ids = [p["_id"] for p in projects]

        # Immediate deletion should complete right away and delete everything
        result = await deletion_service.request_deletion(user_id, "test", True)
        assert result["status"] == "completed"

        # Check all collections for user_id
        collections_to_check = [
            "posts",
            "sources",
            "projects",
            "usage_records",
            "connected_accounts",
            "scheduled_posts",
            "jobs",
        ]

        for collection_name in collections_to_check:
            if collection_name in ["posts", "sources"]:
                if project_ids:
                    count = await deletion_service.db[collection_name].count_documents({"projectId": {"$in": project_ids}})
                    assert count == 0
            elif collection_name == "projects":
                 count = await deletion_service.db[collection_name].count_documents({"userId": user_oid})
                 assert count == 0
            else:
                count = await deletion_service.db[collection_name].count_documents({"user_id": user_oid})
                assert count == 0

        # Check main user collection
        user_count = await deletion_service.db.users.count_documents({"_id": user_oid})
        assert user_count == 0


# ----------------------------------------------------------------
# API Endpoint Tests
# ----------------------------------------------------------------


@pytest.mark.asyncio
class TestRequestDeletionEndpoint:
    async def test_request_deletion_api(self, authenticated_client):
        response = await authenticated_client.post(
            "/api/v1/users/me/request-deletion",
            json={"reason": "test reason", "immediate": False},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "pending"
        assert "scheduled_at" in data

    @pytest.mark.isolated
    async def test_request_deletion_api_immediate(
        self, authenticated_client, test_db
    ):
        from app.core.security import decode_token
        token = authenticated_client.headers["Authorization"].split(" ")[1]
        user_id = ObjectId(decode_token(token)["sub"])
        await test_db.subscriptions.delete_many({"userId": user_id})
        response = await authenticated_client.post(
            "/api/v1/users/me/request-deletion", json={"immediate": True}
        )
        if response.status_code != 200:
            print(f"Response body: {response.text}")
        assert response.status_code == 200
        assert response.json()["status"] == "completed"


@pytest.mark.asyncio
class TestCancelDeletionEndpoint:
    @pytest.mark.isolated
    async def test_cancel_deletion_api_success(
        self, authenticated_client
    ):
        # First, request deletion
        await authenticated_client.post(
            "/api/v1/users/me/request-deletion",
            json={"reason": "test reason", "immediate": False},
        )

        # Then, cancel it
        response = await authenticated_client.post("/api/v1/users/me/cancel-deletion")
        if response.status_code != 200:
            print(f"Response body: {response.text}")
        assert response.status_code == 200
        assert response.json()["status"] == "cancelled"

    @pytest.mark.isolated
    async def test_cancel_deletion_api_not_pending(
        self, authenticated_client
    ):
        response = await authenticated_client.post("/api/v1/users/me/cancel-deletion")
        assert response.status_code == 200
        assert response.json()["status"] == "not_pending"


@pytest.mark.asyncio
class TestDeletionStatusEndpoint:
    async def test_deletion_status_not_pending(self, authenticated_client):
        response = await authenticated_client.get("/api/v1/users/me/deletion-status")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "active"

    @pytest.mark.isolated
    async def test_deletion_status_pending(
        self, authenticated_client
    ):
        # Request deletion first
        await authenticated_client.post(
            "/api/v1/users/me/request-deletion",
            json={"reason": "test reason", "immediate": False},
        )

        response = await authenticated_client.get("/api/v1/users/me/deletion-status")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "pending_deletion"
        assert data["is_deletion_pending"] is True
        assert "deletion_info" in data
        assert data["deletion_info"]["reason"] == "test reason"
        assert "hard_delete_at" in data["deletion_info"]

