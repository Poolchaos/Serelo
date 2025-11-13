# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Tests for security headers middleware.

Validates that all security headers are properly set on HTTP responses.
"""
import pytest
from httpx import AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_content_security_policy_header():
    """Test that Content-Security-Policy header is present and correct."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/v1/projects")

        assert "Content-Security-Policy" in response.headers
        csp = response.headers["Content-Security-Policy"]

        # Verify key CSP directives
        assert "default-src 'self'" in csp
        assert "script-src 'self'" in csp
        assert "style-src 'self'" in csp
        assert "frame-ancestors 'none'" in csp
        # Verify analytics/monitoring domains are allowed
        assert "https://*.sentry.io" in csp
        assert "https://*.posthog.com" in csp


@pytest.mark.asyncio
async def test_x_content_type_options_header():
    """Test that X-Content-Type-Options header is present."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/v1/projects")

        assert "X-Content-Type-Options" in response.headers
        assert response.headers["X-Content-Type-Options"] == "nosniff"


@pytest.mark.asyncio
async def test_x_frame_options_header():
    """Test that X-Frame-Options header is present."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/v1/projects")

        assert "X-Frame-Options" in response.headers
        assert response.headers["X-Frame-Options"] == "DENY"


@pytest.mark.asyncio
async def test_referrer_policy_header():
    """Test that Referrer-Policy header is present."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/v1/projects")

        assert "Referrer-Policy" in response.headers
        assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"


@pytest.mark.asyncio
async def test_security_headers_on_post_request(authenticated_client):
    """Test that security headers are present on POST requests.

    This verifies headers are applied to all HTTP methods, not just GET.
    Uses authenticated endpoint to test real-world scenario.
    """
    # Make authenticated POST request to create project
    response = await authenticated_client.post(
        "/api/v1/projects",
        json={
            "name": "Security Test Project",
            "description": "Testing security headers on POST"
        }
    )

    # Verify all security headers are present (regardless of status code)
    assert "Content-Security-Policy" in response.headers
    assert "X-Content-Type-Options" in response.headers
    assert "X-Frame-Options" in response.headers
    assert "Referrer-Policy" in response.headers
    assert "X-XSS-Protection" in response.headers


@pytest.mark.asyncio
async def test_x_xss_protection_header():
    """Test that X-XSS-Protection header is present for defense-in-depth."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/v1/projects")

        assert "X-XSS-Protection" in response.headers
        assert response.headers["X-XSS-Protection"] == "1; mode=block"

