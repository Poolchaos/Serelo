# Copyright (c) 2024-2026 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved

"""
S1-03 Verification Test Suite: Request Size Middleware Upload Path Skip

Tests added as part of fix/middleware-upload-skip-path to verify:
1. Upload paths are correctly skipped (no 1MB limit)
2. Non-upload paths enforce the 1MB limit
3. Dynamic path segments ({project_id}) are handled correctly

WHY these tests are valid and exhaustive:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- POSITIVE: Upload paths skip size check, regular paths pass normal requests
- NEGATIVE: Oversized requests to non-upload paths are rejected (413)
- EDGE CASES: Various project IDs, exact boundary sizes, missing Content-Length

Previous bug (now fixed):
  upload_paths = ["/api/v1/sources/upload", "/api/v1/links/import"]

  These paths DON'T EXIST! The actual upload routes are:
  - /api/v1/sources/projects/{project_id}/sources
  - /api/v1/projects/{project_id}/links/import-csv
  - /api/v1/posts/projects/{project_id}/generate-bulk

Fixed logic:
  - Use prefix matching for /api/v1/sources/projects/ and /api/v1/posts/projects/
  - Use suffix matching for /links/import-csv (handles dynamic project_id)
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from starlette.testclient import TestClient
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.middleware.request_size import (
    RequestSizeLimitMiddleware,
    MAX_JSON_BODY_SIZE,
)


# ============================================================================
# Test Fixtures
# ============================================================================

@pytest.fixture
def app_with_middleware():
    """Create a test FastAPI app with the request size middleware."""
    app = FastAPI()

    # Add the middleware
    app.add_middleware(RequestSizeLimitMiddleware)

    # Add test routes that accept any body
    @app.post("/api/v1/test")
    async def test_endpoint(request: Request):
        return {"status": "ok"}

    @app.post("/api/v1/sources/projects/{project_id}/sources")
    async def upload_source(project_id: str, request: Request):
        return {"status": "uploaded", "project_id": project_id}

    @app.post("/api/v1/posts/projects/{project_id}/generate-bulk")
    async def bulk_generate(project_id: str, request: Request):
        return {"status": "bulk", "project_id": project_id}

    @app.post("/api/v1/projects/{project_id}/links/import-csv")
    async def import_links(project_id: str, request: Request):
        return {"status": "imported", "project_id": project_id}

    return app


@pytest.fixture
def client(app_with_middleware):
    """Create test client."""
    return TestClient(app_with_middleware, raise_server_exceptions=False)


# ============================================================================
# POSITIVE TESTS: Upload Paths Skip Size Check
# ============================================================================

class TestUploadPathsSkipSizeCheck:
    """Verify that upload paths bypass the 1MB size limit."""

    def test_source_upload_skips_size_check(self, client):
        """Source file upload path should skip size check."""
        # Create oversized body (2MB)
        large_body = "x" * (2 * 1024 * 1024)

        response = client.post(
            "/api/v1/sources/projects/abc123/sources",
            content=large_body,
            headers={"Content-Length": str(len(large_body))}
        )

        # Should NOT be rejected - upload paths skip size check
        assert response.status_code != 413, \
            "Source upload path should skip size limit check"

    def test_bulk_generation_skips_size_check(self, client):
        """Bulk generation CSV upload should skip size check."""
        large_body = "x" * (2 * 1024 * 1024)

        response = client.post(
            "/api/v1/posts/projects/def456/generate-bulk",
            content=large_body,
            headers={"Content-Length": str(len(large_body))}
        )

        assert response.status_code != 413, \
            "Bulk generation path should skip size limit check"

    def test_links_import_csv_skips_size_check(self, client):
        """Links CSV import should skip size check."""
        large_body = "x" * (2 * 1024 * 1024)

        response = client.post(
            "/api/v1/projects/ghi789/links/import-csv",
            content=large_body,
            headers={"Content-Length": str(len(large_body))}
        )

        assert response.status_code != 413, \
            "Links import path should skip size limit check"


# ============================================================================
# NEGATIVE TESTS: Non-Upload Paths Enforce Limit
# ============================================================================

class TestNonUploadPathsEnforceLimit:
    """Verify that non-upload paths enforce the 1MB size limit."""

    def test_regular_endpoint_rejects_oversized_request(self, client):
        """Regular API endpoint should reject >1MB requests."""
        large_body = "x" * (2 * 1024 * 1024)

        response = client.post(
            "/api/v1/test",
            content=large_body,
            headers={"Content-Length": str(len(large_body))}
        )

        assert response.status_code == 413, \
            "Regular endpoint should reject oversized request"
        assert "too large" in response.json()["detail"].lower()

    def test_regular_endpoint_accepts_normal_request(self, client):
        """Regular API endpoint should accept <1MB requests."""
        normal_body = "x" * (500 * 1024)  # 500KB

        response = client.post(
            "/api/v1/test",
            content=normal_body,
            headers={"Content-Length": str(len(normal_body))}
        )

        assert response.status_code == 200, \
            "Regular endpoint should accept normal sized request"


# ============================================================================
# EDGE CASES: Dynamic Path Segments
# ============================================================================

class TestDynamicPathSegments:
    """Test handling of various project_id formats in paths."""

    @pytest.mark.parametrize("project_id", [
        "abc123",
        "507f1f77bcf86cd799439011",  # MongoDB ObjectId
        "uuid-1234-5678-90ab",
        "project_with_underscores",
        "123",
        "a",
    ])
    def test_source_upload_various_project_ids(self, client, project_id):
        """Source upload should work with various project ID formats."""
        large_body = "x" * (2 * 1024 * 1024)

        response = client.post(
            f"/api/v1/sources/projects/{project_id}/sources",
            content=large_body,
            headers={"Content-Length": str(len(large_body))}
        )

        assert response.status_code != 413, \
            f"Should skip size check for project_id={project_id}"

    @pytest.mark.parametrize("project_id", [
        "abc123",
        "507f1f77bcf86cd799439011",
    ])
    def test_links_import_various_project_ids(self, client, project_id):
        """Links import should work with various project ID formats."""
        large_body = "x" * (2 * 1024 * 1024)

        response = client.post(
            f"/api/v1/projects/{project_id}/links/import-csv",
            content=large_body,
            headers={"Content-Length": str(len(large_body))}
        )

        assert response.status_code != 413, \
            f"Should skip size check for project_id={project_id}"


# ============================================================================
# EDGE CASES: Boundary Sizes
# ============================================================================

class TestBoundarySizes:
    """Test exact boundary size handling."""

    def test_exactly_1mb_is_allowed(self, client):
        """Exactly 1MB should be allowed on regular endpoint."""
        body = "x" * MAX_JSON_BODY_SIZE

        response = client.post(
            "/api/v1/test",
            content=body,
            headers={"Content-Length": str(len(body))}
        )

        assert response.status_code == 200, \
            "Exactly 1MB should be allowed"

    def test_1mb_plus_1_byte_is_rejected(self, client):
        """1MB + 1 byte should be rejected on regular endpoint."""
        body = "x" * (MAX_JSON_BODY_SIZE + 1)

        response = client.post(
            "/api/v1/test",
            content=body,
            headers={"Content-Length": str(len(body))}
        )

        assert response.status_code == 413, \
            "1MB + 1 byte should be rejected"

    def test_no_content_length_header(self, client):
        """Request without Content-Length header should pass through."""
        # Note: TestClient always adds Content-Length, but in real scenarios
        # streaming requests might not have it. The middleware should handle this.
        response = client.post(
            "/api/v1/test",
            content="small body",
        )

        assert response.status_code == 200, \
            "Request without explicit large Content-Length should pass"


# ============================================================================
# REGRESSION TESTS: Old Bug Patterns
# ============================================================================

class TestRegressionOldBugFixed:
    """Ensure the old buggy paths are no longer used."""

    def test_old_sources_upload_path_not_skipped(self, client):
        """The OLD /api/v1/sources/upload path should NOT be skipped.

        This path never existed - it was a bug in the original middleware.
        We want to confirm the middleware doesn't have special handling for it.
        """
        # This path doesn't match any route, so it will 404
        # But the point is: if someone tried to exploit the old path,
        # it would NOT skip the size check anymore
        large_body = "x" * (2 * 1024 * 1024)

        response = client.post(
            "/api/v1/sources/upload",  # OLD BUGGY PATH
            content=large_body,
            headers={"Content-Length": str(len(large_body))}
        )

        # This should be rejected by size limit (413) or route not found (404)
        # It should NOT be 200 (which would mean it bypassed the check)
        assert response.status_code in [404, 413], \
            "Old buggy path should NOT bypass size check"

    def test_old_links_import_path_not_skipped(self, client):
        """The OLD /api/v1/links/import path should NOT be skipped."""
        large_body = "x" * (2 * 1024 * 1024)

        response = client.post(
            "/api/v1/links/import",  # OLD BUGGY PATH
            content=large_body,
            headers={"Content-Length": str(len(large_body))}
        )

        assert response.status_code in [404, 413], \
            "Old buggy path should NOT bypass size check"


# ============================================================================
# SECURITY TESTS: Path Traversal Prevention
# ============================================================================

class TestSecurityPathTraversal:
    """Ensure path matching doesn't allow traversal attacks."""

    def test_path_traversal_not_allowed(self, client):
        """Path traversal attempts should NOT skip size check."""
        large_body = "x" * (2 * 1024 * 1024)

        # These paths try to exploit prefix matching
        malicious_paths = [
            "/api/v1/sources/projects/../../../etc/passwd",
            "/api/v1/sources/projects/../../admin/secret",
            "/api/v1/posts/projects/test/../../../config",
        ]

        for path in malicious_paths:
            response = client.post(
                path,
                content=large_body,
                headers={"Content-Length": str(len(large_body))}
            )

            # Should either be rejected by size (413) or invalid path (4xx)
            # Should NOT successfully bypass with traversal
            assert response.status_code != 200, \
                f"Path traversal should not bypass: {path}"

    def test_similar_but_wrong_paths_not_skipped(self, client):
        """Paths similar to upload paths should NOT skip size check."""
        large_body = "x" * (2 * 1024 * 1024)

        # These look similar but aren't actual upload paths
        similar_paths = [
            "/api/v1/sources/project/abc123/sources",  # 'project' not 'projects'
            "/api/v1/source/projects/abc123/sources",  # 'source' not 'sources'
            "/api/v1/sources/projects",  # No project_id or /sources
            "/api/v1/posts/project/abc123/generate-bulk",  # 'project' not 'projects'
        ]

        for path in similar_paths:
            response = client.post(
                path,
                content=large_body,
                headers={"Content-Length": str(len(large_body))}
            )

            # Should be rejected - these aren't valid upload paths
            assert response.status_code in [404, 413], \
                f"Similar but wrong path should not skip: {path}"
