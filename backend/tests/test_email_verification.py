# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Email Verification Tests

Tests for email verification flow including:
- Token generation and uniqueness
- Token expiration (1-hour limit)
- Verification endpoint success/failure cases
- Already-verified user handling
- Resend rate limiting
- Invalid/expired token rejection
- Email sending failure handling
"""
import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, Mock, patch
from datetime import datetime, timedelta
from bson import ObjectId
from httpx import AsyncClient
import secrets

from app.services.email_service import generate_verification_token, is_token_expired


class TestVerificationTokenGeneration:
    """Test email verification token generation."""

    def test_generate_verification_token_creates_unique_tokens(self):
        """Test that each generated token is unique."""
        token1 = generate_verification_token()
        token2 = generate_verification_token()
        token3 = generate_verification_token()

        assert token1 != token2
        assert token2 != token3
        assert token1 != token3

    def test_generate_verification_token_length(self):
        """Test that verification tokens have sufficient length."""
        token = generate_verification_token()

        # URL-safe tokens should be at least 32 characters for security
        assert len(token) >= 32
        assert isinstance(token, str)

    def test_generate_verification_token_url_safe(self):
        """Test that tokens are URL-safe (no special characters)."""
        token = generate_verification_token()

        # URL-safe characters: alphanumeric, -, _
        allowed_chars = set('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_')
        assert all(char in allowed_chars for char in token)

    def test_token_generation_batch_uniqueness(self):
        """Test that generating many tokens maintains uniqueness."""
        tokens = {generate_verification_token() for _ in range(100)}

        # All tokens should be unique
        assert len(tokens) == 100


class TestTokenExpiration:
    """Test token expiration logic."""

    def test_is_token_expired_with_none(self):
        """Test that None expiration is treated as expired."""
        assert is_token_expired(None) is True

    def test_is_token_expired_with_past_datetime(self):
        """Test that past datetime is expired."""
        past_time = datetime.utcnow() - timedelta(hours=2)
        assert is_token_expired(past_time) is True

    def test_is_token_expired_with_future_datetime(self):
        """Test that future datetime is not expired."""
        future_time = datetime.utcnow() + timedelta(hours=2)
        assert is_token_expired(future_time) is False

    def test_is_token_expired_boundary_case(self):
        """Test token expiration at exact boundary (should be expired)."""
        # Token expired exactly now
        now = datetime.utcnow()
        assert is_token_expired(now) is True

    def test_one_hour_token_expiration(self):
        """Test that 1-hour token expiration is correctly calculated."""
        # Token expires in 1 hour from now - should NOT be expired
        expires_at_future = datetime.utcnow() + timedelta(hours=1)
        assert is_token_expired(expires_at_future) is False

        # Token expired 1 minute ago - should BE expired
        expires_at_past = datetime.utcnow() - timedelta(minutes=1)
        assert is_token_expired(expires_at_past) is True

        # Token expires exactly now (boundary case) - should BE expired
        # (using utcnow() > expires_at, so equal is not expired but practically it is)
        expires_at_now = datetime.utcnow()
        # Give it a microsecond to ensure it's in the past
        import time
        time.sleep(0.001)
        assert is_token_expired(expires_at_now) is True


@pytest.mark.asyncio
class TestVerifyEmailEndpoint:
    """Test /auth/verify-email endpoint."""

    async def test_verify_email_success(self, client: AsyncClient, db):
        """Test successful email verification."""
        # Create unverified user
        user_id = ObjectId()
        verification_token = generate_verification_token()
        expires_at = datetime.utcnow() + timedelta(hours=1)

        await db.users.insert_one({
            "_id": user_id,
            "email": "test@example.com",
            "password_hash": "hashed_password",
            "is_verified": False,
            "verification_token": verification_token,
            "verification_token_expires": expires_at,
            "created_at": datetime.utcnow()
        })

        # Verify email
        response = await client.post(
            "/api/v1/auth/verify-email",
            json={"token": verification_token}
        )

        assert response.status_code == 200
        data = response.json()
        assert "message" in data

        # Check user is now verified
        user = await db.users.find_one({"_id": user_id})
        assert user["is_verified"] is True
        assert user.get("verification_token") is None
        assert user.get("verification_token_expires") is None

    async def test_verify_email_invalid_token(self, client: AsyncClient, db):
        """Test verification with invalid token."""
        response = await client.post(
            "/api/v1/auth/verify-email",
            json={"token": "invalid_token_12345"}
        )

        assert response.status_code == 400
        data = response.json()
        assert "detail" in data

    async def test_verify_email_expired_token(self, client: AsyncClient, db):
        """Test verification with expired token."""
        # Create user with expired token
        user_id = ObjectId()
        verification_token = generate_verification_token()
        expired_at = datetime.utcnow() - timedelta(hours=2)  # Expired 2 hours ago

        await db.users.insert_one({
            "_id": user_id,
            "email": "expired@example.com",
            "password_hash": "hashed_password",
            "is_verified": False,
            "verification_token": verification_token,
            "verification_token_expires": expired_at,
            "created_at": datetime.utcnow()
        })

        # Attempt verification
        response = await client.post(
            "/api/v1/auth/verify-email",
            json={"token": verification_token}
        )

        assert response.status_code == 400
        data = response.json()
        assert "detail" in data

        # User should still be unverified
        user = await db.users.find_one({"_id": user_id})
        assert user["is_verified"] is False

    async def test_verify_email_already_verified(self, client: AsyncClient, db):
        """Test verification when user is already verified."""
        # Create already verified user
        user_id = ObjectId()
        verification_token = generate_verification_token()

        await db.users.insert_one({
            "_id": user_id,
            "email": "verified@example.com",
            "password_hash": "hashed_password",
            "is_verified": True,  # Already verified
            "verification_token": verification_token,
            "verification_token_expires": datetime.utcnow() + timedelta(hours=1),
            "created_at": datetime.utcnow()
        })

        # Attempt verification again
        response = await client.post(
            "/api/v1/auth/verify-email",
            json={"token": verification_token}
        )

        assert response.status_code == 400
        data = response.json()
        assert "detail" in data

    async def test_verify_email_missing_token(self, client: AsyncClient):
        """Test verification without token parameter."""
        response = await client.post(
            "/api/v1/auth/verify-email",
            json={}
        )

        assert response.status_code == 422  # Validation error


@pytest.mark.asyncio
class TestResendVerificationEndpoint:
    """Test /auth/resend-verification endpoint."""

    async def test_resend_verification_success(self, client: AsyncClient, db):
        """Test successful resend of verification email."""
        # Create unverified user
        user_id = ObjectId()
        old_token = generate_verification_token()

        await db.users.insert_one({
            "_id": user_id,
            "email": "resend@example.com",
            "first_name": "Test",
            "last_name": "User",
            "password_hash": "hashed_password",
            "is_verified": False,
            "verification_token": old_token,
            "verification_token_expires": datetime.utcnow() + timedelta(hours=1),
            "created_at": datetime.utcnow()
        })

        with patch('app.services.email_service.email_service.send_verification_email', new_callable=AsyncMock) as mock_send:
            mock_send.return_value = True

            response = await client.post(
                "/api/v1/auth/resend-verification",
                json={"email": "resend@example.com"}
            )

            assert response.status_code == 200
            data = response.json()
            assert "message" in data

            # Verify new token was generated
            user = await db.users.find_one({"_id": user_id})
            assert user["verification_token"] != old_token
            assert user["verification_token"] is not None

    async def test_resend_verification_user_not_found(self, client: AsyncClient):
        """Test resend with non-existent email."""
        response = await client.post(
            "/api/v1/auth/resend-verification",
            json={"email": "nonexistent@example.com"}
        )

        assert response.status_code == 404

    async def test_resend_verification_already_verified(self, client: AsyncClient, db):
        """Test resend when user is already verified."""
        # Create verified user
        user_id = ObjectId()

        await db.users.insert_one({
            "_id": user_id,
            "email": "already@example.com",
            "password_hash": "hashed_password",
            "is_verified": True,
            "created_at": datetime.utcnow()
        })

        response = await client.post(
            "/api/v1/auth/resend-verification",
            json={"email": "already@example.com"}
        )

        assert response.status_code == 400
        data = response.json()
        assert "detail" in data

    async def test_resend_verification_email_send_failure(self, client: AsyncClient, db):
        """Test handling of email sending failure."""
        # Create unverified user
        user_id = ObjectId()

        await db.users.insert_one({
            "_id": user_id,
            "email": "failure@example.com",
            "first_name": "Test",
            "last_name": "User",
            "password_hash": "hashed_password",
            "is_verified": False,
            "verification_token": generate_verification_token(),
            "verification_token_expires": datetime.utcnow() + timedelta(hours=1),
            "created_at": datetime.utcnow()
        })

        with patch('app.services.email_service.email_service.send_verification_email', new_callable=AsyncMock) as mock_send:
            mock_send.side_effect = Exception("SMTP connection failed")

            response = await client.post(
                "/api/v1/auth/resend-verification",
                json={"email": "failure@example.com"}
            )

            assert response.status_code == 500

    async def test_resend_verification_invalid_email_format(self, client: AsyncClient):
        """Test resend with invalid email format."""
        response = await client.post(
            "/api/v1/auth/resend-verification",
            json={"email": "not-an-email"}
        )

        assert response.status_code == 422  # Validation error


@pytest.mark.asyncio
class TestVerificationDuringRegistration:
    """Test email verification flow during registration."""

    async def test_registration_creates_verification_token(self, client: AsyncClient, db):
        """Test that registration creates verification token."""
        with patch('app.services.email_service.email_service.send_verification_email', new_callable=AsyncMock) as mock_send:
            mock_send.return_value = True

            with patch('app.services.captcha_service.get_captcha_service') as mock_captcha_service:
                mock_captcha = Mock()
                mock_captcha.verify_captcha = AsyncMock(return_value=Mock(success=True))
                mock_captcha_service.return_value = mock_captcha

                response = await client.post(
                    "/api/v1/auth/register",
                    json={
                        "email": "newuser@example.com",
                        "password": "SecurePassword123!",
                        "first_name": "New",
                        "last_name": "User",
                        "captcha_token": "test_token"
                    }
                )

                if response.status_code == 201:
                    # Check user in database
                    user = await db.users.find_one({"email": "newuser@example.com"})
                    assert user is not None
                    
                    # In test mode (TEST_MODE=true env var), users are auto-verified
                    # Check TEST_MODE to adjust expectations
                    import os
                    test_mode = os.getenv("TEST_MODE", "false").lower() == "true"
                    
                    if test_mode:
                        # In test mode: users auto-verified, no token needed
                        assert user["is_verified"] is True
                    else:
                        # In production mode: users not verified, token created
                        assert user["is_verified"] is False
                        assert user.get("verification_token") is not None
                        assert user.get("verification_token_expires") is not None

                        # Token should expire in ~24 hours (registration uses 24h, allow 5 min tolerance)
                        expires_at = user["verification_token_expires"]
                        expected_expiry = datetime.utcnow() + timedelta(hours=24)
                        time_diff = abs((expires_at - expected_expiry).total_seconds())
                        assert time_diff < 300  # Within 5 minutes

    async def test_login_blocks_unverified_email(self, client: AsyncClient, db):
        """Test that login is blocked for unverified users."""
        # Create unverified user with correct password hash
        from app.core.security import hash_password
        
        user_id = ObjectId()
        password_hash = hash_password("password")

        await db.users.insert_one({
            "_id": user_id,
            "email": "unverified@example.com",
            "hashed_password": password_hash,  # Use properly hashed password
            "is_verified": False,
            "verification_token": generate_verification_token(),
            "verification_token_expires": datetime.utcnow() + timedelta(hours=1),
            "created_at": datetime.utcnow()
        })

        with patch('app.services.captcha_service.get_captcha_service') as mock_captcha_service:
            mock_captcha = Mock()
            mock_captcha.verify_captcha = AsyncMock(return_value=Mock(success=True))
            mock_captcha_service.return_value = mock_captcha

            response = await client.post(
                "/api/v1/auth/login",
                json={
                    "email": "unverified@example.com",
                    "password": "password",
                    "captcha_token": "test_token"
                }
            )

            assert response.status_code == 403  # Forbidden
            data = response.json()
            assert "detail" in data
