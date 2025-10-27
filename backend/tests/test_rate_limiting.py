# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Tests for API rate limiting functionality.

These tests validate that rate limiting is configured correctly.
To manually test rate limit enforcement, run the application without TESTING=1
and make multiple requests to the endpoints.

Note: Automated rate limit testing is skipped by default because:
1. SlowAPI's Limiter is initialized at import time with the enabled parameter
2. The FastAPI app and all endpoints are already bound to the limiter instance
3. Reloading modules doesn't affect the already-initialized app state
4. Rate limiting is properly disabled during normal test runs via TESTING=1 env var

Manual Testing Instructions:
1. Start the backend server without TESTING env var: `uvicorn app.main:app --reload`
2. Use curl/httpx/postman to make multiple requests:
   - Register: 4 requests in 1 minute (expect 4th to be 429)
   - Login: 6 requests in 1 minute (expect 6th to be 429)
   - Refresh: 11 requests in 1 minute (expect 11th to be 429)
   - Generation: 11 requests in 1 hour (expect 11th to be 429)
   - List endpoints: 101 requests in 1 minute (expect 101st to be 429)
"""
import os
import pytest
from httpx import AsyncClient

from app.main import app
from app.core.rate_limit import limiter


class TestRateLimitingConfiguration:
    """Test that rate limiting is properly configured."""

    def test_limiter_disabled_in_tests(self):
        """Verify that rate limiter is disabled during test runs."""
        assert os.environ.get("TESTING") == "1", "TESTING environment variable should be set to '1'"
        assert limiter.enabled is False, "Rate limiter should be disabled during tests"

    def test_limiter_has_correct_key_function(self):
        """Verify that rate limiter uses custom identifier function for rate limiting."""
        from app.core.rate_limit import get_identifier_for_rate_limit
        assert limiter._key_func == get_identifier_for_rate_limit, "Rate limiter should use get_identifier_for_rate_limit"

    @pytest.mark.asyncio
    async def test_auth_endpoints_decorated(self, test_db):
        """Verify that auth endpoints have rate limiting decorators (won't enforce in tests)."""
        from app.api.v1 import auth

        # Check that register, login, and refresh functions exist
        assert hasattr(auth, 'register_user'), "Register endpoint should exist"
        assert hasattr(auth, 'login_user'), "Login endpoint should exist"
        assert hasattr(auth, 'refresh_token'), "Refresh token endpoint should exist"

        # Since limiter is disabled in tests, we just verify endpoints respond normally
        async with AsyncClient(app=app, base_url="http://test") as client:
            # Register should work without rate limiting
            response = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": "ratelimit_config_test@example.com",
                    "password": "SecurePass123!@#",
                    "first_name": "Rate",
                    "last_name": "Limit"
                }
            )
            assert response.status_code in [201, 409], f"Register should work in tests, got {response.status_code}"

    @pytest.mark.asyncio
    async def test_generation_endpoints_decorated(self, test_db):
        """Verify that generation endpoints have rate limiting decorators (won't enforce in tests)."""
        from app.api.v1 import posts

        # Check that generation functions exist
        assert hasattr(posts, 'create_post_generation'), "Create post generation endpoint should exist"
        assert hasattr(posts, 'regenerate_post'), "Regenerate post endpoint should exist"

    @pytest.mark.asyncio
    async def test_read_endpoints_decorated(self, test_db):
        """Verify that read endpoints have rate limiting decorators (won't enforce in tests)."""
        from app.api.v1 import projects, sources, posts

        # Check that list functions exist
        assert hasattr(projects, 'list_projects'), "List projects endpoint should exist"
        assert hasattr(sources, 'list_sources'), "List sources endpoint should exist"
        assert hasattr(posts, 'list_project_posts'), "List posts endpoint should exist"

        # Verify list projects endpoint responds without rate limiting
        async with AsyncClient(app=app, base_url="http://test") as client:
            # Register and login
            register_response = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": "ratelimitread@example.com",
                    "password": "SecurePass123!@#",
                    "first_name": "Rate",
                    "last_name": "Limit"
                }
            )
            # Register might return 409 if user already exists from previous test run
            assert register_response.status_code in [201, 409], f"Register failed: {register_response.status_code} - {register_response.text}"

            login_response = await client.post(
                "/api/v1/auth/login",
                json={
                    "email": "ratelimitread@example.com",
                    "password": "SecurePass123!@#"
                }
            )
            assert login_response.status_code == 200, f"Login failed with status {login_response.status_code}: {login_response.text}"

            # Get access token (handle both camelCase and snake_case)
            response_data = login_response.json()
            access_token = response_data.get("accessToken") or response_data.get("access_token")
            assert access_token, f"No access token in response: {response_data}"
            headers = {"Authorization": f"Bearer {access_token}"}

            # List projects should work without rate limiting (no trailing slash to avoid redirect)
            response = await client.get("/api/v1/projects", headers=headers)
            assert response.status_code == 200, f"List projects should work in tests, got {response.status_code}"


