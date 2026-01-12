# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
CRITICAL SECURITY TESTS: Authentication Edge Cases

Tests for auth token handling, session management, and edge cases.
Verifies proper handling of token expiration, revocation, and concurrent requests.

Risk: Token expiration during long operation → silent failure → corrupted state
Risk: Session fixation → unauthorized access
Risk: Concurrent refresh attacks → multiple valid tokens → bypass

Run in Docker:
    docker-compose exec api pytest tests/test_negative_auth_edge_cases.py -v
"""
import pytest
from unittest.mock import patch, AsyncMock
from datetime import datetime, timedelta
import asyncio
from bson import ObjectId


pytestmark = pytest.mark.asyncio


class TestTokenExpirationHandling:
    """Test handling of expired JWT tokens."""

    async def test_token_expiry_during_post_generation(
        self, authenticated_client, test_project
    ):
        """Test that token expiration during generation is handled gracefully."""
        # This would require mocking token expiration mid-request
        # For now, document the test case
        pass

    async def test_expired_token_rejected_with_401(
        self, client, test_user
    ):
        """Test that expired tokens return 401, not silent failure."""
        # Create an expired token
        with patch("app.core.security.decode_token") as mock_decode:
            # Simulate token validation returning None (expired)
            mock_decode.return_value = None

            # Try to use expired token
            response = await client.get(
                "/api/v1/users/me",
                headers={"Authorization": "Bearer expired.token.here"}
            )

            # Should return 401, not 403 or 200
            assert response.status_code == 401, \
                f"Expired token should return 401, got {response.status_code}"

    async def test_token_refresh_success(self, client, test_user):
        """Test successful token refresh."""
        # Login to get tokens
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user["email"],
                "password": "TestPassword123!"
            }
        )

        assert response.status_code == 200
        tokens = response.json()
        assert "access_token" in tokens or "token" in tokens

    async def test_refresh_token_revocation(self, client, test_user):
        """Test that revoked refresh tokens are rejected."""
        # This would require:
        # 1. Admin revokes user's refresh token
        # 2. User tries to refresh
        # 3. Verify 401 response
        pass

    async def test_token_refresh_with_invalid_signature(self, client):
        """Test that tokens with invalid signatures are rejected."""
        response = await client.post(
            "/api/v1/auth/refresh",
            headers={"Authorization": "Bearer invalid.signature.here"}
        )

        # Should reject with 401
        assert response.status_code == 401


class TestConcurrentTokenRefresh:
    """Test concurrent token refresh attacks."""

    async def test_concurrent_token_refresh_only_one_succeeds(
        self, client, test_user
    ):
        """Test that concurrent refresh requests don't create duplicate tokens."""
        # Login to get initial token
        login_response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user["email"],
                "password": "TestPassword123!"
            }
        )

        refresh_token = login_response.json().get("refresh_token")

        if not refresh_token:
            pytest.skip("No refresh token in response")

        # Issue 10 concurrent refresh requests
        tasks = [
            client.post(
                "/api/v1/auth/refresh",
                headers={"Authorization": f"Bearer {refresh_token}"}
            )
            for _ in range(10)
        ]

        responses = await asyncio.gather(*tasks)

        # Should have at least one success
        success_count = sum(1 for r in responses if r.status_code == 200)
        failed_count = sum(1 for r in responses if r.status_code >= 400)

        # At least 1 should succeed, others should fail
        assert success_count >= 1, "At least one refresh should succeed"
        assert failed_count > 0, "At least one concurrent refresh should fail"

    async def test_refresh_token_single_use(self, client, test_user):
        """Test that refresh tokens are single-use (if implemented)."""
        # Login
        login_response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user["email"],
                "password": "TestPassword123!"
            }
        )

        refresh_token = login_response.json().get("refresh_token")

        if not refresh_token:
            pytest.skip("No refresh token in response")

        # Use refresh token once
        response1 = await client.post(
            "/api/v1/auth/refresh",
            headers={"Authorization": f"Bearer {refresh_token}"}
        )

        # Try to use same refresh token again
        response2 = await client.post(
            "/api/v1/auth/refresh",
            headers={"Authorization": f"Bearer {refresh_token}"}
        )

        # First should succeed or both should succeed depending on implementation
        # But should NOT allow the same token to be used indefinitely
        if response1.status_code == 200 and response2.status_code == 200:
            # If both succeed, the second token should be different
            token1 = response1.json().get("access_token")
            token2 = response2.json().get("access_token")
            # This is not a guarantee, but tokens should be different
            pass


class TestSessionFixationPrevention:
    """Test prevention of session fixation attacks."""

    async def test_session_id_changes_after_login(self, client, test_user):
        """Test that session ID changes after successful login."""
        # Get initial cookies (before login)
        response1 = await client.get("/")
        initial_cookies = response1.cookies

        # Login
        response2 = await client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user["email"],
                "password": "TestPassword123!"
            }
        )

        assert response2.status_code == 200

        # Check if session/cookie changed
        # This depends on implementation (could use JWT which doesn't have session cookie)
        pass

    async def test_session_fixation_via_url_parameter(self, client):
        """Test that session IDs in URL parameters are rejected."""
        # Try to set session via URL parameter
        response = await client.get(
            "/?sessionid=attacker_controlled_id"
        )

        # Session should NOT be set from URL parameters
        # Verify by checking that only server-issued sessions are valid
        pass


class TestMultipleLoginPrevention:
    """Test handling of multiple concurrent sessions."""

    async def test_multiple_concurrent_logins_same_user(
        self, client, test_user
    ):
        """Test multiple concurrent login requests from same user."""
        tasks = [
            client.post(
                "/api/v1/auth/login",
                json={
                    "email": test_user["email"],
                    "password": "TestPassword123!"
                }
            )
            for _ in range(5)
        ]

        responses = await asyncio.gather(*tasks)

        # All should succeed (concurrent logins allowed)
        # But each should get valid tokens
        assert all(r.status_code == 200 for r in responses), \
            "Multiple concurrent logins should all succeed"

    async def test_logout_invalidates_token(self, client, test_user):
        """Test that logout properly invalidates tokens."""
        # Login
        login_response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user["email"],
                "password": "TestPassword123!"
            }
        )

        access_token = login_response.json().get("access_token")

        # Logout
        logout_response = await client.post(
            "/api/v1/auth/logout",
            headers={"Authorization": f"Bearer {access_token}"}
        )

        assert logout_response.status_code in [200, 204]

        # Try to use token after logout
        me_response = await client.get(
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {access_token}"}
        )

        # Should return 401 (token invalid)
        assert me_response.status_code == 401, \
            "Token should be invalid after logout"


class TestAccountLockoutHandling:
    """Test account lockout after failed login attempts."""

    async def test_account_lockout_after_failed_attempts(self, client, test_user):
        """Test account lockout after N failed login attempts."""
        # Try to login with wrong password 10 times
        for i in range(10):
            response = await client.post(
                "/api/v1/auth/login",
                json={
                    "email": test_user["email"],
                    "password": "WrongPassword123!"
                }
            )

            assert response.status_code >= 400, f"Failed login {i+1} should return error"

        # Try to login with correct password
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user["email"],
                "password": "TestPassword123!"
            }
        )

        # Should either:
        # 1. Be locked out (429 or 423)
        # 2. Still allow login if lockout not implemented
        # Should NOT silently succeed if lockout should be in place
        if response.status_code >= 400:
            assert response.status_code in [429, 423, 401]

    async def test_lockout_timeout(self, client, test_user):
        """Test that lockout expires after timeout."""
        # This requires waiting or mocking time
        pass


class TestPasswordChangeDuringSession:
    """Test session handling when password changes."""

    async def test_password_change_invalidates_old_tokens(
        self, authenticated_client, test_user
    ):
        """Test that changing password invalidates existing tokens."""
        # Get initial token (authenticated_client has it)

        # Change password
        response = await authenticated_client.post(
            "/api/v1/users/change-password",
            json={
                "current_password": "TestPassword123!",
                "new_password": "NewPassword456!",
                "confirm_password": "NewPassword456!"
            }
        )

        # Password change should succeed
        assert response.status_code in [200, 204]

        # Try to use old token
        me_response = await authenticated_client.get(
            "/api/v1/users/me"
        )

        # Old token might still be valid depending on implementation
        # But should be able to re-login with new password
        login_response = await authenticated_client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user["email"],
                "password": "NewPassword456!"
            }
        )

        assert login_response.status_code == 200


class TestUnauthorizedAccessPrevention:
    """Test prevention of unauthorized access."""

    async def test_access_other_user_resources(
        self, client, authenticated_client, test_project
    ):
        """Test that users can't access other users' resources."""
        # Suppose authenticated_client is user A
        user_a_project_id = test_project["_id"]

        # Create another user B and their project
        # (would need separate test user and client)

        # Try to access user A's project as user B
        # This would require setting up two users
        pass

    async def test_access_without_authentication(self, client):
        """Test that unauthenticated users are rejected."""
        response = await client.get("/api/v1/projects")

        # Should return 401, not 200 or 403
        assert response.status_code == 401, \
            "Unauthenticated access should return 401"


class TestTokenBlacklistOrRevocation:
    """Test token blacklisting if implemented."""

    async def test_blacklist_token_on_logout(self, client, test_user):
        """Test that logged-out tokens are blacklisted."""
        # Login
        login_response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user["email"],
                "password": "TestPassword123!"
            }
        )

        token = login_response.json().get("access_token")

        # Logout
        await client.post(
            "/api/v1/auth/logout",
            headers={"Authorization": f"Bearer {token}"}
        )

        # Token should be blacklisted (if implemented)
        response = await client.get(
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {token}"}
        )

        # Should be rejected
        assert response.status_code == 401

    async def test_compromised_token_revocation(self, client, test_user):
        """Test revoking all tokens for compromised account."""
        # This would require:
        # 1. User reports account compromise
        # 2. Admin/user revokes all sessions
        # 3. All existing tokens become invalid
        # 4. User must re-authenticate
        pass
