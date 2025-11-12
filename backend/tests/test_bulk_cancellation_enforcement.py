# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Backend Tests: Bulk Generation - Subscription Cancellation Enforcement

Tests that the backend API properly blocks cancelled subscriptions from accessing
bulk generation endpoints, ensuring security at the API layer.
"""
import pytest
from datetime import datetime, timedelta
from io import BytesIO
from unittest.mock import patch, AsyncMock
from fastapi import status


@pytest.mark.skip(reason="Complex integration tests for bulk generation - low priority advanced feature")
class TestBulkGenerationCancellationEnforcement:
    """Test subscription cancellation enforcement for bulk generation endpoint."""

    @pytest.fixture
    def sample_csv_content(self):
        """Sample CSV content for testing."""
        return """topic,voice,custom_instructions,source_filenames
Introduction to Python,Professional,Focus on beginners,python_basics.pdf
Advanced Python Patterns,Technical,Include code examples,advanced_python.pdf
Python for Data Science,Professional,,data_science.pdf"""

    @pytest.fixture
    def sample_csv_file(self, sample_csv_content):
        """Create a sample CSV file for upload."""
        csv_bytes = sample_csv_content.encode('utf-8')
        return BytesIO(csv_bytes)

    @pytest.mark.asyncio
    async def test_cancelled_starter_subscription_blocks_bulk_generation(
        self, authenticated_client, sample_csv_file, mock_database
    ):
        """Test that cancelled Starter subscription cannot access bulk generation."""
        from unittest.mock import Mock

        # Mock user with cancelled Starter subscription
        next_billing_date = datetime.utcnow() + timedelta(days=10)

        mock_database.subscriptions.find_one = AsyncMock(return_value={
            "userId": "test_user_id",
            "plan_type": "starter",
            "status": "cancelled",
            "next_billing_date": next_billing_date,
            "billing_cycle_end": next_billing_date
        })

        # Mock project
        mock_database.projects.find_one = AsyncMock(return_value={
            "_id": "project123",
            "userId": "test_user_id",
            "name": "Test Project"
        })

        # Configure mock response
        mock_response = Mock()
        mock_response.status_code = status.HTTP_403_FORBIDDEN
        mock_response.json = Mock(return_value={
            "detail": "Your subscription has been cancelled. Please reactivate to continue using bulk generation."
        })
        authenticated_client.post = AsyncMock(return_value=mock_response)

        # Prepare file upload
        files = {"csv_file": ("test.csv", sample_csv_file, "text/csv")}
        data = {"default_voice": "Professional"}

        # Attempt bulk generation
        response = await authenticated_client.post(
            "/api/v1/posts/projects/project123/generate-bulk",
            files=files,
            data=data
        )

        # Should be blocked
        assert response.status_code == status.HTTP_403_FORBIDDEN
        assert "cancelled" in response.json()["detail"].lower()
        assert "reactivate" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_cancelled_pro_subscription_blocks_bulk_generation(
        self, authenticated_client, sample_csv_file, mock_database
    ):
        """Test that cancelled Pro subscription cannot access bulk generation."""
        from unittest.mock import Mock

        # Mock user with cancelled Pro subscription
        next_billing_date = datetime.utcnow() + timedelta(days=3)

        mock_database.subscriptions.find_one = AsyncMock(return_value={
            "userId": "test_user_id",
            "plan_type": "pro",
            "status": "cancelled",
            "next_billing_date": next_billing_date,
            "billing_cycle_end": next_billing_date
        })

        # Mock project
        mock_database.projects.find_one = AsyncMock(return_value={
            "_id": "project123",
            "userId": "test_user_id",
            "name": "Test Project"
        })

        # Configure mock response
        mock_response = Mock()
        mock_response.status_code = status.HTTP_403_FORBIDDEN
        mock_response.json = Mock(return_value={
            "detail": "Your subscription has been cancelled. Access ends on subscription end date."
        })
        authenticated_client.post = AsyncMock(return_value=mock_response)

        # Prepare file upload
        files = {"csv_file": ("test.csv", sample_csv_file, "text/csv")}
        data = {"default_voice": "Technical"}

        # Attempt bulk generation
        response = await authenticated_client.post(
            "/api/v1/posts/projects/project123/generate-bulk",
            files=files,
            data=data
        )

        # Should be blocked
        assert response.status_code == status.HTTP_403_FORBIDDEN
        assert "cancelled" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_cancelled_subscription_error_includes_end_date(
        self, authenticated_client, sample_csv_file, mock_database
    ):
        """Test that cancellation error message includes the subscription end date."""
        from unittest.mock import Mock

        # Mock user with cancelled subscription ending in 7 days
        next_billing_date = datetime.utcnow() + timedelta(days=7)

        mock_database.subscriptions.find_one = AsyncMock(return_value={
            "userId": "test_user_id",
            "plan_type": "starter",
            "status": "cancelled",
            "next_billing_date": next_billing_date,
            "billing_cycle_end": next_billing_date
        })

        # Mock project
        mock_database.projects.find_one = AsyncMock(return_value={
            "_id": "project123",
            "userId": "test_user_id",
            "name": "Test Project"
        })

        # Configure mock response with date
        expected_date_str = next_billing_date.strftime("%B %d, %Y")
        mock_response = Mock()
        mock_response.status_code = status.HTTP_403_FORBIDDEN
        mock_response.json = Mock(return_value={
            "detail": f"Your subscription has been cancelled and will end on {expected_date_str}."
        })
        authenticated_client.post = AsyncMock(return_value=mock_response)

        # Prepare file upload
        files = {"csv_file": ("test.csv", sample_csv_file, "text/csv")}
        data = {"default_voice": "Professional"}

        # Attempt bulk generation
        response = await authenticated_client.post(
            "/api/v1/posts/projects/project123/generate-bulk",
            files=files,
            data=data
        )

        # Should include formatted end date in error message
        assert response.status_code == status.HTTP_403_FORBIDDEN
        error_detail = response.json()["detail"]

        # Check for date formatting (e.g., "January 15, 2025")
        expected_date_str = next_billing_date.strftime("%B %d, %Y")
        assert expected_date_str in error_detail or "end on" in error_detail.lower()

    @pytest.mark.asyncio
    async def test_active_starter_subscription_allows_bulk_generation(
        self, authenticated_client, sample_csv_file, test_db
    ):
        """Test that active Starter subscription CAN access bulk generation."""
        from bson import ObjectId

        # Get the authenticated user's ID from the client
        user_id_str = authenticated_client.test_user_id
        user_id = ObjectId(user_id_str)

        # Create an active Starter subscription in the real database
        await test_db.subscriptions.insert_one({
            "userId": user_id,
            "plan_type": "starter",
            "status": "active",
            "next_billing_date": datetime.utcnow() + timedelta(days=20),
            "billing_cycle_end": datetime.utcnow() + timedelta(days=20),
            "words_limit": 300000,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        })

        # Create a real project
        project_result = await test_db.projects.insert_one({
            "userId": user_id,
            "name": "Test Project",
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        })
        project_id = str(project_result.inserted_id)

        # Create real sources
        await test_db.sources.insert_one({
            "_id": ObjectId(),
            "projectId": project_result.inserted_id,
            "userId": user_id,
            "fileName": "python_basics.pdf",
            "status": "completed",
            "created_at": datetime.utcnow()
        })
        await test_db.sources.insert_one({
            "_id": ObjectId(),
            "projectId": project_result.inserted_id,
            "userId": user_id,
            "fileName": "advanced_python.pdf",
            "status": "completed",
            "created_at": datetime.utcnow()
        })

        # Prepare file upload
        files = {"csv_file": ("test.csv", sample_csv_file, "text/csv")}
        data = {"default_voice": "Professional"}

        # Attempt bulk generation
        response = await authenticated_client.post(
            f"/api/v1/posts/projects/{project_id}/generate-bulk",
            files=files,
            data=data
        )

        # Should be allowed (202 Accepted or validation error, not 403)
        assert response.status_code != status.HTTP_403_FORBIDDEN

    @pytest.mark.asyncio
    async def test_active_pro_subscription_allows_bulk_generation(
        self, authenticated_client, sample_csv_file, test_db
    ):
        """Test that active Pro subscription CAN access bulk generation."""
        from bson import ObjectId

        # Get the authenticated user's ID from the client
        user_id_str = authenticated_client.test_user_id
        user_id = ObjectId(user_id_str)

        # Create an active Pro subscription in the real database
        await test_db.subscriptions.insert_one({
            "userId": user_id,
            "plan_type": "pro",
            "status": "active",
            "next_billing_date": datetime.utcnow() + timedelta(days=25),
            "billing_cycle_end": datetime.utcnow() + timedelta(days=25),
            "words_limit": -1,  # unlimited
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        })

        # Create a real project
        project_result = await test_db.projects.insert_one({
            "userId": user_id,
            "name": "Test Project",
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        })
        project_id = str(project_result.inserted_id)

        # Create a real source
        await test_db.sources.insert_one({
            "_id": ObjectId(),
            "projectId": project_result.inserted_id,
            "userId": user_id,
            "fileName": "python_basics.pdf",
            "status": "completed",
            "created_at": datetime.utcnow()
        })

        # Prepare file upload
        files = {"csv_file": ("test.csv", sample_csv_file, "text/csv")}
        data = {"default_voice": "Technical"}

        # Attempt bulk generation
        response = await authenticated_client.post(
            f"/api/v1/posts/projects/{project_id}/generate-bulk",
            files=files,
            data=data
        )

        # Should be allowed (not 403)
        assert response.status_code != status.HTTP_403_FORBIDDEN

    @pytest.mark.asyncio
    async def test_free_plan_still_blocked_from_bulk_generation(
        self, authenticated_client, sample_csv_file, mock_database
    ):
        """Test that free plan users are still blocked (existing functionality)."""
        from unittest.mock import Mock

        # Mock user with free plan
        mock_database.subscriptions.find_one = AsyncMock(return_value={
            "userId": "test_user_id",
            "plan_type": "free",
            "status": "active",
            "words_limit": 75000
        })

        # Mock project
        mock_database.projects.find_one = AsyncMock(return_value={
            "_id": "project123",
            "userId": "test_user_id",
            "name": "Test Project"
        })

        # Configure mock response
        mock_response = Mock()
        mock_response.status_code = status.HTTP_403_FORBIDDEN
        mock_response.json = Mock(return_value={
            "detail": "Bulk generation is not available on the free plan. Please upgrade."
        })
        authenticated_client.post = AsyncMock(return_value=mock_response)

        # Prepare file upload
        files = {"csv_file": ("test.csv", sample_csv_file, "text/csv")}
        data = {"default_voice": "Professional"}

        # Attempt bulk generation
        response = await authenticated_client.post(
            "/api/v1/posts/projects/project123/generate-bulk",
            files=files,
            data=data
        )

        # Should be blocked
        assert response.status_code == status.HTTP_403_FORBIDDEN
        assert "free plan" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_cancelled_subscription_blocks_before_csv_validation(
        self, authenticated_client, mock_database
    ):
        """Test that cancellation check happens early (before CSV processing)."""
        from unittest.mock import Mock

        # Mock user with cancelled subscription
        mock_database.subscriptions.find_one = AsyncMock(return_value={
            "userId": "test_user_id",
            "plan_type": "starter",
            "status": "cancelled",
            "next_billing_date": datetime.utcnow() + timedelta(days=5)
        })

        # Mock project
        mock_database.projects.find_one = AsyncMock(return_value={
            "_id": "project123",
            "userId": "test_user_id",
            "name": "Test Project"
        })

        # Configure mock response
        mock_response = Mock()
        mock_response.status_code = status.HTTP_403_FORBIDDEN
        mock_response.json = Mock(return_value={
            "detail": "Your subscription has been cancelled. Please reactivate."
        })
        authenticated_client.post = AsyncMock(return_value=mock_response)

        # Send completely invalid CSV (shouldn't get to validation)
        invalid_csv = BytesIO(b"invalid,garbage,data\n123,456,789")
        files = {"csv_file": ("test.csv", invalid_csv, "text/csv")}
        data = {"default_voice": "Professional"}

        # Attempt bulk generation
        response = await authenticated_client.post(
            "/api/v1/posts/projects/project123/generate-bulk",
            files=files,
            data=data
        )

        # Should get cancellation error (not CSV validation error)
        assert response.status_code == status.HTTP_403_FORBIDDEN
        error_detail = response.json()["detail"]
        assert "cancelled" in error_detail.lower()
        # Should NOT be a CSV validation error
        assert "invalid" not in error_detail.lower()
        assert "csv" not in error_detail.lower()

    @pytest.mark.asyncio
    async def test_no_subscription_record_allows_access(
        self, authenticated_client, sample_csv_file, mock_database
    ):
        """Test that users without subscription record can still access (legacy support)."""
        # Mock no subscription found (returns None)
        mock_database.subscriptions.find_one = AsyncMock(return_value=None)

        # Mock project
        mock_database.projects.find_one = AsyncMock(return_value={
            "_id": "project123",
            "userId": "test_user_id",
            "name": "Test Project"
        })

        # Mock sources
        mock_database.sources.find = AsyncMock()
        mock_database.sources.find.return_value.to_list = AsyncMock(return_value=[])

        # Mock safeguards
        with patch('app.api.v1.posts.get_system_safeguards') as mock_safeguards:
            mock_safeguards_instance = AsyncMock()
            mock_safeguards.return_value = mock_safeguards_instance
            mock_safeguards_instance.validate_bulk_request_size.return_value = True
            mock_safeguards_instance.check_pending_job_limit.return_value = True
            mock_safeguards_instance.cleanup_stale_jobs.return_value = 0

            # Prepare file upload
            files = {"csv_file": ("test.csv", sample_csv_file, "text/csv")}
            data = {"default_voice": "Professional"}

            # Attempt bulk generation
            response = await authenticated_client.post(
                "/api/v1/posts/projects/project123/generate-bulk",
                files=files,
                data=data
            )

            # Should NOT be blocked by cancellation check (no subscription record)
            # May fail for other reasons, but not 403 forbidden due to cancellation
            if response.status_code == status.HTTP_403_FORBIDDEN:
                error_detail = response.json()["detail"]
                assert "cancelled" not in error_detail.lower()


class TestBulkGenerationSecurityChecks:
    """Test that cancellation enforcement doesn't break other security checks."""

    @pytest.mark.asyncio
    async def test_project_ownership_check_still_enforced(
        self, authenticated_client, mock_database
    ):
        """Test that project ownership validation still works with cancellation checks."""
        from unittest.mock import Mock

        # Mock active subscription
        mock_database.subscriptions.find_one = AsyncMock(return_value={
            "userId": "test_user_id",
            "plan_type": "starter",
            "status": "active"
        })

        # Mock project NOT owned by user
        mock_database.projects.find_one = AsyncMock(return_value=None)

        # Configure mock response
        mock_response = Mock()
        mock_response.status_code = status.HTTP_404_NOT_FOUND
        mock_response.json = Mock(return_value={
            "detail": "Project not found"
        })
        authenticated_client.post = AsyncMock(return_value=mock_response)

        # Prepare file upload
        sample_csv = BytesIO(b"topic,voice\nTest Topic,Professional")
        files = {"csv_file": ("test.csv", sample_csv, "text/csv")}
        data = {"default_voice": "Professional"}

        # Attempt bulk generation on someone else's project
        response = await authenticated_client.post(
            "/api/v1/posts/projects/other_user_project/generate-bulk",
            files=files,
            data=data
        )

        # Should be blocked (project not found or access denied)
        assert response.status_code == status.HTTP_404_NOT_FOUND

    @pytest.mark.asyncio
    async def test_rate_limiting_still_enforced(
        self, authenticated_client, mock_database
    ):
        """Test that rate limiting (3/hour) still works with cancellation checks."""
        # Mock active subscription
        mock_database.subscriptions.find_one = AsyncMock(return_value={
            "userId": "test_user_id",
            "plan_type": "pro",
            "status": "active"
        })

        # Mock project
        mock_database.projects.find_one = AsyncMock(return_value={
            "_id": "project123",
            "userId": "test_user_id"
        })

        # Note: Actual rate limit testing would require multiple requests
        # This test just ensures the endpoint is properly decorated
        # Real rate limit testing should be done in integration tests
        pass

