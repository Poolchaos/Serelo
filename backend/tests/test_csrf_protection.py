# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Tests for CSRF protection functionality.

These tests validate that CSRF tokens are properly generated, validated, and
enforced on state-changing operations (POST, PUT, PATCH, DELETE).

NOTE: These tests validate the password-strength endpoint which has CSRF protection.
Other endpoints may not have CSRF validation yet - this is a security gap that
needs to be addressed by adding csrf_protect.validate_csrf() to all state-changing endpoints.
"""
import pytest
from httpx import AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_csrf_token_generation():
    """Test that CSRF token endpoint generates a valid token."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/v1/auth/csrf-token")

        assert response.status_code == 200
        data = response.json()
        assert "csrf_token" in data
        assert "message" in data
        assert len(data["csrf_token"]) > 0

        # Verify cookie was set
        assert "fastapi-csrf-token" in response.cookies


@pytest.mark.asyncio
async def test_get_requests_dont_require_csrf():
    """Test that GET requests work without CSRF token."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # GET requests should work without CSRF token
        # Testing with CSRF token endpoint which is a GET request
        response = await client.get("/api/v1/auth/csrf-token")

        # Should succeed - CSRF doesn't apply to GET requests
        assert response.status_code == 200


@pytest.mark.asyncio
async def test_head_requests_dont_require_csrf():
    """Test that HEAD requests work without CSRF token."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.head("/api/v1/auth/csrf-token")

        # HEAD requests should work (returns 200 or 405 depending on endpoint)
        # The important thing is it's not a CSRF error (403 with CSRF_TOKEN_INVALID)
        assert response.status_code != 403




@pytest.mark.asyncio
async def test_post_with_valid_csrf_token():
    """Test that POST requests succeed with valid CSRF token."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Get CSRF token
        token_response = await client.get("/api/v1/auth/csrf-token")
        assert token_response.status_code == 200
        csrf_token = token_response.json()["csrf_token"]

        # Use the token for a POST request to password-strength endpoint
        response = await client.post(
            "/api/v1/auth/password-strength",
            json={"password": "TestPassword123!"},
            headers={"X-CSRF-Token": csrf_token},
            cookies=token_response.cookies
        )

        # Should succeed with valid token
        assert response.status_code == 200
        data = response.json()
        assert "strength" in data
        assert "score" in data


@pytest.mark.asyncio
async def test_post_without_csrf_token_fails():
    """Test that POST requests without CSRF token are blocked."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Try POST without CSRF token to password-strength endpoint
        response = await client.post(
            "/api/v1/auth/password-strength",
            json={"password": "TestPassword123!"}
        )

        # Should fail with 403 Forbidden
        assert response.status_code == 403
        data = response.json()
        assert "detail" in data
        # Check for CSRF-related error message
        detail_str = str(data["detail"]).upper()
        assert any(keyword in detail_str for keyword in ["CSRF", "TOKEN", "COOKIE"])


@pytest.mark.asyncio
async def test_post_with_invalid_csrf_token_fails():
    """Test that POST requests with invalid CSRF token are blocked."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Try POST with fake/invalid CSRF token
        response = await client.post(
            "/api/v1/auth/password-strength",
            json={"password": "TestPassword123!"},
            headers={"X-CSRF-Token": "invalid-fake-token-12345"}
        )

        # Should fail with 403 Forbidden
        assert response.status_code == 403
        data = response.json()
        assert "detail" in data
        detail_str = str(data["detail"]).upper()
        assert any(keyword in detail_str for keyword in ["CSRF", "TOKEN", "COOKIE"])


@pytest.mark.asyncio
async def test_csrf_token_without_cookie_succeeds():
    """Test that CSRF token in header works even without cookie.

    Note: fastapi-csrf-protect allows using just the header token without the cookie.
    This is acceptable as the token itself is signed and validated.
    """
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Get a CSRF token
        token_response = await client.get("/api/v1/auth/csrf-token")
        csrf_token = token_response.json()["csrf_token"]

        # Use token WITHOUT sending the cookie
        response = await client.post(
            "/api/v1/auth/password-strength",
            json={"password": "TestPassword123!"},
            headers={"X-CSRF-Token": csrf_token}
            # NOT passing cookies - but this is OK with this library
        )

        # Should succeed - library accepts header token alone
        assert response.status_code == 200
        data = response.json()
        assert "strength" in data


@pytest.mark.asyncio
async def test_csrf_token_reuse():
    """Test that a CSRF token can be reused for multiple requests within same session."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Get a CSRF token
        token_response = await client.get("/api/v1/auth/csrf-token")
        csrf_token = token_response.json()["csrf_token"]
        cookies = token_response.cookies

        # Use it for first request
        response1 = await client.post(
            "/api/v1/auth/password-strength",
            json={"password": "FirstPassword123!"},
            headers={"X-CSRF-Token": csrf_token},
            cookies=cookies
        )
        assert response1.status_code == 200

        # Reuse same token for second request
        response2 = await client.post(
            "/api/v1/auth/password-strength",
            json={"password": "SecondPassword456!"},
            headers={"X-CSRF-Token": csrf_token},
            cookies=cookies
        )
        assert response2.status_code == 200


@pytest.mark.asyncio
async def test_csrf_error_response_format():
    """Test that CSRF errors return consistent error format."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/auth/password-strength",
            json={"password": "TestPassword123!"}
        )

        assert response.status_code == 403
        data = response.json()

        # Should have detail field
        assert "detail" in data
        # Detail can be string or dict with code/message
        if isinstance(data["detail"], dict):
            assert "code" in data["detail"] or "message" in data["detail"]
        else:
            assert isinstance(data["detail"], str)


@pytest.mark.asyncio
async def test_csrf_token_with_mismatched_cookie():
    """Test that mismatched token and cookie are rejected."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Get a CSRF token
        token_response1 = await client.get("/api/v1/auth/csrf-token")
        csrf_token1 = token_response1.json()["csrf_token"]

        # Get another CSRF token (different cookie)
        token_response2 = await client.get("/api/v1/auth/csrf-token")
        cookies2 = token_response2.cookies

        # Try to use token1 with cookies2 (mismatch)
        response = await client.post(
            "/api/v1/auth/password-strength",
            json={"password": "TestPassword123!"},
            headers={"X-CSRF-Token": csrf_token1},
            cookies=cookies2  # Wrong cookie for this token
        )

        # Should fail - token and cookie must match
        assert response.status_code == 403


@pytest.mark.asyncio
async def test_csrf_token_in_cookie():
    """Test that CSRF token is properly set in cookie."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/v1/auth/csrf-token")

        assert response.status_code == 200

        # Check cookie attributes
        cookie = response.cookies.get("fastapi-csrf-token")
        assert cookie is not None
        assert len(cookie) > 0


@pytest.mark.asyncio
async def test_csrf_configuration():
    """Test that CSRF settings are configured correctly."""
    from app.core.csrf import csrf_settings

    # Verify cookie settings
    assert csrf_settings.cookie_key == "fastapi-csrf-token"
    assert csrf_settings.token_key == "X-CSRF-Token"
    assert csrf_settings.cookie_samesite == "lax"
    assert csrf_settings.secret_key is not None  # Should be set from JWT_SECRET_KEY

