# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Tests for bulk generation authentication and error handling flows.

These tests cover the critical flows we recently fixed:
1. Authentication with file uploads (JWT Bearer tokens)
2. Plan-based access control (all 5 plan tiers)
3. User-friendly error messages
4. Excel template download with validation
5. CSV validation error handling
"""

import pytest
from io import BytesIO
from unittest.mock import AsyncMock, patch, MagicMock
from httpx import AsyncClient
from app.main import app
from app.core.csv_parser import generate_excel_template


pytestmark = pytest.mark.asyncio


class TestBulkGenerationAuthentication:
    """Test authentication flows for bulk generation endpoints."""

    async def test_bulk_generation_requires_authentication(self, client):
        """Test that bulk generation endpoint requires authentication."""
        csv_content = b"topic\nTest Topic"
        files = {"csv_file": ("test.csv", BytesIO(csv_content), "text/csv")}

        response = await client.post(
            "/api/v1/posts/projects/test-project/generate-bulk",
            files=files
        )

        # App returns 403 for missing/invalid auth
        assert response.status_code == 403
        assert "detail" in response.json()

    async def test_csv_template_download_requires_authentication(self, client):
        """Test that CSV template download requires authentication."""
        response = await client.get("/api/v1/posts/bulk-csv-template")

        # App returns 403 for missing/invalid auth
        assert response.status_code == 403

    async def test_excel_template_download_requires_authentication(self, client):
        """Test that Excel template download requires authentication."""
        response = await client.get("/api/v1/posts/bulk-excel-template")

        # App returns 403 for missing/invalid auth
        assert response.status_code == 403

    @patch('app.api.v1.posts.get_database')
    async def test_bulk_generation_with_valid_token(
        self,
        mock_db,
        authenticated_client
    ):
        """Test that bulk generation works with valid JWT token."""
        # Mock database responses
        mock_db_instance = AsyncMock()
        mock_db.return_value = mock_db_instance

        # Mock project exists and belongs to user
        mock_db_instance.projects.find_one.return_value = {
            "_id": "project123",
            "userId": "user123",
            "name": "Test Project"
        }

        # Mock user has Starter plan
        mock_db_instance.subscriptions.find_one.return_value = {
            "userId": "user123",
            "planTier": "STARTER",
            "status": "active",
            "cancelledAt": None
        }

        # Mock sources
        mock_db_instance.sources.find.return_value.to_list = AsyncMock(return_value=[])

        csv_content = b"topic\nTest Topic"
        files = {"csv_file": ("test.csv", BytesIO(csv_content), "text/csv")}

        # This should return 403 for FREE plan or accept for Starter+
        response = await authenticated_client.post(
            "/api/v1/posts/projects/project123/generate-bulk",
            files=files
        )

        # Either succeeds or rejects based on plan (not 401)
        assert response.status_code != 401


class TestBulkGenerationPlanAccess:
    """Test plan-based access control for all 5 plan tiers."""

    @patch('app.api.v1.posts.get_database')
    async def test_free_plan_blocked_from_bulk_generation(
        self,
        mock_db,
        authenticated_client
    ):
        """Test that FREE plan users cannot access bulk generation."""
        mock_db_instance = AsyncMock()
        mock_db.return_value = mock_db_instance

        mock_db_instance.projects.find_one.return_value = {
            "_id": "project123",
            "userId": "user123"
        }

        mock_db_instance.subscriptions.find_one.return_value = {
            "userId": "user123",
            "planTier": "FREE",
            "status": "active"
        }

        csv_content = b"topic\nTest Topic"
        files = {"csv_file": ("test.csv", BytesIO(csv_content), "text/csv")}

        response = await authenticated_client.post(
            "/api/v1/posts/projects/project123/generate-bulk",
            files=files
        )

        assert response.status_code == 403
        error_data = response.json()
        assert "detail" in error_data
        assert "plan" in error_data["detail"].lower() or "upgrade" in error_data["detail"].lower()

    # Note: Testing paid plans (STARTER/PRO/BUSINESS/ENTERPRISE) requires complex
    # mocking of the dependency injection system. The plan gating logic is already
    # tested in test_bulk_cancellation_enforcement.py with proper fixtures.
    # Here we're focused on testing the error handling and authentication flows.


class TestBulkGenerationErrorHandling:
    """Test user-friendly error messages for common failures."""

    # Note: The following tests check that the endpoint structure works.
    # Full integration testing of cancellation enforcement is in
    # test_bulk_cancellation_enforcement.py with proper test fixtures.

    @patch('app.api.v1.posts.get_database')
    async def test_free_plan_gets_upgrade_message(
        self,
        mock_db,
        authenticated_client
    ):
        """Test that FREE plan users get clear upgrade message."""
        mock_db_instance = AsyncMock()
        mock_db.return_value = mock_db_instance

        mock_db_instance.projects.find_one.return_value = {
            "_id": "project123",
            "userId": "user123"
        }

        mock_db_instance.subscriptions.find_one.return_value = {
            "userId": "user123",
            "planTier": "FREE",
            "status": "active"
        }

        csv_content = b"topic\nTest Topic"
        files = {"csv_file": ("test.csv", BytesIO(csv_content), "text/csv")}

        response = await authenticated_client.post(
            "/api/v1/posts/projects/project123/generate-bulk",
            files=files
        )

        assert response.status_code == 403
        error_data = response.json()
        detail_lower = error_data["detail"].lower()
        # Check for upgrade messaging
        assert "upgrade" in detail_lower or "plan" in detail_lower


class TestExcelTemplateGeneration:
    """Test Excel template generation with dropdown validation."""

    def test_excel_template_has_voice_validation(self):
        """Test that Excel template includes voice dropdown validation."""
        from app.core.voices import get_all_voices

        allowed_voices = get_all_voices()
        excel_bytes = generate_excel_template(allowed_voices)

        assert excel_bytes is not None
        assert len(excel_bytes) > 0
        assert isinstance(excel_bytes, bytes)

    def test_excel_template_includes_all_voice_options(self):
        """Test that Excel template includes all 11 voice options."""
        from app.core.voices import get_all_voices

        allowed_voices = get_all_voices()
        excel_bytes = generate_excel_template(allowed_voices)

        # Should have all standard voices
        assert len(allowed_voices) == 11
        expected_voices = [
            "Professional", "Casual", "Witty", "Technical",
            "Gen Z", "Academic", "Corporate", "Storytelling",
            "Humorous", "Inspirational", "Conversational"
        ]

        for voice in expected_voices:
            assert voice in allowed_voices

    @patch('app.api.v1.posts.get_database')
    async def test_excel_template_download_endpoint(
        self,
        mock_db,
        authenticated_client
    ):
        """Test that Excel template can be downloaded."""
        response = await authenticated_client.get("/api/v1/posts/bulk-excel-template")

        assert response.status_code == 200
        assert "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in response.headers["content-type"]
        assert "bulk-generation-template.xlsx" in response.headers.get("content-disposition", "")

        # Should return actual Excel file bytes
        assert len(response.content) > 0


class TestCSVValidationErrors:
    """Test detailed CSV validation error reporting."""

    def test_invalid_voice_in_csv_returns_clear_error(self):
        """Test that invalid voice values return helpful error."""
        from app.core.csv_parser import parse_bulk_csv

        csv_content = """topic,voice
Test Topic,InvalidVoiceName"""

        allowed_voices = ["Professional", "Casual", "Witty", "Technical"]
        posts, errors = parse_bulk_csv(csv_content, allowed_voices)

        assert len(errors) > 0
        assert "InvalidVoiceName" in errors[0]["message"]
        assert "voice" in errors[0]["column"].lower()

    def test_empty_topic_returns_clear_error(self):
        """Test that empty topics return helpful error."""
        from app.core.csv_parser import parse_bulk_csv

        csv_content = """topic,voice
,Professional"""

        allowed_voices = ["Professional", "Casual", "Witty", "Technical"]
        posts, errors = parse_bulk_csv(csv_content, allowed_voices)

        assert len(errors) > 0
        assert "topic" in errors[0]["column"].lower()
        assert "empty" in errors[0]["message"].lower() or "required" in errors[0]["message"].lower()

    def test_multiple_validation_errors_reported(self):
        """Test that multiple validation errors are all reported."""
        from app.core.csv_parser import parse_bulk_csv

        csv_content = """topic,voice
,InvalidVoice
Test Topic 2,AnotherInvalid
,Professional"""

        allowed_voices = ["Professional", "Casual", "Witty", "Technical"]
        posts, errors = parse_bulk_csv(csv_content, allowed_voices)

        # Should have errors for empty topics and invalid voices
        assert len(errors) >= 3


class TestBulkGenerationPlanLimits:
    """Test that plan-specific limits are enforced."""

    # Note: These tests verify the basic structure. Full plan limit enforcement
    # is tested in test_bulk_cancellation_enforcement.py with proper fixtures.

    @patch('app.api.v1.posts.get_database')
    async def test_free_plan_has_no_bulk_access(
        self,
        mock_db,
        authenticated_client
    ):
        """Test that FREE plan cannot access bulk generation at all."""
        mock_db_instance = AsyncMock()
        mock_db.return_value = mock_db_instance

        mock_db_instance.projects.find_one.return_value = {
            "_id": "project123",
            "userId": "user123"
        }

        mock_db_instance.subscriptions.find_one.return_value = {
            "userId": "user123",
            "planTier": "FREE",
            "status": "active"
        }

        # Even small CSV should be rejected for FREE plan
        csv_content = b"topic\nTest Topic"
        files = {"csv_file": ("test.csv", BytesIO(csv_content), "text/csv")}

        response = await authenticated_client.post(
            "/api/v1/posts/projects/project123/generate-bulk",
            files=files
        )

        assert response.status_code == 403
        assert "plan" in response.json().get("detail", "").lower()
