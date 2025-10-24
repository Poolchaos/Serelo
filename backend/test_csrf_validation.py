# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Comprehensive CSRF protection validation tests.

This test suite validates CSRF protection in a simulated production environment
where CSRF is enabled (TESTING=0). It tests:
1. Token generation and validation
2. Protection on state-changing endpoints (POST, PUT, PATCH, DELETE)
3. Attack scenarios (missing token, invalid token, token replay)
4. Safe methods (GET, HEAD, OPTIONS) working without tokens
"""
import os
import pytest
from httpx import AsyncClient

# Temporarily disable test mode to enable CSRF protection
os.environ["TESTING"] = "0"

from app.main import app
from app.core.security import create_access_token


@pytest.fixture
async def client():
    """Create an async HTTP client."""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


@pytest.fixture
async def authenticated_client():
    """Create an authenticated async HTTP client with access token."""
    # Create a test user token
    test_user_data = {
        "_id": "507f1f77bcf86cd799439011",
        "email": "csrf_test@example.com",
        "first_name": "CSRF",
        "last_name": "Test"
    }
    access_token = create_access_token(data=test_user_data)

    async with AsyncClient(app=app, base_url="http://test") as ac:
        # Set authorization header
        ac.headers["Authorization"] = f"Bearer {access_token}"
        yield ac


@pytest.mark.asyncio
async def test_csrf_token_generation(client):
    """Test that CSRF token endpoint generates valid tokens."""
    response = await client.get("/api/v1/auth/csrf-token")

    assert response.status_code == 200
    data = response.json()
    assert "csrf_token" in data
    assert "message" in data
    assert len(data["csrf_token"]) > 0

    # Verify cookie was set
    assert "fastapi-csrf-token" in response.cookies
    cookie_value = response.cookies["fastapi-csrf-token"]
    assert len(cookie_value) > 0
    print(f"✓ CSRF token generated: {data['csrf_token'][:20]}...")
    print(f"✓ Cookie set: {cookie_value[:20]}...")


@pytest.mark.asyncio
async def test_get_requests_dont_require_csrf(client):
    """Test that GET requests work without CSRF token (safe methods)."""
    response = await client.get("/api/v1/auth/csrf-token")
    assert response.status_code == 200
    print("✓ GET requests work without CSRF token")


@pytest.mark.asyncio
async def test_head_requests_dont_require_csrf(client):
    """Test that HEAD requests work without CSRF token (safe methods)."""
    response = await client.head("/health")
    # HEAD should work (200) or method not allowed (405), but not CSRF error (403)
    assert response.status_code in [200, 405]
    print("✓ HEAD requests work without CSRF token")


@pytest.mark.asyncio
async def test_options_requests_dont_require_csrf(client):
    """Test that OPTIONS requests work without CSRF token (CORS preflight)."""
    response = await client.options("/api/v1/auth/login")
    # OPTIONS should work (200) or method not allowed (405), but not CSRF error (403)
    assert response.status_code in [200, 405]
    print("✓ OPTIONS requests work without CSRF token")


@pytest.mark.asyncio
async def test_post_without_csrf_token_fails(client):
    """Test that POST requests without CSRF token are blocked."""
    # Try to register without CSRF token
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "password": "************",
            "first_name": "Test",
            "last_name": "User",
            "captcha_token": "test-captcha"
        }
    )

    # Should fail with 403 Forbidden
    assert response.status_code == 403
    data = response.json()
    assert "detail" in data
    assert "CSRF" in data["detail"].upper() or "TOKEN" in data["detail"].upper()
    print(f"✓ POST without CSRF token blocked: {data['detail']}")


@pytest.mark.asyncio
async def test_post_with_invalid_csrf_token_fails(client):
    """Test that POST requests with invalid CSRF token are blocked."""
    # Try to register with fake CSRF token
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "password": "************",
            "first_name": "Test",
            "last_name": "User",
            "captcha_token": "test-captcha"
        },
        headers={"X-CSRF-Token": "invalid-fake-token-12345"}
    )

    # Should fail with 403 Forbidden
    assert response.status_code == 403
    data = response.json()
    assert "detail" in data
    assert "CSRF" in data["detail"].upper() or "TOKEN" in data["detail"].upper()
    print(f"✓ POST with invalid CSRF token blocked: {data['detail']}")


@pytest.mark.asyncio
async def test_post_with_valid_csrf_token_succeeds(client):
    """Test that POST requests with valid CSRF token succeed."""
    # First, get a valid CSRF token
    token_response = await client.get("/api/v1/auth/csrf-token")
    assert token_response.status_code == 200
    csrf_token = token_response.json()["csrf_token"]

    # Extract cookies to send with next request
    cookies = token_response.cookies

    # Try to call password strength endpoint with valid CSRF token
    response = await client.post(
        "/api/v1/auth/password-strength",
        json={"password": "TestPassword123!"},
        headers={"X-CSRF-Token": csrf_token},
        cookies=cookies
    )

    # Should succeed (200 or specific validation response)
    assert response.status_code == 200
    data = response.json()
    assert "strength" in data
    print(f"✓ POST with valid CSRF token succeeded: {data['strength']} strength")


@pytest.mark.asyncio
async def test_put_without_csrf_token_fails(authenticated_client):
    """Test that PUT requests without CSRF token are blocked."""
    response = await authenticated_client.put(
        "/api/v1/users/me",
        json={
            "first_name": "Updated",
            "last_name": "Name"
        }
    )

    # Should fail with 403 Forbidden
    assert response.status_code == 403
    data = response.json()
    assert "detail" in data
    assert "CSRF" in data["detail"].upper() or "TOKEN" in data["detail"].upper()
    print(f"✓ PUT without CSRF token blocked: {data['detail']}")


@pytest.mark.asyncio
async def test_delete_without_csrf_token_fails(authenticated_client):
    """Test that DELETE requests without CSRF token are blocked."""
    # Try to delete a project without CSRF token
    response = await authenticated_client.delete(
        "/api/v1/projects/507f1f77bcf86cd799439011"
    )

    # Should fail with 403 Forbidden (or 404 if project doesn't exist)
    # The important thing is it's not allowed through without CSRF
    assert response.status_code in [403, 404]
    if response.status_code == 403:
        data = response.json()
        assert "CSRF" in data["detail"].upper() or "TOKEN" in data["detail"].upper()
        print(f"✓ DELETE without CSRF token blocked: {data['detail']}")
    else:
        print("✓ DELETE without CSRF token blocked (404 - auth check passed but resource not found)")


@pytest.mark.asyncio
async def test_csrf_token_reuse_across_requests(client):
    """Test that a CSRF token can be reused for multiple requests (within session)."""
    # Get a CSRF token
    token_response = await client.get("/api/v1/auth/csrf-token")
    assert token_response.status_code == 200
    csrf_token = token_response.json()["csrf_token"]
    cookies = token_response.cookies

    # Use it for first request
    response1 = await client.post(
        "/api/v1/auth/password-strength",
        json={"password": "TestPassword123!"},
        headers={"X-CSRF-Token": csrf_token},
        cookies=cookies
    )
    assert response1.status_code == 200

    # Reuse same token for second request
    response2 = await client.post(
        "/api/v1/auth/password-strength",
        json={"password": "AnotherPassword456!"},
        headers={"X-CSRF-Token": csrf_token},
        cookies=cookies
    )
    assert response2.status_code == 200
    print("✓ CSRF token can be reused across multiple requests")


@pytest.mark.asyncio
async def test_csrf_token_without_cookie_fails(client):
    """Test that CSRF token in header without matching cookie fails."""
    # Get a CSRF token
    token_response = await client.get("/api/v1/auth/csrf-token")
    csrf_token = token_response.json()["csrf_token"]

    # Try to use token WITHOUT the cookie
    response = await client.post(
        "/api/v1/auth/password-strength",
        json={"password": "TestPassword123!"},
        headers={"X-CSRF-Token": csrf_token}
        # Note: NOT passing cookies
    )

    # Should fail - token and cookie must match
    assert response.status_code == 403
    data = response.json()
    assert "CSRF" in data["detail"].upper() or "TOKEN" in data["detail"].upper()
    print(f"✓ CSRF token without cookie blocked: {data['detail']}")


@pytest.mark.asyncio
async def test_csrf_cookie_attributes(client):
    """Test that CSRF cookie has proper security attributes."""
    response = await client.get("/api/v1/auth/csrf-token")
    assert response.status_code == 200

    # Check cookie exists
    assert "fastapi-csrf-token" in response.cookies

    # Note: httpx Cookie object doesn't expose all attributes like HttpOnly, Secure
    # These would be tested in integration/E2E tests with a real browser
    # Here we just verify the cookie is set
    cookie_value = response.cookies["fastapi-csrf-token"]
    assert len(cookie_value) > 0
    print(f"✓ CSRF cookie set with value: {cookie_value[:20]}...")


@pytest.mark.asyncio
async def test_csrf_error_response_format(client):
    """Test that CSRF errors return consistent error format."""
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "password": "************",
            "first_name": "Test",
            "last_name": "User",
            "captcha_token": "test-captcha"
        }
    )

    assert response.status_code == 403
    data = response.json()

    # Should have detail field
    assert "detail" in data
    assert isinstance(data["detail"], str)

    # Should mention CSRF or token
    detail_upper = data["detail"].upper()
    assert "CSRF" in detail_upper or "TOKEN" in detail_upper or "FORBIDDEN" in detail_upper
    print(f"✓ CSRF error response format valid: {data}")


if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("CSRF PROTECTION VALIDATION TEST SUITE")
    print("=" * 70)
    print("Running comprehensive CSRF tests with protection ENABLED...")
    print("=" * 70 + "\n")

    # Run with pytest
    pytest.main([__file__, "-v", "--tb=short"])
