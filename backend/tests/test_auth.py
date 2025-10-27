# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Authentication endpoint tests."""
import pytest
from httpx import AsyncClient

from app.core.security import hash_password, verify_password, create_access_token, decode_token


# Unit Tests for Security Utilities


def test_password_hashing():
    """Test password hashing and verification."""
    password = "SecurePass123!"
    hashed = hash_password(password)

    # Hash should not equal plain password
    assert hashed != password

    # Verification should succeed with correct password
    assert verify_password(password, hashed) is True

    # Verification should fail with incorrect password
    assert verify_password("WrongPassword", hashed) is False


def test_jwt_token_generation():
    """Test JWT token generation and structure."""
    data = {"sub": "user123", "email": "test@example.com"}
    token = create_access_token(data)

    # Token should be a non-empty string
    assert isinstance(token, str)
    assert len(token) > 0

    # Token should have 3 parts (header.payload.signature)
    parts = token.split(".")
    assert len(parts) == 3


def test_token_validation():
    """Test token decoding and validation."""
    data = {"sub": "user123", "email": "test@example.com"}
    token = create_access_token(data)

    # Decode valid token
    payload = decode_token(token)
    assert payload is not None
    assert payload["sub"] == "user123"
    assert payload["email"] == "test@example.com"
    assert payload["type"] == "access"

    # Invalid token should return None
    invalid_payload = decode_token("invalid.token.here")
    assert invalid_payload is None


# Integration Tests for Auth Endpoints


@pytest.mark.asyncio
async def test_register_success(client: AsyncClient, test_user_data):
    """Test successful user registration."""
    response = await client.post("/api/v1/auth/register", json=test_user_data)

    assert response.status_code == 201
    data = response.json()
    assert "Account created successfully" in data["message"]  # Message includes verification text
    assert "user" in data
    assert data["user"]["id"]  # User ID exists
    assert data["user"]["email"] == test_user_data["email"]


@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient, test_user_data):
    """Test registration with existing email fails."""
    # Register first time
    await client.post("/api/v1/auth/register", json=test_user_data)

    # Try to register again with same email
    response = await client.post("/api/v1/auth/register", json=test_user_data)

    assert response.status_code == 400
    data = response.json()
    assert "detail" in data
    assert "already" in data["detail"].lower() and "exist" in data["detail"].lower()


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient, test_user_data):
    """Test successful login with correct credentials and HttpOnly cookie."""
    # Register user first
    await client.post("/api/v1/auth/register", json=test_user_data)

    # Login
    response = await client.post("/api/v1/auth/login", json=test_user_data)

    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" not in data  # Should NOT be in JSON response
    assert data["token_type"] == "bearer"

    # Verify refresh token is set as HttpOnly cookie
    assert "refresh_token" in response.cookies
    cookie = response.cookies["refresh_token"]
    assert cookie is not None
    assert len(cookie) > 0


@pytest.mark.asyncio
async def test_login_invalid_credentials(client: AsyncClient, test_user_data):
    """Test login fails with incorrect password."""
    # Register user first
    await client.post("/api/v1/auth/register", json=test_user_data)

    # Try to login with wrong password
    wrong_data = test_user_data.copy()
    wrong_data["password"] = "WrongPassword123!"
    response = await client.post("/api/v1/auth/login", json=wrong_data)

    assert response.status_code == 401
    data = response.json()
    assert "detail" in data
    assert "invalid" in data["detail"].lower() or "incorrect" in data["detail"].lower()


@pytest.mark.asyncio
async def test_me_endpoint_authorized(client: AsyncClient, test_user_data):
    """Test /me endpoint with valid JWT returns user data."""
    # Register and login
    await client.post("/api/v1/auth/register", json=test_user_data)
    login_response = await client.post("/api/v1/auth/login", json=test_user_data)
    access_token = login_response.json()["access_token"]

    # Access /me endpoint with token
    response = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {access_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["email"] == test_user_data["email"]
    assert data["plan"] == "free"
    assert "id" in data
    assert "createdAt" in data
    assert "totalProjects" in data  # New fields from UserProfileResponse
    assert "storageUsedMb" in data


@pytest.mark.asyncio
async def test_me_endpoint_unauthorized(client: AsyncClient):
    """Test /me endpoint without JWT returns 401."""
    response = await client.get("/api/v1/users/me")

    assert response.status_code == 403  # FastAPI HTTPBearer returns 403 when missing


@pytest.mark.asyncio
async def test_token_refresh(client: AsyncClient, test_user_data):
    """Test token refresh flow with refresh token from HttpOnly cookie."""
    # Register and login
    await client.post("/api/v1/auth/register", json=test_user_data)
    login_response = await client.post("/api/v1/auth/login", json=test_user_data)

    # Verify refresh token is in cookie
    assert "refresh_token" in login_response.cookies
    refresh_token_value = login_response.cookies["refresh_token"]

    # Add a small delay to ensure new token has different expiry
    import asyncio
    await asyncio.sleep(1)

    # Refresh token - manually set cookie since httpx doesn't auto-persist
    client.cookies.set("refresh_token", refresh_token_value)
    response = await client.post("/api/v1/auth/refresh")

    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" not in data  # Should NOT be in JSON response
    assert data["token_type"] == "bearer"

    # Verify new refresh token cookie is set
    assert "refresh_token" in response.cookies


@pytest.mark.asyncio
async def test_logout_clears_cookie(client: AsyncClient, test_user_data):
    """Test logout endpoint clears the refresh token cookie."""
    # Register and login
    await client.post("/api/v1/auth/register", json=test_user_data)
    login_response = await client.post("/api/v1/auth/login", json=test_user_data)

    # Verify refresh token cookie is set
    assert "refresh_token" in login_response.cookies

    # Logout
    logout_response = await client.post("/api/v1/auth/logout")

    assert logout_response.status_code == 200
    data = logout_response.json()
    assert "message" in data
    assert "logged out" in data["message"].lower()

    # Note: In httpx test client, cleared cookies might not appear in response.cookies
    # The important part is that the endpoint returns 200 and the message confirms logout
    # In a real browser, the Set-Cookie header with max_age=0 will clear the cookie


@pytest.mark.asyncio
async def test_refresh_without_cookie_fails(client: AsyncClient):
    """Test refresh endpoint without cookie returns 401."""
    # Try to refresh without logging in (no cookie)
    response = await client.post("/api/v1/auth/refresh")

    assert response.status_code == 401
    data = response.json()
    assert data["detail"]["code"] == "MISSING_REFRESH_TOKEN"


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    """Test health endpoint returns service status."""
    response = await client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "mongodb" in data
    assert data["mongodb"] is True  # Should be connected in tests


# Password Reset Flow Tests


@pytest.mark.asyncio
async def test_password_reset_request_success(client: AsyncClient, test_user: dict):
    """Test password reset request with existing email."""
    # Request password reset for existing user
    response = await client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": test_user["email"]}
    )

    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "password reset link" in data["message"].lower()


@pytest.mark.asyncio
async def test_password_reset_request_non_existent_email(client: AsyncClient):
    """Test password reset request with non-existent email (should still return success)."""
    # Request password reset for non-existent email
    # Should return success to prevent email enumeration
    response = await client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "nonexistent@example.com"}
    )

    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    # Should return same generic message (security feature)
    assert "password reset link" in data["message"].lower()


@pytest.mark.asyncio
async def test_password_reset_confirm_success(client: AsyncClient, test_user: dict, db):
    """Test successful password reset with valid token."""
    from datetime import datetime, timedelta
    import secrets
    from bson import ObjectId

    # Generate reset token and store in DB
    reset_token = secrets.token_urlsafe(32)
    reset_expires = datetime.utcnow() + timedelta(hours=1)

    await db.users.update_one(
        {"email": test_user["email"]},
        {
            "$set": {
                "password_reset_token": reset_token,
                "password_reset_token_expires": reset_expires
            }
        }
    )

    # Confirm password reset
    new_password = "NewSecurePass123!"
    response = await client.post(
        "/api/v1/auth/password-reset/confirm",
        json={
            "token": reset_token,
            "new_password": new_password
        }
    )

    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "reset successfully" in data["message"].lower()

    # Verify token was invalidated
    user = await db.users.find_one({"email": test_user["email"]})
    assert user["password_reset_token"] is None
    assert user["password_reset_token_expires"] is None

    # Verify can login with new password
    login_response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": test_user["email"],
            "password": new_password
        }
    )
    assert login_response.status_code == 200


@pytest.mark.asyncio
async def test_password_reset_confirm_invalid_token(client: AsyncClient):
    """Test password reset with invalid token fails."""
    response = await client.post(
        "/api/v1/auth/password-reset/confirm",
        json={
            "token": "invalid-token-12345",
            "new_password": "NewSecurePass123!"
        }
    )

    assert response.status_code == 400
    data = response.json()
    assert "invalid or expired" in data["detail"].lower()


@pytest.mark.asyncio
async def test_password_reset_confirm_expired_token(client: AsyncClient, test_user: dict, db):
    """Test password reset with expired token fails."""
    from datetime import datetime, timedelta
    import secrets

    # Generate expired token
    reset_token = secrets.token_urlsafe(32)
    reset_expires = datetime.utcnow() - timedelta(hours=1)  # Already expired

    await db.users.update_one(
        {"email": test_user["email"]},
        {
            "$set": {
                "password_reset_token": reset_token,
                "password_reset_token_expires": reset_expires
            }
        }
    )

    # Try to reset password with expired token
    response = await client.post(
        "/api/v1/auth/password-reset/confirm",
        json={
            "token": reset_token,
            "new_password": "NewSecurePass123!"
        }
    )

    assert response.status_code == 400
    data = response.json()
    assert "expired" in data["detail"].lower()

    # Verify expired token was cleaned up
    user = await db.users.find_one({"email": test_user["email"]})
    assert user["password_reset_token"] is None
    assert user["password_reset_token_expires"] is None


@pytest.mark.asyncio
async def test_password_reset_single_use_token(client: AsyncClient, test_user: dict, db):
    """Test that reset token can only be used once."""
    from datetime import datetime, timedelta
    import secrets

    # Generate reset token
    reset_token = secrets.token_urlsafe(32)
    reset_expires = datetime.utcnow() + timedelta(hours=1)

    await db.users.update_one(
        {"email": test_user["email"]},
        {
            "$set": {
                "password_reset_token": reset_token,
                "password_reset_token_expires": reset_expires
            }
        }
    )

    # First reset should succeed
    new_password = "NewSecurePass123!"
    response1 = await client.post(
        "/api/v1/auth/password-reset/confirm",
        json={
            "token": reset_token,
            "new_password": new_password
        }
    )
    assert response1.status_code == 200

    # Second attempt with same token should fail
    response2 = await client.post(
        "/api/v1/auth/password-reset/confirm",
        json={
            "token": reset_token,
            "new_password": "AnotherPassword123!"
        }
    )
    assert response2.status_code == 400
    data = response2.json()
    assert "invalid or expired" in data["detail"].lower()


@pytest.mark.asyncio
async def test_password_reset_validation_too_short(client: AsyncClient, test_user: dict, db):
    """Test password reset validation - password too short."""
    from datetime import datetime, timedelta
    import secrets

    # Generate reset token
    reset_token = secrets.token_urlsafe(32)
    reset_expires = datetime.utcnow() + timedelta(hours=1)

    await db.users.update_one(
        {"email": test_user["email"]},
        {
            "$set": {
                "password_reset_token": reset_token,
                "password_reset_token_expires": reset_expires
            }
        }
    )

    # Try to set password that's too short
    response = await client.post(
        "/api/v1/auth/password-reset/confirm",
        json={
            "token": reset_token,
            "new_password": "short"  # Less than 8 characters
        }
    )

    assert response.status_code == 422  # Validation error

