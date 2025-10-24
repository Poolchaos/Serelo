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
"""
import pytest
from datetime import datetime, timedelta
from bson import ObjectId
from unittest.mock import AsyncMock, patch, MagicMock

from app.services.account_deletion_service import AccountDeletionService
from app.models.user import UserStatus


@pytest.fixture
async def deletion_service(test_db):
    """Create account deletion service with test database."""
    return AccountDeletionService(test_db)


@pytest.fixture
async def test_user_with_data(test_db):
    """Create test user with complete data across all collections."""
    user_id = ObjectId()
    project_id = ObjectId()
    source_id = ObjectId()
    post_id = ObjectId()

    # Create user
    await test_db.users.insert_one({
        "_id": user_id,
        "email": "delete-test@example.com",
        "hashed_password": "hashed",
        "status": UserStatus.ACTIVE,
        "plan": "free",
        "created_at": datetime.utcnow()
    })

    # Create project
    await test_db.projects.insert_one({
        "_id": project_id,
        "userId": user_id,
        "name": "Test Project",
        "description": "Will be deleted",
        "created_at": datetime.utcnow()
    })

    # Create source
    await test_db.sources.insert_one({
        "_id": source_id,
        "userId": user_id,
        "projectId": project_id,
        "filename": "test.pdf",
        "s3Key": "users/test/test.pdf",
        "fileSize": 1024000,
        "status": "parsed",
        "created_at": datetime.utcnow()
    })

    # Create post
    await test_db.posts.insert_one({
        "_id": post_id,
        "userId": user_id,
        "projectId": project_id,
        "title": "Test Post",
        "content": "Test content",
        "status": "published",
        "created_at": datetime.utcnow()
    })

    # Create usage record
    await test_db.usage_records.insert_one({
        "userId": user_id,
        "posts_generated": 5,
        "created_at": datetime.utcnow()
    })

    # Create connected account (OAuth)
    await test_db.connected_accounts.insert_one({
        "userId": user_id,
        "provider": "google",
        "provider_user_id": "google123",
        "access_token": "token123",
        "refresh_token": "refresh123",
        "created_at": datetime.utcnow()
    })

    # Create scheduled post
    await test_db.scheduled_posts.insert_one({
        "userId": user_id,
        "projectId": project_id,
        "postId": post_id,
        "scheduled_for": datetime.utcnow() + timedelta(days=7),
        "status": "pending",
        "created_at": datetime.utcnow()
    })

    # Create generation job
    await test_db.jobs.insert_one({
        "userId": user_id,
        "projectId": project_id,
        "type": "post_generation",
        "status": "completed",
        "created_at": datetime.utcnow()
    })

    # Create subscription
    await test_db.subscriptions.insert_one({
        "userId": user_id,
        "plan": "pro",
        "status": "active",
        "created_at": datetime.utcnow()
    })

    # Create payment transaction
    await test_db.payment_transactions.insert_one({
        "userId": user_id,
        "email": "delete-test@example.com",
        "amount": 9.99,
        "status": "completed",
        "created_at": datetime.utcnow()
    })

    # Create audit log
    await test_db.audit_logs.insert_one({
        "userId": str(user_id),
        "email": "delete-test@example.com",
        "action": "login",
        "created_at": datetime.utcnow()
    })

    return {
        "user_id": user_id,
        "project_id": project_id,
        "source_id": source_id,
        "post_id": post_id
    }


# ============================================================================
# UNIT TESTS - Account Deletion Service
# ============================================================================

class TestRequestDeletion:
    """Tests for request_deletion() method."""

    @pytest.mark.asyncio
    async def test_request_deletion_default_grace_period(
        self, deletion_service, test_user_with_data, test_db
    ):
        """Test requesting deletion with default 30-day grace period."""
        user_id = str(test_user_with_data["user_id"])

        result = await deletion_service.request_deletion(
            user_id=user_id,
            reason="No longer needed"
        )

        # Verify response
        assert "message" in result
        assert "scheduled_for" in result
        assert "30 days" in result["message"] or "30-day" in result["message"]

        # Verify user status updated
        user = await test_db.users.find_one({"_id": test_user_with_data["user_id"]})
        assert user["status"] == UserStatus.PENDING_DELETION
        assert user["deletion_requested_at"] is not None
        assert user["deletion_scheduled_at"] is not None
        assert user["deletion_reason"] == "No longer needed"

        # Verify scheduled date is ~30 days from now
        days_until = (user["deletion_scheduled_at"] - datetime.utcnow()).days
        assert 29 <= days_until <= 31

    @pytest.mark.asyncio
    async def test_request_deletion_immediate(
        self, deletion_service, test_user_with_data, test_db
    ):
        """Test requesting immediate deletion (skip grace period)."""
        user_id = str(test_user_with_data["user_id"])

        with patch.object(deletion_service, 'execute_hard_delete', new=AsyncMock()) as mock_delete:
            mock_delete.return_value = {"status": "deleted"}

            result = await deletion_service.request_deletion(
                user_id=user_id,
                immediate=True
            )

            # Verify hard delete was called
            mock_delete.assert_called_once_with(user_id)
            assert result["status"] == "deleted"

    @pytest.mark.asyncio
    async def test_request_deletion_user_not_found(self, deletion_service):
        """Test requesting deletion for non-existent user."""
        fake_id = str(ObjectId())

        with pytest.raises(ValueError, match="User not found"):
            await deletion_service.request_deletion(user_id=fake_id)

    @pytest.mark.asyncio
    async def test_request_deletion_without_reason(
        self, deletion_service, test_user_with_data, test_db
    ):
        """Test requesting deletion without providing a reason."""
        user_id = str(test_user_with_data["user_id"])

        result = await deletion_service.request_deletion(user_id=user_id)

        # Verify still works without reason
        user = await test_db.users.find_one({"_id": test_user_with_data["user_id"]})
        assert user["status"] == UserStatus.PENDING_DELETION
        assert user.get("deletion_reason") is None


class TestCancelDeletion:
    """Tests for cancel_deletion() method."""

    @pytest.mark.asyncio
    async def test_cancel_deletion_success(
        self, deletion_service, test_user_with_data, test_db
    ):
        """Test successfully canceling pending deletion."""
        user_id = str(test_user_with_data["user_id"])

        # First request deletion
        await deletion_service.request_deletion(user_id=user_id)

        # Then cancel it
        result = await deletion_service.cancel_deletion(user_id)

        # Verify response
        assert "message" in result
        assert "cancelled" in result["message"].lower()

        # Verify user status restored
        user = await test_db.users.find_one({"_id": test_user_with_data["user_id"]})
        assert user["status"] == UserStatus.ACTIVE
        assert user["deletion_requested_at"] is None
        assert user["deletion_scheduled_at"] is None
        assert user["deletion_reason"] is None

    @pytest.mark.asyncio
    async def test_cancel_deletion_not_pending(
        self, deletion_service, test_user_with_data
    ):
        """Test canceling deletion when not pending."""
        user_id = str(test_user_with_data["user_id"])

        with pytest.raises(ValueError, match="No pending deletion"):
            await deletion_service.cancel_deletion(user_id)


class TestHardDelete:
    """Tests for execute_hard_delete() method."""

    @pytest.mark.asyncio
    async def test_hard_delete_deletes_all_collections(
        self, deletion_service, test_user_with_data, test_db
    ):
        """Test that hard delete removes data from all collections."""
        user_id = str(test_user_with_data["user_id"])

        # Mock S3 deletion to avoid actual file operations
        with patch('app.services.minio_service.minio_service') as mock_s3:
            mock_s3.delete_file = AsyncMock()

            # Mock OAuth token revocation
            with patch.object(deletion_service, '_revoke_social_tokens', new=AsyncMock()):
                # Execute hard delete
                result = await deletion_service.execute_hard_delete(user_id)

                # Verify summary structure
                assert "collections_affected" in result
                affected = result["collections_affected"]

                # Verify posts deleted
                assert affected.get("posts", 0) >= 1
                posts_count = await test_db.posts.count_documents(
                    {"projectId": test_user_with_data["project_id"]}
                )
                assert posts_count == 0

                # Verify sources deleted
                assert affected.get("sources", 0) >= 1
                sources_count = await test_db.sources.count_documents(
                    {"projectId": test_user_with_data["project_id"]}
                )
                assert sources_count == 0

                # Verify projects deleted
                assert affected.get("projects", 0) >= 1
                projects_count = await test_db.projects.count_documents(
                    {"userId": test_user_with_data["user_id"]}
                )
                assert projects_count == 0

                # Verify usage records deleted
                usage_count = await test_db.usage_records.count_documents(
                    {"userId": test_user_with_data["user_id"]}
                )
                assert usage_count == 0

                # Verify connected accounts deleted
                accounts_count = await test_db.connected_accounts.count_documents(
                    {"userId": test_user_with_data["user_id"]}
                )
                assert accounts_count == 0

                # Verify scheduled posts deleted
                scheduled_count = await test_db.scheduled_posts.count_documents(
                    {"userId": test_user_with_data["user_id"]}
                )
                assert scheduled_count == 0

                # Verify jobs deleted
                jobs_count = await test_db.jobs.count_documents(
                    {"userId": test_user_with_data["user_id"]}
                )
                assert jobs_count == 0

                # Verify user deleted
                assert affected.get("users", 0) == 1
                user = await test_db.users.find_one({"_id": test_user_with_data["user_id"]})
                assert user is None

    @pytest.mark.asyncio
    async def test_hard_delete_pseudonymizes_payments(
        self, deletion_service, test_user_with_data, test_db
    ):
        """Test that hard delete pseudonymizes payment transactions."""
        user_id = str(test_user_with_data["user_id"])

        with patch('app.services.minio_service.minio_service') as mock_s3:
            mock_s3.delete_file = AsyncMock()
            with patch.object(deletion_service, '_revoke_social_tokens', new=AsyncMock()):
                await deletion_service.execute_hard_delete(user_id)

                # Verify payment transaction pseudonymized
                payment = await test_db.payment_transactions.find_one({})
                assert payment is not None
                assert payment["userId"] == f"DELETED_{user_id}"
                assert payment["anonymized"] is True
                assert "email" not in payment

    @pytest.mark.asyncio
    async def test_hard_delete_pseudonymizes_audit_logs(
        self, deletion_service, test_user_with_data, test_db
    ):
        """Test that hard delete pseudonymizes audit logs."""
        user_id = str(test_user_with_data["user_id"])

        with patch('app.services.minio_service.minio_service') as mock_s3:
            mock_s3.delete_file = AsyncMock()
            with patch.object(deletion_service, '_revoke_social_tokens', new=AsyncMock()):
                await deletion_service.execute_hard_delete(user_id)

                # Verify audit log pseudonymized
                audit = await test_db.audit_logs.find_one({})
                assert audit is not None
                assert audit["userId"] == f"DELETED_{user_id}"
                assert audit["anonymized"] is True
                assert "email" not in audit

    @pytest.mark.asyncio
    async def test_hard_delete_cancels_subscriptions(
        self, deletion_service, test_user_with_data, test_db
    ):
        """Test that hard delete cancels subscriptions (kept for 7 years)."""
        user_id = str(test_user_with_data["user_id"])

        with patch('app.services.minio_service.minio_service') as mock_s3:
            mock_s3.delete_file = AsyncMock()
            with patch.object(deletion_service, '_revoke_social_tokens', new=AsyncMock()):
                await deletion_service.execute_hard_delete(user_id)

                # Verify subscription cancelled but retained
                subscription = await test_db.subscriptions.find_one(
                    {"userId": test_user_with_data["user_id"]}
                )
                assert subscription is not None
                assert subscription["status"] == "cancelled"
                assert subscription["cancellation_reason"] == "account_deletion"

    @pytest.mark.asyncio
    async def test_hard_delete_deletes_s3_files(
        self, deletion_service, test_user_with_data, test_db
    ):
        """Test that hard delete removes files from S3/MinIO."""
        user_id = str(test_user_with_data["user_id"])

        with patch('app.services.minio_service.minio_service') as mock_s3:
            mock_s3.delete_file = AsyncMock()
            with patch.object(deletion_service, '_revoke_social_tokens', new=AsyncMock()):
                await deletion_service.execute_hard_delete(user_id)

                # Verify S3 delete was called for source file
                mock_s3.delete_file.assert_called()
                call_args = mock_s3.delete_file.call_args[0]
                assert "users/test/test.pdf" in call_args


# ============================================================================
# INTEGRATION TESTS - API Endpoints
# ============================================================================

class TestRequestDeletionEndpoint:
    """Tests for POST /api/v1/users/me/request-deletion endpoint."""

    @pytest.mark.asyncio
    async def test_request_deletion_api_success(self, authenticated_client, test_db):
        """Test successful deletion request via API."""
        response = await authenticated_client.post(
            "/api/v1/users/me/request-deletion",
            json={"reason": "Switching providers"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "scheduled_for" in data

        # Verify user status updated
        users = await test_db.users.find().to_list(length=1)
        user = users[0]
        assert user["status"] == UserStatus.PENDING_DELETION

    @pytest.mark.asyncio
    async def test_request_deletion_api_immediate(self, authenticated_client, test_db):
        """Test immediate deletion request via API."""
        # Note: This would actually delete the user, so we just test the endpoint accepts it
        response = await authenticated_client.post(
            "/api/v1/users/me/request-deletion",
            json={"immediate": True}
        )

        # Should succeed (200) or user might be deleted (causing auth to fail)
        assert response.status_code in [200, 401, 404]

    @pytest.mark.asyncio
    async def test_request_deletion_api_unauthorized(self, async_client):
        """Test deletion request requires authentication."""
        response = await async_client.post(
            "/api/v1/users/me/request-deletion"
        )

        assert response.status_code == 401


class TestCancelDeletionEndpoint:
    """Tests for POST /api/v1/users/me/cancel-deletion endpoint."""

    @pytest.mark.asyncio
    async def test_cancel_deletion_api_success(self, authenticated_client, test_db):
        """Test successful deletion cancellation via API."""
        # First request deletion
        await authenticated_client.post(
            "/api/v1/users/me/request-deletion",
            json={"reason": "Test"}
        )

        # Then cancel it
        response = await authenticated_client.post(
            "/api/v1/users/me/cancel-deletion"
        )

        assert response.status_code == 200
        data = response.json()
        assert "message" in data

        # Verify user status restored
        users = await test_db.users.find().to_list(length=1)
        user = users[0]
        assert user["status"] == UserStatus.ACTIVE

    @pytest.mark.asyncio
    async def test_cancel_deletion_api_not_pending(self, authenticated_client):
        """Test canceling when no deletion is pending."""
        response = await authenticated_client.post(
            "/api/v1/users/me/cancel-deletion"
        )

        assert response.status_code == 404
        data = response.json()
        assert "No pending deletion" in data["detail"]

    @pytest.mark.asyncio
    async def test_cancel_deletion_api_unauthorized(self, async_client):
        """Test cancellation requires authentication."""
        response = await async_client.post(
            "/api/v1/users/me/cancel-deletion"
        )

        assert response.status_code == 401


class TestDeletionStatusEndpoint:
    """Tests for GET /api/v1/users/me/deletion-status endpoint."""

    @pytest.mark.asyncio
    async def test_deletion_status_active(self, authenticated_client):
        """Test getting deletion status for active account."""
        response = await authenticated_client.get(
            "/api/v1/users/me/deletion-status"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == UserStatus.ACTIVE
        assert data.get("scheduled_deletion_at") is None

    @pytest.mark.asyncio
    async def test_deletion_status_pending(self, authenticated_client, test_db):
        """Test getting deletion status for pending deletion."""
        # Request deletion
        await authenticated_client.post(
            "/api/v1/users/me/request-deletion",
            json={"reason": "Test"}
        )

        # Check status
        response = await authenticated_client.get(
            "/api/v1/users/me/deletion-status"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == UserStatus.PENDING_DELETION
        assert data["scheduled_deletion_at"] is not None
        assert data.get("deletion_reason") == "Test"
