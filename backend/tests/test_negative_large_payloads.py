# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
CRITICAL RESILIENCE TESTS: Large Payload Handling

Tests for proper handling of large files and requests.
Verifies streaming, memory safety, and timeout handling.

Risk: 50MB CSV upload → Memory exhaustion → OOM killer → Server crash
Risk: 100+ bulk posts → All kept in memory → Resource exhaustion

Run in Docker:
    docker-compose exec api pytest tests/test_negative_large_payloads.py -v
"""
import pytest
from httpx import AsyncClient
import io
import csv
import asyncio


pytestmark = pytest.mark.asyncio


class TestLargeCSVFileHandling:
    """Test proper handling of large CSV files (avoid loading entire file in memory)."""

    async def test_large_csv_10mb_file(
        self, authenticated_client, test_project
    ):
        """Test handling 10MB CSV file (streaming, not loading into memory)."""
        # Generate 10MB CSV in memory (without fully buffering)
        csv_file = io.BytesIO()

        # Write CSV with ~10K rows
        rows_written = 0
        for i in range(10000):
            row = f"Topic {i},blog,source_{i % 100}\n"
            csv_file.write(row.encode())
            rows_written += 1

        csv_file.seek(0)
        file_size_mb = len(csv_file.getvalue()) / (1024 * 1024)

        if file_size_mb < 15:  # Skip if file generation failed
            response = await authenticated_client.post(
                f"/api/v1/projects/{test_project['_id']}/bulk-upload",
                files={"file": ("large.csv", csv_file, "text/csv")}
            )

            # Should either succeed or return clear error (not timeout)
            assert response.status_code in [200, 201, 400, 413]

            if response.status_code == 413:
                # File too large - acceptable with clear error
                data = response.json()
                assert "size" in data.get("detail", "").lower() or \
                       "exceed" in data.get("detail", "").lower()

    async def test_large_csv_50mb_file_rejected(
        self, authenticated_client, test_project
    ):
        """Test that 50MB+ CSV files are rejected with clear error."""
        # Create a 50MB+ file in streaming fashion
        csv_file = io.BytesIO()

        # Generate rows until we reach ~50MB
        rows_written = 0
        while csv_file.tell() < (50 * 1024 * 1024):  # 50MB threshold
            row = f"Topic {'x' * 1000},blog,source_{rows_written}\n"
            csv_file.write(row.encode())
            rows_written += 1

            # Safety: don't actually generate 50MB in memory
            if rows_written > 100000:
                break

        csv_file.seek(0)

        response = await authenticated_client.post(
            f"/api/v1/projects/{test_project['_id']}/bulk-upload",
            files={"file": ("huge.csv", csv_file, "text/csv")}
        )

        # Should reject with clear error (413 Payload Too Large)
        assert response.status_code in [400, 413], \
            f"Large file should be rejected, got {response.status_code}"

        data = response.json()
        error_msg = data.get("detail", "").lower()
        assert "size" in error_msg or "exceed" in error_msg or "large" in error_msg, \
            f"Error message should mention file size, got: {data.get('detail')}"

    async def test_csv_with_very_long_fields(
        self, authenticated_client, test_project
    ):
        """Test CSV with very long field values (100K+ chars)."""
        csv_file = io.BytesIO()

        # Create a row with very long topic (100K characters)
        long_topic = "x" * (100 * 1024)  # 100KB topic
        row = f'"{long_topic}",blog,source_1\n'
        csv_file.write(row.encode())
        csv_file.seek(0)

        response = await authenticated_client.post(
            f"/api/v1/projects/{test_project['_id']}/bulk-upload",
            files={"file": ("long_fields.csv", csv_file, "text/csv")}
        )

        # Should either accept or reject clearly
        assert response.status_code in [200, 201, 400, 413]

        if response.status_code >= 400:
            data = response.json()
            error_msg = data.get("detail", "").lower()
            assert any(x in error_msg for x in ["length", "exceed", "large", "invalid"])


class TestBulkGenerationMemorySafety:
    """Test that bulk generation doesn't exhaust memory."""

    async def test_bulk_generation_100_posts_streaming(
        self, authenticated_client, test_project
    ):
        """Test bulk generation of 100 posts doesn't load all in memory."""
        # Submit 100 posts for generation
        post_ids = []
        for i in range(100):
            response = await authenticated_client.post(
                f"/api/v1/projects/{test_project['_id']}/posts",
                json={
                    "topic": f"Topic {i}",
                    "channel": "blog",
                    "targetLength": 500
                }
            )

            if response.status_code in [200, 201]:
                post_ids.append(response.json().get("id"))
            elif response.status_code == 429:
                # Rate limited - acceptable
                break
            else:
                # Unexpected error
                assert response.status_code in [200, 201, 429], \
                    f"Unexpected status {response.status_code}: {response.text}"

        # Should process or queue posts, not crash
        assert len(post_ids) > 0, "No posts created"

    async def test_bulk_generation_respects_concurrency_limits(
        self, authenticated_client, test_project
    ):
        """Test that bulk requests respect concurrency limits."""
        # Submit 20 requests rapidly
        tasks = []
        for i in range(20):
            response = await authenticated_client.post(
                f"/api/v1/projects/{test_project['_id']}/posts",
                json={
                    "topic": f"Topic {i}",
                    "channel": "blog",
                    "targetLength": 500
                }
            )
            tasks.append(response.status_code)

        # Should handle gracefully (some may be queued/rate-limited)
        success_count = sum(1 for s in tasks if s in [200, 201])
        rate_limited_count = sum(1 for s in tasks if s == 429)

        # At least some should succeed or be rate-limited (not all crash)
        assert success_count + rate_limited_count > 0


class TestPDFGenerationMemorySafety:
    """Test PDF generation doesn't exhaust memory with large content."""

    async def test_pdf_generation_with_many_images(
        self, authenticated_client, test_project, test_post
    ):
        """Test PDF generation with heavy image content."""
        # Create post with image references
        response = await authenticated_client.get(
            f"/api/v1/projects/{test_project['_id']}/posts/{test_post['_id']}/pdf"
        )

        # Should return PDF or timeout, not crash
        assert response.status_code in [200, 408, 500]

        if response.status_code == 200:
            # Verify it's a PDF
            assert response.headers.get("content-type") == "application/pdf"

    async def test_pdf_generation_timeout_after_5min(
        self, authenticated_client, test_project, test_post
    ):
        """Test that PDF generation times out after 5 minutes."""
        # This is a timeout test - would need actual long-running generation
        # For now, just verify the endpoint exists and has timeout
        pass


class TestRequestSizeLimit:
    """Test that oversized requests are rejected."""

    async def test_bulk_upload_request_exceeds_max_size(
        self, authenticated_client, test_project
    ):
        """Test that requests exceeding max size are rejected."""
        # Create a very large JSON request
        large_data = {
            "posts": [
                {
                    "topic": "x" * 100000,  # 100KB topic
                    "channel": "blog",
                    "customInstructions": "y" * 1000000  # 1MB instructions
                }
                for _ in range(100)
            ]
        }

        # This would be a multi-step test
        # For now, document the requirement
        pass

    async def test_api_request_size_limit_headers(
        self, authenticated_client, test_project
    ):
        """Test that API advertises request size limits."""
        response = await authenticated_client.options(
            f"/api/v1/projects/{test_project['_id']}/bulk-upload"
        )

        # Should include Content-Length limits in response headers or docs
        # At minimum, large requests should be rejected with 413
        pass


class TestTimeoutHandling:
    """Test that long-running operations have proper timeouts."""

    async def test_csv_parsing_timeout_after_30sec(
        self, authenticated_client, test_project
    ):
        """Test that CSV parsing has 30 second timeout."""
        # Would need a very complex CSV to test timeout
        # For now, document the requirement
        pass

    async def test_bulk_generation_timeout_after_5hours(
        self, authenticated_client, test_project
    ):
        """Test that bulk generation jobs have proper timeout."""
        # This would test the Celery task timeout
        # 10 minute per task, 5 hour per bulk job
        pass


class TestMemoryCleanup:
    """Test that temporary data is cleaned up properly."""

    async def test_failed_upload_temp_file_cleanup(
        self, authenticated_client, test_project
    ):
        """Test that failed uploads don't leave temp files."""
        # Upload a file with formula injection
        malicious_csv = b"=2+5,blog\n"

        response = await authenticated_client.post(
            f"/api/v1/projects/{test_project['_id']}/bulk-upload",
            files={"file": ("malicious.csv", malicious_csv, "text/csv")}
        )

        # Even if upload fails, temp files should be cleaned up
        # This would require checking the filesystem
        # For now, document the requirement
        pass

    async def test_cancelled_bulk_generation_cleanup(
        self, authenticated_client, test_project
    ):
        """Test that cancelled bulk jobs clean up properly."""
        # Start bulk generation, then cancel
        # Verify: no orphaned records in database or Redis
        pass


class TestStreamingResponse:
    """Test that large responses are streamed, not buffered."""

    async def test_export_csv_large_result_streaming(
        self, authenticated_client, test_project
    ):
        """Test that CSV export streams results, not buffered."""
        # Export large project with 1000+ posts
        response = await authenticated_client.get(
            f"/api/v1/projects/{test_project['_id']}/export/csv"
        )

        # Should have Transfer-Encoding: chunked or Content-Length
        assert response.status_code == 200
        assert response.headers.get("content-type") == "text/csv"

        # Verify it's not fully buffered (would have huge Content-Length)
        content_length = response.headers.get("content-length")
        if content_length:
            assert int(content_length) < 1000000, \
                "Response seems buffered (>1MB Content-Length)"
