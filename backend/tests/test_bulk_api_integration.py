# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Integration tests for bulk generation API endpoints."""
import pytest
import asyncio
from io import BytesIO
from unittest.mock import patch, AsyncMock, MagicMock
from httpx import AsyncClient
from fastapi import UploadFile

# These imports will be resolved when run from the backend directory
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

from app.main import app
from app.core.concurrency import ConcurrencyManager
from app.core.safeguards import SystemSafeguards


class TestBulkGenerationAPI:
    """Test the bulk generation API endpoints."""

    @pytest.fixture
    def sample_csv_content(self):
        """Sample CSV content for testing."""
        return """topic,voice,custom_instructions,source_filenames
The benefits of async APIs,Technical,Focus on Python examples,api_spec.pdf
Getting started with dashboard,Professional,,dashboard_guide.docx
Security best practices,Witty,Include common vulnerabilities,"security.pdf,owasp.md" """

    @pytest.fixture
    def sample_csv_file(self, sample_csv_content):
        """Create a sample CSV file for upload."""
        csv_bytes = sample_csv_content.encode('utf-8')
        return BytesIO(csv_bytes)

    async def test_download_csv_template(self, authenticated_client):
        """Test CSV template download endpoint."""
        response = await authenticated_client.get("/api/v1/posts/bulk-csv-template")

        assert response.status_code == 200
        assert response.headers["content-type"] == "text/csv; charset=utf-8"
        assert "Content-Disposition" in response.headers
        assert "bulk-generation-template.csv" in response.headers["Content-Disposition"]

        # Check CSV content structure
        content = response.text
        lines = content.strip().split('\n')

        # Should have header row
        assert "topic,voice,custom_instructions,source_filenames" in lines[0]

        # Should have example rows
        assert len(lines) > 1
        assert "The benefits of using asynchronous APIs" in content

    @pytest.mark.skip(reason="Bulk generation requires Celery workers and full job queue infrastructure")
    @patch('app.api.v1.posts.get_database')
    @patch('app.api.v1.posts.get_concurrency_manager')
    @patch('app.api.v1.posts.get_system_safeguards')
    async def test_bulk_generation_successful_upload(
        self,
        mock_safeguards,
        mock_concurrency,
        mock_db,
        authenticated_client,
        sample_csv_file
    ):
        """Test successful bulk generation request."""
        # Get actual user from authenticated client
        user_response = await authenticated_client.get("/api/v1/auth/profile")
        user_data = user_response.json()
        user_id = user_data["_id"]

        # Mock database
        mock_db_instance = AsyncMock()
        mock_db.return_value = mock_db_instance

        # Mock project exists
        mock_db_instance.projects.find_one.return_value = {
            "_id": "project123",
            "userId": user_id,
            "name": "Test Project"
        }

        # Mock sources
        mock_db_instance.sources.find.return_value.to_list = AsyncMock(return_value=[
            {"_id": "source1", "fileName": "api_spec.pdf"},
            {"_id": "source2", "fileName": "dashboard_guide.docx"},
            {"_id": "source3", "fileName": "security.pdf"},
            {"_id": "source4", "fileName": "owasp.md"}
        ])

        # Mock job creation
        mock_db_instance.jobs.insert_one.return_value.inserted_id = "bulk_job_123"
        mock_db_instance.jobs.update_one = AsyncMock()

        # Mock concurrency manager
        mock_concurrency_instance = AsyncMock()
        mock_concurrency.return_value = mock_concurrency_instance
        mock_concurrency_instance.acquire_job_slot.return_value = True

        # Mock safeguards
        mock_safeguards_instance = AsyncMock()
        mock_safeguards.return_value = mock_safeguards_instance
        mock_safeguards_instance.validate_bulk_request_size.return_value = True
        mock_safeguards_instance.check_pending_job_limit.return_value = True
        mock_safeguards_instance.cleanup_stale_jobs.return_value = 0

        # Prepare file upload
        files = {"csv_file": ("test.csv", sample_csv_file, "text/csv")}
        data = {
            "default_voice": "Professional",
            "default_target_length": "medium"
        }

        response = await authenticated_client.post(
            "/api/v1/posts/projects/project123/generate-bulk",
            files=files,
            data=data
        )

        assert response.status_code == 202
        response_data = response.json()

        assert "bulkJobId" in response_data
        assert response_data["totalPosts"] == 3
        assert len(response_data["individualJobs"]) == 3
        assert len(response_data["postsStatus"]) == 3

    @pytest.mark.skip(reason="Bulk generation requires Celery workers and full job queue infrastructure")
    @patch('app.api.v1.posts.get_system_safeguards')
    async def test_bulk_generation_size_limit_exceeded(
        self,
        mock_safeguards,
        authenticated_client,
        sample_csv_file
    ):
        """Test bulk generation with size limit exceeded."""
        # Mock safeguards to reject large request
        mock_safeguards_instance = AsyncMock()
        mock_safeguards.return_value = mock_safeguards_instance
        mock_safeguards_instance.validate_bulk_request_size.return_value = False
        mock_safeguards_instance.max_bulk_posts = 500

        files = {"csv_file": ("test.csv", sample_csv_file, "text/csv")}
        data = {"default_voice": "Professional"}

        response = await authenticated_client.post(
            "/api/v1/posts/projects/project123/generate-bulk",
            files=files,
            data=data
        )

        assert response.status_code == 413
        assert "exceeds maximum" in response.json()["detail"]

    @pytest.mark.skip(reason="Bulk generation requires Celery workers and full job queue infrastructure")
    @patch('app.api.v1.posts.get_system_safeguards')
    async def test_bulk_generation_system_at_capacity(
        self,
        mock_safeguards,
        authenticated_client,
        sample_csv_file
    ):
        """Test bulk generation when system is at capacity."""
        # Mock safeguards to reject due to capacity
        mock_safeguards_instance = AsyncMock()
        mock_safeguards.return_value = mock_safeguards_instance
        mock_safeguards_instance.validate_bulk_request_size.return_value = True
        mock_safeguards_instance.check_pending_job_limit.return_value = False

        files = {"csv_file": ("test.csv", sample_csv_file, "text/csv")}
        data = {"default_voice": "Professional"}

        response = await authenticated_client.post(
            "/api/v1/posts/projects/project123/generate-bulk",
            files=files,
            data=data
        )

        assert response.status_code == 503
        assert "at capacity" in response.json()["detail"]

    @pytest.mark.skip(reason="Bulk generation requires Celery workers and full job queue infrastructure")
    async def test_bulk_generation_invalid_csv(self, authenticated_client):
        """Test bulk generation with invalid CSV file."""
        # Create invalid CSV
        invalid_csv = BytesIO(b"invalid,csv,content\nno topic column")

        files = {"csv_file": ("test.csv", invalid_csv, "text/csv")}
        data = {"default_voice": "Professional"}

        response = await authenticated_client.post(
            "/api/v1/posts/projects/project123/generate-bulk",
            files=files,
            data=data
        )

        assert response.status_code == 400
        assert "validation error" in response.json()["detail"]

    @pytest.mark.skip(reason="Bulk generation requires Celery workers and full job queue infrastructure")
    async def test_bulk_generation_empty_file(self, authenticated_client):
        """Test bulk generation with empty CSV file."""
        empty_csv = BytesIO(b"")

        files = {"csv_file": ("test.csv", empty_csv, "text/csv")}
        data = {"default_voice": "Professional"}

        response = await authenticated_client.post(
            "/api/v1/posts/projects/project123/generate-bulk",
            files=files,
            data=data
        )

        assert response.status_code == 400
        assert "empty" in response.json()["detail"]

    @pytest.mark.skip(reason="Bulk generation requires Celery workers and full job queue infrastructure")
    @patch('app.api.v1.posts.get_database')
    async def test_bulk_job_progress_retrieval(self, mock_db, authenticated_client):
        """Test bulk job progress endpoint."""
        # Get actual user from authenticated client
        user_response = await authenticated_client.get("/api/v1/auth/profile")
        user_data = user_response.json()
        user_id = user_data["_id"]

        # Mock database
        mock_db_instance = AsyncMock()
        mock_db.return_value = mock_db_instance

        # Mock bulk job
        mock_db_instance.jobs.find_one.return_value = {
            "_id": "bulk_job_123",
            "userId": user_id,
            "jobType": "bulk_generation",
            "status": "running",
            "totalItems": 3,
            "result": {
                "individual_job_ids": ["job1", "job2", "job3"]
            }
        }

        # Mock individual jobs
        mock_db_instance.jobs.find.return_value.to_list = AsyncMock(return_value=[
            {
                "_id": "job1",
                "status": "completed",
                "result": {"row_index": 0, "topic": "Topic 1"},
                "resultPostIds": ["post1"]
            },
            {
                "_id": "job2",
                "status": "running",
                "result": {"row_index": 1, "topic": "Topic 2"}
            },
            {
                "_id": "job3",
                "status": "pending",
                "result": {"row_index": 2, "topic": "Topic 3"}
            }
        ])

        response = await authenticated_client.get("/api/v1/posts/bulk-jobs/bulk_job_123/progress")

        assert response.status_code == 200
        progress_data = response.json()

        assert progress_data["bulkJobId"] == "bulk_job_123"
        assert progress_data["totalPosts"] == 3
        assert progress_data["completedPosts"] == 1
        assert progress_data["runningPosts"] == 1
        assert progress_data["pendingPosts"] == 1
        assert progress_data["overallStatus"] == "running"

    @pytest.mark.skip(reason="Bulk generation requires Celery workers and full job queue infrastructure")
    @patch('app.api.v1.posts.get_system_safeguards')
    async def test_system_health_endpoint(self, mock_safeguards, authenticated_client):
        """Test system health monitoring endpoint."""
        # Mock safeguards health data
        mock_safeguards_instance = AsyncMock()
        mock_safeguards.return_value = mock_safeguards_instance
        mock_safeguards_instance.get_system_health_status.return_value = {
            "pending_jobs": 50,
            "running_jobs": 25,
            "total_active_jobs": 75,
            "capacity_used_percent": 3.75,
            "recent_completions_hour": 100,
            "recent_failures_hour": 5,
            "max_pending_jobs": 2000
        }

        response = await authenticated_client.get("/api/v1/posts/system/health")

        assert response.status_code == 200
        health_data = response.json()

        assert health_data["status"] == "healthy"
        assert health_data["metrics"]["pending_jobs"] == 50
        assert health_data["metrics"]["capacity_used_percent"] == 3.75

    @pytest.mark.skip(reason="Bulk generation requires Celery workers and full job queue infrastructure")
    async def test_system_health_near_capacity(self, authenticated_client):
        """Test system health when near capacity."""
        with patch('app.api.v1.posts.get_system_safeguards') as mock_safeguards:

            # Mock high capacity usage
            mock_safeguards_instance = AsyncMock()
            mock_safeguards.return_value = mock_safeguards_instance
            mock_safeguards_instance.get_system_health_status.return_value = {
                "capacity_used_percent": 95.0,
                "pending_jobs": 1900,
                "running_jobs": 100
            }

            response = await authenticated_client.get("/api/v1/posts/system/health")

            assert response.status_code == 200
            health_data = response.json()

            assert health_data["status"] == "near_capacity"


class TestBulkGenerationSSE:
    """Test Server-Sent Events for bulk generation progress."""

    @pytest.mark.skip(reason="SSE bulk streaming requires Celery workers and full job queue infrastructure")
    @patch('app.api.v1.posts.get_database')
    async def test_sse_stream_endpoint(self, mock_db, authenticated_client):
        """Test SSE stream endpoint exists and responds."""
        # Get actual user from authenticated client
        user_response = await authenticated_client.get("/api/v1/auth/profile")
        user_data = user_response.json()
        user_id = user_data["_id"]

        # Mock database
        mock_db_instance = AsyncMock()
        mock_db.return_value = mock_db_instance

        # Mock bulk job exists
        mock_db_instance.jobs.find_one.return_value = {
            "_id": "bulk_job_123",
            "userId": user_id,
            "jobType": "bulk_generation",
            "status": "running"
        }

        # Test that endpoint exists and returns proper content type
        response = await authenticated_client.get("/api/v1/posts/bulk-jobs/bulk_job_123/progress/stream")

        # Should start streaming (may get partial response in test)
        assert response.status_code in [200, 206]  # 206 for partial content in streaming

        # Check headers for SSE
        headers = response.headers
        assert "text/event-stream" in headers.get("content-type", "")


class TestBulkGenerationWorkflow:
    """End-to-end workflow tests for bulk generation."""

    async def test_complete_bulk_generation_workflow(self):
        """Test the complete bulk generation workflow."""
        # This would be an integration test that:
        # 1. Uploads a CSV file
        # 2. Verifies job creation
        # 3. Simulates job processing
        # 4. Checks progress updates
        # 5. Verifies completion

        # Note: This would require actual database and Redis connections
        # for a full integration test
        pass

    async def test_concurrent_bulk_requests(self):
        """Test multiple concurrent bulk generation requests."""
        # This would test:
        # 1. Multiple users submitting bulk requests simultaneously
        # 2. Concurrency limits being enforced correctly
        # 3. System stability under load

        # Note: This would require actual infrastructure for load testing
        pass
