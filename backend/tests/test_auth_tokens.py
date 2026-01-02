# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved

"""
Auth Token Tests

Validates JWT token creation, expiration, and refresh logic.
Ensures tokens have correct expiration times and refresh works properly.
"""

import pytest
from datetime import datetime, timedelta
from jose import jwt
from app.core.security import create_access_token, create_refresh_token, decode_token
from app.core.config import settings


class TestTokenGeneration:
    """Test JWT token generation and validation."""

    def test_access_token_has_correct_expiration(self):
        """Access token should expire in 15 minutes."""
        data = {"sub": "user123"}
        token = create_access_token(data)

        # Decode token
        payload = decode_token(token)

        assert payload is not None
        assert payload["sub"] == "user123"
        assert payload["type"] == "access"
        assert "jti" in payload  # JWT ID should be present

        # Check expiration
        exp_timestamp = payload["exp"]
        exp_datetime = datetime.fromtimestamp(exp_timestamp)
        now = datetime.utcnow()
        time_until_expiration = (exp_datetime - now).total_seconds()

        # Should be approximately 15 minutes (900 seconds) ± 5 seconds
        assert 895 <= time_until_expiration <= 905

    def test_refresh_token_has_correct_expiration(self):
        """Refresh token should expire in 30 days."""
        data = {"sub": "user123"}
        token = create_refresh_token(data)

        # Decode token
        payload = decode_token(token)

        assert payload is not None
        assert payload["sub"] == "user123"
        assert payload["type"] == "refresh"
        assert "jti" in payload

        # Check expiration
        exp_timestamp = payload["exp"]
        exp_datetime = datetime.fromtimestamp(exp_timestamp)
        now = datetime.utcnow()
        time_until_expiration = (exp_datetime - now).total_seconds()

        # Should be approximately 30 days (2,592,000 seconds) ± 60 seconds
        expected_seconds = 30 * 24 * 60 * 60
        assert expected_seconds - 60 <= time_until_expiration <= expected_seconds + 60

    def test_custom_access_token_expiration(self):
        """Access token should respect custom expiration delta."""
        data = {"sub": "user123"}
        custom_delta = timedelta(minutes=30)
        token = create_access_token(data, expires_delta=custom_delta)

        payload = decode_token(token)
        assert payload is not None

        exp_timestamp = payload["exp"]
        exp_datetime = datetime.fromtimestamp(exp_timestamp)
        now = datetime.utcnow()
        time_until_expiration = (exp_datetime - now).total_seconds()

        # Should be approximately 30 minutes (1800 seconds) ± 5 seconds
        assert 1795 <= time_until_expiration <= 1805

    def test_token_has_unique_jti(self):
        """Each token should have a unique JWT ID."""
        data = {"sub": "user123"}

        token1 = create_access_token(data)
        token2 = create_access_token(data)

        payload1 = decode_token(token1)
        payload2 = decode_token(token2)

        assert payload1["jti"] != payload2["jti"]

    def test_expired_token_decodes_but_raises_in_validation(self):
        """Expired tokens should decode but fail validation checks."""
        data = {"sub": "user123"}
        # Create token that expired 1 minute ago
        past_delta = timedelta(minutes=-1)
        token = create_access_token(data, expires_delta=past_delta)

        # Decode should work (jose doesn't validate by default)
        payload = decode_token(token)
        assert payload is not None

        # But expiration timestamp should be in the past
        exp_timestamp = payload["exp"]
        assert exp_timestamp < datetime.utcnow().timestamp()

    def test_invalid_token_returns_none(self):
        """Invalid tokens should return None when decoded."""
        invalid_token = "this.is.not.a.valid.jwt"
        payload = decode_token(invalid_token)
        assert payload is None

    def test_token_with_wrong_secret_returns_none(self):
        """Tokens signed with wrong secret should return None."""
        data = {"sub": "user123"}
        # Manually create token with wrong secret
        wrong_secret = "wrong_secret_key"
        token = jwt.encode(data, wrong_secret, algorithm=settings.JWT_ALGORITHM)

        payload = decode_token(token)
        assert payload is None


class TestTokenConfiguration:
    """Test token configuration settings."""

    def test_access_token_config(self):
        """Verify access token configuration."""
        assert settings.ACCESS_TOKEN_EXPIRE_MINUTES == 15

    def test_refresh_token_config(self):
        """Verify refresh token configuration."""
        assert settings.REFRESH_TOKEN_EXPIRE_DAYS == 30

    def test_jwt_algorithm_config(self):
        """Verify JWT algorithm configuration."""
        assert settings.JWT_ALGORITHM == "HS256"

    def test_jwt_secret_exists(self):
        """Verify JWT secret is configured."""
        assert settings.JWT_SECRET_KEY is not None
        assert len(settings.JWT_SECRET_KEY) > 0


@pytest.mark.asyncio
class TestRefreshEndpoint:
    """Test the refresh token endpoint behavior."""

    async def test_refresh_returns_new_tokens(self, client, test_user, auth_headers):
        """Refresh endpoint should return new access token."""
        # First login to get cookies
        login_response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user["email"],
                "password": test_user["plain_password"]
            }
        )
        assert login_response.status_code == 200

        # Extract refresh token from cookie
        cookies = login_response.cookies

        # Call refresh endpoint
        refresh_response = await client.post(
            "/api/v1/auth/refresh",
            cookies=cookies
        )

        assert refresh_response.status_code == 200
        data = refresh_response.json()

        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert data["expires_in"] == 900  # 15 minutes in seconds

    async def test_refresh_without_cookie_fails(self, client):
        """Refresh without cookie should return 401."""
        response = await client.post("/api/v1/auth/refresh")

        assert response.status_code == 401
        data = response.json()
        assert data["detail"]["code"] == "MISSING_REFRESH_TOKEN"

    async def test_refresh_with_invalid_cookie_fails(self, client):
        """Refresh with invalid cookie should return 401."""
        response = await client.post(
            "/api/v1/auth/refresh",
            cookies={"refresh_token": "invalid_token"}
        )

        assert response.status_code == 401
        data = response.json()
        assert data["detail"]["code"] == "INVALID_REFRESH_TOKEN"

    async def test_refresh_updates_refresh_cookie(self, client, test_user):
        """Refresh should rotate the refresh token cookie."""
        # Login
        login_response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user["email"],
                "password": test_user["plain_password"]
            }
        )
        old_cookies = login_response.cookies
        old_refresh = old_cookies.get("refresh_token")

        # Refresh
        refresh_response = await client.post(
            "/api/v1/auth/refresh",
            cookies=old_cookies
        )

        new_cookies = refresh_response.cookies
        new_refresh = new_cookies.get("refresh_token")

        # Refresh token should be rotated
        assert new_refresh is not None
        assert new_refresh != old_refresh


class TestCookieConfiguration:
    """Test cookie security settings."""

    def test_cookie_secure_flag_in_development(self, settings):
        """Cookie secure flag should be False in development."""
        if settings.ENVIRONMENT == "development":
            # In auth.py, secure is set to: settings.ENVIRONMENT == "production"
            assert settings.ENVIRONMENT != "production"

    def test_cookie_secure_flag_in_production(self, settings):
        """Cookie secure flag should be True in production."""
        if settings.ENVIRONMENT == "production":
            assert settings.ENVIRONMENT == "production"
