# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Tests for source file management API endpoints."""
import io
from datetime import datetime

import pytest
import pytest_asyncio
from bson import ObjectId
from httpx import AsyncClient

from app.core.s3 import s3_client
from app.main import app
from app.models.source import SourceStatus, SourceType


@pytest_asyncio.fixture
async def test_project(test_db, authenticated_client):
    """Create a test project for source uploads."""
    response = await authenticated_client.post(
        "/api/v1/projects",
        json={
            "name": "Test Project for Sources",
            "description": "Project for testing source uploads",
        },
    )
    assert response.status_code == 201
    return response.json()


@pytest_asyncio.fixture
async def second_user_project(test_db, second_user_client):
    """Create a project for the second user (for ownership testing)."""
    response = await second_user_client.post(
        "/api/v1/projects",
        json={
            "name": "Second User Project",
            "description": "Project owned by second user",
        },
    )
    assert response.status_code == 201
    return response.json()


def create_test_file(filename: str, content: str, content_type: str):
    """Create a test file upload."""
    return ("file", (filename, io.BytesIO(content.encode()), content_type))


class TestSourceUpload:
    """Tests for source file upload endpoint."""

    @pytest.mark.asyncio
    async def test_upload_pdf_success(
        self, test_db, authenticated_client, test_project
    ):
        """Test successful PDF file upload."""
        files = {"file": ("test.pdf", io.BytesIO(b"PDF content"), "application/pdf")}

        response = await authenticated_client.post(
            f"/api/v1/sources/projects/{test_project['id']}/sources",
            files=files,
        )

        assert response.status_code == 201
        data = response.json()

        assert data["filename"] == "test.pdf"
        assert data["file_type"] == "pdf"
        assert data["status"] == "uploaded"
        assert data["project_id"] == test_project["id"]
        assert "s3_key" in data
        assert data["s3_key"].startswith(f"sources/{test_project['id']}/")

        # Verify file exists in S3
        exists = await s3_client.file_exists(data["s3_key"])
        assert exists is True

    @pytest.mark.asyncio
    async def test_upload_docx_success(
        self, test_db, authenticated_client, test_project
    ):
        """Test successful DOCX file upload."""
        files = {
            "file": (
                "document.docx",
                io.BytesIO(b"DOCX content"),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        }

        response = await authenticated_client.post(
            f"/api/v1/sources/projects/{test_project['id']}/sources",
            files=files,
        )

        assert response.status_code == 201
        data = response.json()
        assert data["filename"] == "document.docx"
        assert data["file_type"] == "docx"

    @pytest.mark.asyncio
    async def test_upload_markdown_success(
        self, test_db, authenticated_client, test_project
    ):
        """Test successful Markdown file upload."""
        files = {
            "file": ("notes.md", io.BytesIO(b"# Markdown content"), "text/markdown")
        }

        response = await authenticated_client.post(
            f"/api/v1/sources/projects/{test_project['id']}/sources",
            files=files,
        )

        assert response.status_code == 201
        data = response.json()
        assert data["filename"] == "notes.md"
        assert data["file_type"] == "markdown"

    @pytest.mark.asyncio
    async def test_upload_csv_success(
        self, test_db, authenticated_client, test_project
    ):
        """Test successful CSV file upload."""
        csv_content = "header1,header2\nvalue1,value2"
        files = {"file": ("data.csv", io.BytesIO(csv_content.encode()), "text/csv")}

        response = await authenticated_client.post(
            f"/api/v1/sources/projects/{test_project['id']}/sources",
            files=files,
        )

        assert response.status_code == 201
        data = response.json()
        assert data["filename"] == "data.csv"
        assert data["file_type"] == "csv"

    @pytest.mark.asyncio
    async def test_upload_invalid_file_type(
        self, test_db, authenticated_client, test_project
    ):
        """Test upload with unsupported file type."""
        files = {"file": ("image.jpg", io.BytesIO(b"JPEG content"), "image/jpeg")}

        response = await authenticated_client.post(
            f"/api/v1/sources/projects/{test_project['id']}/sources",
            files=files,
        )

        assert response.status_code == 400
        assert "Unsupported file type" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_upload_file_too_large(
        self, test_db, authenticated_client, test_project
    ):
        """Test upload with file exceeding size limit."""
        # Create a file larger than 20MB
        large_content = b"x" * (21 * 1024 * 1024)  # 21MB
        files = {"file": ("large.pdf", io.BytesIO(large_content), "application/pdf")}

        response = await authenticated_client.post(
            f"/api/v1/sources/projects/{test_project['id']}/sources",
            files=files,
        )

        # Request middleware returns 413 for payload too large
        assert response.status_code == 413

    @pytest.mark.asyncio
    async def test_upload_to_nonexistent_project(
        self, test_db, authenticated_client
    ):
        """Test upload to a project that doesn't exist."""
        fake_project_id = str(ObjectId())
        files = {"file": ("test.pdf", io.BytesIO(b"content"), "application/pdf")}

        response = await authenticated_client.post(
            f"/api/v1/sources/projects/{fake_project_id}/sources",
            files=files,
        )

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_upload_to_other_users_project(
        self, test_db, authenticated_client, second_user_project
    ):
        """Test that users cannot upload to projects they don't own."""
        files = {"file": ("test.pdf", io.BytesIO(b"content"), "application/pdf")}

        response = await authenticated_client.post(
            f"/api/v1/sources/projects/{second_user_project['id']}/sources",
            files=files,
        )

        assert response.status_code == 404  # Returns 404 for security (not 403)

    @pytest.mark.asyncio
    async def test_upload_without_file(
        self, test_db, authenticated_client, test_project
    ):
        """Test upload without providing a file."""
        response = await authenticated_client.post(
            f"/api/v1/sources/projects/{test_project['id']}/sources",
        )

        assert response.status_code == 422  # FastAPI validation error


class TestSourceListing:
    """Tests for source listing endpoint."""

    @pytest.mark.asyncio
    async def test_list_sources_empty(
        self, test_db, authenticated_client, test_project
    ):
        """Test listing sources when project has no sources."""
        response = await authenticated_client.get(
            f"/api/v1/sources/projects/{test_project['id']}/sources"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["sources"] == []
        assert data["total"] == 0
        assert data["page"] == 1
        assert data["pageSize"] == 20

    @pytest.mark.asyncio
    async def test_list_sources_multiple(
        self, test_db, authenticated_client, test_project
    ):
        """Test listing multiple sources."""
        # Upload 3 sources
        files_to_upload = [
            ("file1.pdf", b"Content 1", "application/pdf"),
            ("file2.docx", b"Content 2", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
            ("file3.md", b"Content 3", "text/markdown"),
        ]

        for filename, content, content_type in files_to_upload:
            files = {"file": (filename, io.BytesIO(content), content_type)}
            response = await authenticated_client.post(
                f"/api/v1/sources/projects/{test_project['id']}/sources",
                files=files,
            )
            assert response.status_code == 201

        # List sources
        response = await authenticated_client.get(
            f"/api/v1/sources/projects/{test_project['id']}/sources"
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["sources"]) == 3
        assert data["total"] == 3
        assert data["page"] == 1
        assert data["pageSize"] == 20

        # Verify sorted by date (newest first)
        filenames = [s["filename"] for s in data["sources"]]
        assert "file3.md" in filenames[0]  # Last uploaded

    @pytest.mark.asyncio
    async def test_list_sources_filter_by_status(
        self, test_db, authenticated_client, test_project
    ):
        """Test filtering sources by status."""
        # Upload a source
        files = {"file": ("test.pdf", io.BytesIO(b"content"), "application/pdf")}
        response = await authenticated_client.post(
            f"/api/v1/sources/projects/{test_project['id']}/sources",
            files=files,
        )
        assert response.status_code == 201

        # Filter by uploaded status
        response = await authenticated_client.get(
            f"/api/v1/sources/projects/{test_project['id']}/sources?status=uploaded"
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["sources"]) == 1
        assert data["sources"][0]["status"] == "uploaded"

        # Filter by parsed status (should be empty)
        response = await authenticated_client.get(
            f"/api/v1/sources/projects/{test_project['id']}/sources?status=parsed"
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["sources"]) == 0

    @pytest.mark.asyncio
    async def test_list_sources_filter_by_file_type(
        self, test_db, authenticated_client, test_project
    ):
        """Test filtering sources by file type."""
        # Upload different file types
        files_to_upload = [
            ("file1.pdf", b"Content 1", "application/pdf"),
            ("file2.pdf", b"Content 2", "application/pdf"),
            ("file3.md", b"Content 3", "text/markdown"),
        ]

        for filename, content, content_type in files_to_upload:
            files = {"file": (filename, io.BytesIO(content), content_type)}
            await authenticated_client.post(
                f"/api/v1/sources/projects/{test_project['id']}/sources",
                files=files,
            )

        # Filter by PDF
        response = await authenticated_client.get(
            f"/api/v1/sources/projects/{test_project['id']}/sources?file_type=pdf"
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["sources"]) == 2
        assert all(s["file_type"] == "pdf" for s in data["sources"])

    @pytest.mark.asyncio
    async def test_list_sources_other_users_project(
        self, test_db, authenticated_client, second_user_project
    ):
        """Test that users cannot list sources in projects they don't own."""
        response = await authenticated_client.get(
            f"/api/v1/sources/projects/{second_user_project['id']}/sources"
        )

        assert response.status_code == 404


class TestSourcePagination:
    """Tests for source listing pagination."""

    @pytest.mark.asyncio
    async def test_list_sources_default_pagination(
        self, test_db, authenticated_client, test_project
    ):
        """Test default pagination parameters."""
        # Upload 3 sources
        for i in range(3):
            files = {"file": (f"file{i}.pdf", io.BytesIO(b"content"), "application/pdf")}
            await authenticated_client.post(
                f"/api/v1/sources/projects/{test_project['id']}/sources",
                files=files,
            )

        response = await authenticated_client.get(
            f"/api/v1/sources/projects/{test_project['id']}/sources"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 3
        assert data["page"] == 1
        assert data["pageSize"] == 20  # Default
        assert len(data["sources"]) == 3

    @pytest.mark.asyncio
    async def test_list_sources_custom_page_size(
        self, test_db, authenticated_client, test_project
    ):
        """Test custom page size."""
        # Upload 5 sources
        for i in range(5):
            files = {"file": (f"file{i}.pdf", io.BytesIO(b"content"), "application/pdf")}
            await authenticated_client.post(
                f"/api/v1/sources/projects/{test_project['id']}/sources",
                files=files,
            )

        # Request page 1 with pageSize=2
        response = await authenticated_client.get(
            f"/api/v1/sources/projects/{test_project['id']}/sources?page=1&pageSize=2"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 5
        assert data["page"] == 1
        assert data["pageSize"] == 2
        assert len(data["sources"]) == 2

        # Request page 2
        response = await authenticated_client.get(
            f"/api/v1/sources/projects/{test_project['id']}/sources?page=2&pageSize=2"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["page"] == 2
        assert len(data["sources"]) == 2

        # Request page 3 (last page, only 1 item)
        response = await authenticated_client.get(
            f"/api/v1/sources/projects/{test_project['id']}/sources?page=3&pageSize=2"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["page"] == 3
        assert len(data["sources"]) == 1

    @pytest.mark.asyncio
    async def test_list_sources_empty_page(
        self, test_db, authenticated_client, test_project
    ):
        """Test requesting a page beyond available data."""
        # Upload 2 sources
        for i in range(2):
            files = {"file": (f"file{i}.pdf", io.BytesIO(b"content"), "application/pdf")}
            await authenticated_client.post(
                f"/api/v1/sources/projects/{test_project['id']}/sources",
                files=files,
            )

        # Request page 5 (beyond available data)
        response = await authenticated_client.get(
            f"/api/v1/sources/projects/{test_project['id']}/sources?page=5&pageSize=20"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2
        assert data["page"] == 5
        assert len(data["sources"]) == 0  # Empty page


class TestSourceRetrieval:
    """Tests for get source details endpoint."""

    @pytest.mark.asyncio
    async def test_get_source_success(
        self, test_db, authenticated_client, test_project
    ):
        """Test retrieving source details."""
        # Upload a source
        files = {"file": ("test.pdf", io.BytesIO(b"PDF content"), "application/pdf")}
        upload_response = await authenticated_client.post(
            f"/api/v1/sources/projects/{test_project['id']}/sources",
            files=files,
        )
        source_id = upload_response.json()["id"]

        # Get source details
        response = await authenticated_client.get(
            f"/api/v1/sources/sources/{source_id}"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == source_id
        assert data["filename"] == "test.pdf"
        assert data["file_type"] == "pdf"
        assert data["status"] == "uploaded"

    @pytest.mark.asyncio
    async def test_get_nonexistent_source(
        self, test_db, authenticated_client
    ):
        """Test retrieving a source that doesn't exist."""
        fake_source_id = str(ObjectId())

        response = await authenticated_client.get(
            f"/api/v1/sources/sources/{fake_source_id}"
        )

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_get_other_users_source(
        self, test_db, authenticated_client, second_user_client, second_user_project
    ):
        """Test that users cannot retrieve sources they don't own."""
        # Second user uploads a source
        files = {"file": ("test.pdf", io.BytesIO(b"content"), "application/pdf")}
        upload_response = await second_user_client.post(
            f"/api/v1/sources/projects/{second_user_project['id']}/sources",
            files=files,
        )
        source_id = upload_response.json()["id"]

        # First user tries to access it
        response = await authenticated_client.get(
            f"/api/v1/sources/sources/{source_id}"
        )

        assert response.status_code == 404  # Security: returns 404 not 403


class TestSourceUpdate:
    """Tests for source update endpoint."""

    @pytest.mark.asyncio
    async def test_update_source_filename_success(
        self, test_db, authenticated_client, test_project
    ):
        """Test successful source filename update."""
        # Upload a source first
        files = {"file": ("original.pdf", io.BytesIO(b"content"), "application/pdf")}
        upload_response = await authenticated_client.post(
            f"/api/v1/sources/projects/{test_project['id']}/sources",
            files=files,
        )
        assert upload_response.status_code == 201
        source_id = upload_response.json()["id"]

        # Update the filename
        response = await authenticated_client.put(
            f"/api/v1/sources/sources/{source_id}",
            json={"filename": "renamed-document.pdf"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["filename"] == "renamed-document.pdf"
        assert data["file_type"] == "pdf"  # Type remains the same
        assert data["id"] == source_id

    @pytest.mark.asyncio
    async def test_update_source_filename_different_extension_blocked(
        self, test_db, authenticated_client, test_project
    ):
        """Test that changing file extension is blocked."""
        # Upload a PDF
        files = {"file": ("original.pdf", io.BytesIO(b"content"), "application/pdf")}
        upload_response = await authenticated_client.post(
            f"/api/v1/sources/projects/{test_project['id']}/sources",
            files=files,
        )
        source_id = upload_response.json()["id"]

        # Try to rename with different extension
        response = await authenticated_client.put(
            f"/api/v1/sources/sources/{source_id}",
            json={"filename": "changed.docx"},
        )

        assert response.status_code == 400
        detail = response.json()["detail"]
        assert detail["code"] == "EXTENSION_CHANGE_NOT_ALLOWED"
        assert "extension" in detail["message"].lower()

    @pytest.mark.asyncio
    async def test_update_source_invalid_filename(
        self, test_db, authenticated_client, test_project
    ):
        """Test update with invalid filename (path traversal attempt)."""
        files = {"file": ("original.pdf", io.BytesIO(b"content"), "application/pdf")}
        upload_response = await authenticated_client.post(
            f"/api/v1/sources/projects/{test_project['id']}/sources",
            files=files,
        )
        source_id = upload_response.json()["id"]

        # Try path traversal - Pydantic validation returns 422
        response = await authenticated_client.put(
            f"/api/v1/sources/sources/{source_id}",
            json={"filename": "../../../etc/passwd"},
        )

        assert response.status_code == 422  # Pydantic validation error

    @pytest.mark.asyncio
    async def test_update_source_not_found(self, test_db, authenticated_client):
        """Test updating a non-existent source."""
        fake_id = str(ObjectId())
        response = await authenticated_client.put(
            f"/api/v1/sources/sources/{fake_id}",
            json={"filename": "newname.pdf"},
        )

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_update_source_invalid_id(self, test_db, authenticated_client):
        """Test updating with invalid source ID format."""
        response = await authenticated_client.put(
            "/api/v1/sources/sources/invalid-id",
            json={"filename": "newname.pdf"},
        )

        # Returns 404 (security: don't expose invalid ID format)
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_update_other_users_source(
        self, test_db, authenticated_client, second_user_client, second_user_project
    ):
        """Test that users cannot update sources they don't own."""
        # Second user uploads a source
        files = {"file": ("test.pdf", io.BytesIO(b"content"), "application/pdf")}
        upload_response = await second_user_client.post(
            f"/api/v1/sources/projects/{second_user_project['id']}/sources",
            files=files,
        )
        source_id = upload_response.json()["id"]

        # First user tries to update it
        response = await authenticated_client.put(
            f"/api/v1/sources/sources/{source_id}",
            json={"filename": "hacked.pdf"},
        )

        assert response.status_code == 404  # Security: returns 404 not 403

    @pytest.mark.asyncio
    async def test_update_source_unauthorized(self, test_db, test_project):
        """Test updating without authentication."""
        # Create client without auth
        client = AsyncClient(app=app, base_url="http://test")

        response = await client.put(
            f"/api/v1/sources/sources/{str(ObjectId())}",
            json={"filename": "newname.pdf"},
        )

        assert response.status_code == 403

        await client.aclose()


class TestSourceDeletion:
    """Tests for source deletion endpoint."""

    @pytest.mark.asyncio
    async def test_delete_source_success(
        self, test_db, authenticated_client, test_project
    ):
        """Test successful source deletion."""
        # Upload a source
        files = {"file": ("test.pdf", io.BytesIO(b"content"), "application/pdf")}
        upload_response = await authenticated_client.post(
            f"/api/v1/sources/projects/{test_project['id']}/sources",
            files=files,
        )
        source_data = upload_response.json()
        source_id = source_data["id"]
        s3_key = source_data["s3_key"]

        # Verify file exists in S3
        exists_before = await s3_client.file_exists(s3_key)
        assert exists_before is True

        # Delete source
        response = await authenticated_client.delete(
            f"/api/v1/sources/sources/{source_id}"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["deleted_id"] == source_id
        assert "deleted successfully" in data["message"]

        # Verify file deleted from S3
        exists_after = await s3_client.file_exists(s3_key)
        assert exists_after is False

        # Verify source no longer retrievable
        get_response = await authenticated_client.get(
            f"/api/v1/sources/sources/{source_id}"
        )
        assert get_response.status_code == 404

    @pytest.mark.asyncio
    async def test_delete_nonexistent_source(
        self, test_db, authenticated_client
    ):
        """Test deleting a source that doesn't exist."""
        fake_source_id = str(ObjectId())

        response = await authenticated_client.delete(
            f"/api/v1/sources/sources/{fake_source_id}"
        )

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_delete_other_users_source(
        self, test_db, authenticated_client, second_user_client, second_user_project
    ):
        """Test that users cannot delete sources they don't own."""
        # Second user uploads a source
        files = {"file": ("test.pdf", io.BytesIO(b"content"), "application/pdf")}
        upload_response = await second_user_client.post(
            f"/api/v1/sources/projects/{second_user_project['id']}/sources",
            files=files,
        )
        source_id = upload_response.json()["id"]

        # First user tries to delete it
        response = await authenticated_client.delete(
            f"/api/v1/sources/sources/{source_id}"
        )

        assert response.status_code == 404  # Security: returns 404 not 403

        # Verify source still exists
        get_response = await second_user_client.get(
            f"/api/v1/sources/sources/{source_id}"
        )
        assert get_response.status_code == 200


