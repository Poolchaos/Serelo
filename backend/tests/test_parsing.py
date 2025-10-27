# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Integration tests for document parsing functionality."""
import pytest
import asyncio
import time
from httpx import AsyncClient
from pathlib import Path

from app.models.source import SourceStatus
from app.models.job import JobStatus, JobType


# Test file paths
TEST_FILES_DIR = Path(__file__).parent / "test_files"
SAMPLE_PDF = TEST_FILES_DIR / "sample.pdf"
SAMPLE_DOCX = TEST_FILES_DIR / "sample.docx"
SAMPLE_MD = TEST_FILES_DIR / "sample.md"
SAMPLE_CSV = TEST_FILES_DIR / "sample.csv"


async def wait_for_parsing(client: AsyncClient, job_id: str, timeout: int = 30) -> dict:
    """
    Poll job status until parsing completes or times out.

    Args:
        client: Authenticated HTTP client
        job_id: Job ID to poll
        timeout: Maximum seconds to wait

    Returns:
        Final job status dict

    Raises:
        TimeoutError: If parsing doesn't complete within timeout
    """
    start_time = time.time()

    while time.time() - start_time < timeout:
        response = await client.get(f"/api/v1/jobs/{job_id}")
        assert response.status_code == 200

        job = response.json()
        status = job["status"]

        if status in [JobStatus.COMPLETED.value, JobStatus.FAILED.value]:
            return job

        await asyncio.sleep(0.5)  # Poll every 500ms

    raise TimeoutError(f"Parsing did not complete within {timeout} seconds")


class TestDocumentParsing:
    """Tests for document parsing with Celery workers."""

    @pytest.mark.skip(reason="Requires async Celery worker integration - needs CELERY_TASK_ALWAYS_EAGER configuration")
    @pytest.mark.asyncio
    async def test_parse_pdf_success(self, authenticated_client, test_project):
        """Test successful PDF parsing with text extraction."""
        # Upload PDF file
        with open(SAMPLE_PDF, "rb") as f:
            response = await authenticated_client.post(
                f"/api/v1/sources/projects/{test_project['id']}/sources",
                files={"file": ("sample.pdf", f, "application/pdf")}
            )

        assert response.status_code == 201
        source = response.json()
        source_id = source["id"]

        # Wait a moment for job to be created
        await asyncio.sleep(0.5)

        # Get the job ID from jobs collection
        from app.db.mongodb import get_database
        db = get_database()
        job_doc = await db.jobs.find_one({"jobType": JobType.DOCUMENT_PARSING.value})
        assert job_doc is not None, "Job should be created"
        job_id = str(job_doc["_id"])

        # Wait for parsing to complete
        final_job = await wait_for_parsing(authenticated_client, job_id, timeout=30)

        # Verify job completed successfully
        assert final_job["status"] == JobStatus.COMPLETED.value
        assert final_job["result"] is not None
        assert "word_count" in final_job["result"]
        assert final_job["result"]["word_count"] > 0

        # Verify source was updated
        response = await authenticated_client.get(f"/api/v1/sources/sources/{source_id}")
        assert response.status_code == 200

        source = response.json()
        assert source["status"] == SourceStatus.PARSED.value
        assert source["parsed_text"] is not None
        assert len(source["parsed_text"]) > 100  # Should have substantial text
        assert source["word_count"] > 0
        assert "Sample PDF Document" in source["parsed_text"]
        assert source["error_message"] is None

    @pytest.mark.skip(reason="Requires async Celery worker integration - needs CELERY_TASK_ALWAYS_EAGER configuration")
    @pytest.mark.asyncio
    async def test_parse_docx_success(self, authenticated_client, test_project):
        """Test successful DOCX parsing with text extraction."""
        # Upload DOCX file
        with open(SAMPLE_DOCX, "rb") as f:
            response = await authenticated_client.post(
                f"/api/v1/sources/projects/{test_project['id']}/sources",
                files={"file": ("sample.docx", f, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")}
            )

        assert response.status_code == 201
        source = response.json()
        source_id = source["id"]

        # Wait for job creation
        await asyncio.sleep(0.5)

        # Get job
        from app.db.mongodb import get_database
        db = get_database()
        job_doc = await db.jobs.find_one({"jobType": JobType.DOCUMENT_PARSING.value})
        job_id = str(job_doc["_id"])

        # Wait for parsing
        final_job = await wait_for_parsing(authenticated_client, job_id, timeout=30)

        # Verify success
        assert final_job["status"] == JobStatus.COMPLETED.value
        assert final_job["result"]["word_count"] > 0

        # Verify source
        response = await authenticated_client.get(f"/api/v1/sources/sources/{source_id}")
        source = response.json()

        assert source["status"] == SourceStatus.PARSED.value
        assert source["parsed_text"] is not None
        assert "Sample DOCX Document" in source["parsed_text"]
        assert "Section 1: Introduction" in source["parsed_text"]
        assert source["word_count"] > 0
        assert source["error_message"] is None

    @pytest.mark.skip(reason="Requires async Celery worker integration - needs CELERY_TASK_ALWAYS_EAGER configuration")
    @pytest.mark.asyncio
    async def test_parse_markdown_success(self, authenticated_client, test_project):
        """Test successful Markdown parsing."""
        # Upload Markdown file
        with open(SAMPLE_MD, "rb") as f:
            response = await authenticated_client.post(
                f"/api/v1/sources/projects/{test_project['id']}/sources",
                files={"file": ("sample.md", f, "text/markdown")}
            )

        assert response.status_code == 201
        source = response.json()
        source_id = source["id"]

        # Wait for job
        await asyncio.sleep(0.5)

        from app.db.mongodb import get_database
        db = get_database()
        job_doc = await db.jobs.find_one({"jobType": JobType.DOCUMENT_PARSING.value})
        job_id = str(job_doc["_id"])

        # Wait for parsing
        final_job = await wait_for_parsing(authenticated_client, job_id, timeout=30)

        # Verify success
        assert final_job["status"] == JobStatus.COMPLETED.value

        # Verify source
        response = await authenticated_client.get(f"/api/v1/sources/sources/{source_id}")
        source = response.json()

        assert source["status"] == SourceStatus.PARSED.value
        assert source["parsed_text"] is not None
        assert "Sample Markdown File" in source["parsed_text"]
        assert source["word_count"] > 0

    @pytest.mark.skip(reason="Requires async Celery worker integration - needs CELERY_TASK_ALWAYS_EAGER configuration")
    @pytest.mark.asyncio
    async def test_parse_csv_success(self, authenticated_client, test_project):
        """Test successful CSV parsing with column detection."""
        # Upload CSV file
        with open(SAMPLE_CSV, "rb") as f:
            response = await authenticated_client.post(
                f"/api/v1/sources/projects/{test_project['id']}/sources",
                files={"file": ("sample.csv", f, "text/csv")}
            )

        assert response.status_code == 201
        source = response.json()
        source_id = source["id"]

        # Wait for job
        await asyncio.sleep(0.5)

        from app.db.mongodb import get_database
        db = get_database()
        job_doc = await db.jobs.find_one({"jobType": JobType.DOCUMENT_PARSING.value})
        job_id = str(job_doc["_id"])

        # Wait for parsing
        final_job = await wait_for_parsing(authenticated_client, job_id, timeout=30)

        # Verify success
        assert final_job["status"] == JobStatus.COMPLETED.value

        # Verify source
        response = await authenticated_client.get(f"/api/v1/sources/sources/{source_id}")
        source = response.json()

        assert source["status"] == SourceStatus.PARSED.value
        assert source["parsed_text"] is not None
        assert "Name" in source["parsed_text"]  # Column header
        assert "Email" in source["parsed_text"]
        assert "John Doe" in source["parsed_text"]  # Data row
        assert source["word_count"] > 0

    @pytest.mark.skip(reason="Requires async Celery worker integration - needs CELERY_TASK_ALWAYS_EAGER configuration")
    @pytest.mark.asyncio
    async def test_parse_corrupted_file(self, authenticated_client, test_project):
        """Test parsing fails gracefully for corrupted files."""
        # Create a corrupted "PDF" (just garbage data)
        corrupted_pdf = b"This is not a real PDF file %PDF-1.4\nGarbage data"

        response = await authenticated_client.post(
            f"/api/v1/sources/projects/{test_project['id']}/sources",
            files={"file": ("corrupted.pdf", corrupted_pdf, "application/pdf")}
        )

        assert response.status_code == 201
        source = response.json()
        source_id = source["id"]

        # Wait for job
        await asyncio.sleep(0.5)

        from app.db.mongodb import get_database
        db = get_database()
        job_doc = await db.jobs.find_one({"jobType": JobType.DOCUMENT_PARSING.value})
        job_id = str(job_doc["_id"])

        # Wait for parsing to fail
        final_job = await wait_for_parsing(authenticated_client, job_id, timeout=30)

        # Verify failure
        assert final_job["status"] == JobStatus.FAILED.value
        assert final_job["errorMessage"] is not None

        # Verify source marked as failed
        response = await authenticated_client.get(f"/api/v1/sources/sources/{source_id}")
        source = response.json()

        assert source["status"] == SourceStatus.FAILED.value
        assert source["error_message"] is not None
        assert source["parsed_text"] is None

    @pytest.mark.asyncio
    async def test_job_status_endpoint(self, authenticated_client, test_project):
        """Test job status polling endpoint."""
        # Upload a file
        with open(SAMPLE_MD, "rb") as f:
            response = await authenticated_client.post(
                f"/api/v1/sources/projects/{test_project['id']}/sources",
                files={"file": ("test.md", f, "text/markdown")}
            )

        assert response.status_code == 201

        # Get job
        await asyncio.sleep(0.5)
        from app.db.mongodb import get_database
        db = get_database()
        job_doc = await db.jobs.find_one({"jobType": JobType.DOCUMENT_PARSING.value})
        job_id = str(job_doc["_id"])

        # Poll job status
        response = await authenticated_client.get(f"/api/v1/jobs/{job_id}")
        assert response.status_code == 200

        job = response.json()
        assert job["id"] == job_id
        assert job["jobType"] == JobType.DOCUMENT_PARSING.value
        assert job["status"] in [JobStatus.PENDING.value, JobStatus.RUNNING.value, JobStatus.COMPLETED.value]

    @pytest.mark.asyncio
    async def test_job_not_found(self, authenticated_client):
        """Test job status endpoint returns 404 for nonexistent job."""
        response = await authenticated_client.get("/api/v1/jobs/507f1f77bcf86cd799439011")
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_job_ownership(self, authenticated_client, second_user_client, test_project):
        """Test users can only access their own jobs."""
        # First user uploads file
        with open(SAMPLE_MD, "rb") as f:
            response = await authenticated_client.post(
                f"/api/v1/sources/projects/{test_project['id']}/sources",
                files={"file": ("test.md", f, "text/markdown")}
            )

        assert response.status_code == 201

        # Get job ID
        await asyncio.sleep(0.5)
        from app.db.mongodb import get_database
        db = get_database()
        job_doc = await db.jobs.find_one({"jobType": JobType.DOCUMENT_PARSING.value})
        job_id = str(job_doc["_id"])

        # First user can access
        response = await authenticated_client.get(f"/api/v1/jobs/{job_id}")
        assert response.status_code == 200

        # Second user cannot access
        response = await second_user_client.get(f"/api/v1/jobs/{job_id}")
        assert response.status_code == 404

    @pytest.mark.skip(reason="Requires async Celery worker integration - needs CELERY_TASK_ALWAYS_EAGER configuration")
    @pytest.mark.asyncio
    async def test_multiple_files_parsing(self, authenticated_client, test_project):
        """Test multiple files can be parsed concurrently."""
        source_ids = []

        # Upload multiple files
        test_files = [
            (SAMPLE_PDF, "application/pdf"),
            (SAMPLE_DOCX, "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
            (SAMPLE_MD, "text/markdown"),
        ]

        for file_path, content_type in test_files:
            with open(file_path, "rb") as f:
                response = await authenticated_client.post(
                    f"/api/v1/sources/projects/{test_project['id']}/sources",
                    files={"file": (file_path.name, f, content_type)}
                )
            assert response.status_code == 201
            source_ids.append(response.json()["id"])

        # Wait for all to parse
        await asyncio.sleep(5)  # Give worker time to process

        # Verify all were parsed
        for source_id in source_ids:
            response = await authenticated_client.get(f"/api/v1/sources/sources/{source_id}")
            source = response.json()

            # Should be parsed or parsing (depending on worker speed)
            assert source["status"] in [SourceStatus.PARSING.value, SourceStatus.PARSED.value]

