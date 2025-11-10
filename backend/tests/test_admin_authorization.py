# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Tests for admin role authorization."""
import pytest
from unittest.mock import AsyncMock, patch
from bson import ObjectId
from fastapi import HTTPException

from app.api.deps import get_current_user, get_admin_user
from app.models.user import UserRole


@pytest.mark.asyncio
class TestGetCurrentUser:
    """Test suite for get_current_user dependency."""

    async def test_valid_token_returns_user(self, mock_jwt_token, mock_user_doc):
        """Test that valid token returns user document."""
        from fastapi.security import HTTPAuthorizationCredentials

        credentials = HTTPAuthorizationCredentials(
            scheme="Bearer",
            credentials="valid_access_token"
        )

        with patch("app.api.deps.decode_token", return_value={
            "sub": str(mock_user_doc["_id"]),
            "type": "access"
        }):
            with patch("app.api.deps.get_database") as mock_db:
                mock_db().users.find_one = AsyncMock(return_value=mock_user_doc)

                user = await get_current_user(credentials)

                assert user["_id"] == mock_user_doc["_id"]
                assert user["email"] == mock_user_doc["email"]

    async def test_invalid_token_raises_401(self):
        """Test that invalid token raises 401."""
        from fastapi.security import HTTPAuthorizationCredentials

        credentials = HTTPAuthorizationCredentials(
            scheme="Bearer",
            credentials="invalid_token"
        )

        with patch("app.api.deps.decode_token", return_value=None):
            with pytest.raises(HTTPException) as exc_info:
                await get_current_user(credentials)

            assert exc_info.value.status_code == 401
            assert "Invalid or expired token" in str(exc_info.value.detail)

    async def test_token_without_user_id_raises_401(self):
        """Test that token without sub claim raises 401."""
        from fastapi.security import HTTPAuthorizationCredentials

        credentials = HTTPAuthorizationCredentials(
            scheme="Bearer",
            credentials="token_without_sub"
        )

        with patch("app.api.deps.decode_token", return_value={"type": "access"}):
            with pytest.raises(HTTPException) as exc_info:
                await get_current_user(credentials)

            assert exc_info.value.status_code == 401

    async def test_nonexistent_user_raises_401(self, mock_jwt_token):
        """Test that token for nonexistent user raises 401."""
        from fastapi.security import HTTPAuthorizationCredentials

        credentials = HTTPAuthorizationCredentials(
            scheme="Bearer",
            credentials="token_for_deleted_user"
        )

        with patch("app.api.deps.decode_token", return_value={
            "sub": str(ObjectId()),
            "type": "access"
        }):
            with patch("app.api.deps.get_database") as mock_db:
                mock_db().users.find_one = AsyncMock(return_value=None)

                with pytest.raises(HTTPException) as exc_info:
                    await get_current_user(credentials)

                assert exc_info.value.status_code == 401
                assert "User not found" in str(exc_info.value.detail)


@pytest.mark.asyncio
class TestGetAdminUser:
    """Test suite for get_admin_user dependency."""

    async def test_admin_user_granted_access(self, mock_admin_user):
        """Test that user with admin role is granted access."""
        user = await get_admin_user(mock_admin_user)

        assert user["_id"] == mock_admin_user["_id"]
        assert user["role"] == UserRole.ADMIN.value

    async def test_regular_user_denied_access(self, mock_user_doc):
        """Test that user with USER role is denied access."""
        with pytest.raises(HTTPException) as exc_info:
            await get_admin_user(mock_user_doc)

        assert exc_info.value.status_code == 403
        assert "Admin access required" in str(exc_info.value.detail)

    async def test_moderator_user_denied_access(self, mock_moderator_user):
        """Test that user with MODERATOR role is denied access."""
        with pytest.raises(HTTPException) as exc_info:
            await get_admin_user(mock_moderator_user)

        assert exc_info.value.status_code == 403
        assert "Admin access required" in str(exc_info.value.detail)

    async def test_user_without_role_field_denied_access(self):
        """Test that user document without role field is denied access."""
        user_without_role = {
            "_id": ObjectId(),
            "email": "user@example.com"
        }

        with pytest.raises(HTTPException) as exc_info:
            await get_admin_user(user_without_role)

        assert exc_info.value.status_code == 403


# Fixtures
@pytest.fixture
def mock_jwt_token():
    """Mock JWT token payload."""
    return {
        "sub": str(ObjectId()),
        "type": "access",
        "email": "test@example.com"
    }


@pytest.fixture
def mock_user_doc():
    """Mock regular user document."""
    return {
        "_id": ObjectId(),
        "email": "user@example.com",
        "role": UserRole.USER.value,
        "is_verified": True,
        "plan": "free"
    }


@pytest.fixture
def mock_admin_user():
    """Mock admin user document."""
    return {
        "_id": ObjectId(),
        "email": "admin@example.com",
        "role": UserRole.ADMIN.value,
        "is_verified": True,
        "plan": "pro"
    }


@pytest.fixture
def mock_moderator_user():
    """Mock moderator user document."""
    return {
        "_id": ObjectId(),
        "email": "moderator@example.com",
        "role": UserRole.MODERATOR.value,
        "is_verified": True,
        "plan": "starter"
    }
