# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Tests for role-based access control (RBAC) system.

Tests the admin/moderator role authentication dependencies
and access control mechanisms.
"""
import pytest
from fastapi import HTTPException
from unittest.mock import MagicMock, AsyncMock
from bson import ObjectId

from app.core.dependencies import (
    get_current_user,
    require_admin,
    require_moderator,
    require_role
)
from app.models.user import User, UserRole, UserInDB


class TestRoleBasedAccessControl:
    """Test suite for RBAC dependencies."""

    @pytest.fixture
    def user_doc(self):
        """Create a regular user document."""
        return {
            "_id": ObjectId(),
            "email": "user@example.com",
            "first_name": "John",
            "last_name": "Doe",
            "plan": "free",
            "role": UserRole.USER,
            "is_verified": True,
            "created_at": "2025-01-01T00:00:00",
            "updated_at": "2025-01-01T00:00:00"
        }

    @pytest.fixture
    def moderator_doc(self):
        """Create a moderator user document."""
        return {
            "_id": ObjectId(),
            "email": "moderator@example.com",
            "first_name": "Jane",
            "last_name": "Mod",
            "plan": "free",
            "role": UserRole.MODERATOR,
            "is_verified": True,
            "created_at": "2025-01-01T00:00:00",
            "updated_at": "2025-01-01T00:00:00"
        }

    @pytest.fixture
    def admin_doc(self):
        """Create an admin user document."""
        return {
            "_id": ObjectId(),
            "email": "admin@example.com",
            "first_name": "Admin",
            "last_name": "User",
            "plan": "free",
            "role": UserRole.ADMIN,
            "is_verified": True,
            "created_at": "2025-01-01T00:00:00",
            "updated_at": "2025-01-01T00:00:00"
        }

    @pytest.mark.asyncio
    async def test_require_admin_allows_admin(self, admin_doc):
        """Test that admin users can access admin endpoints."""
        admin_user = UserInDB(**admin_doc)

        result = await require_admin(admin_user)

        assert result == admin_user
        assert result.role == UserRole.ADMIN

    @pytest.mark.asyncio
    async def test_require_admin_blocks_regular_user(self, user_doc):
        """Test that regular users cannot access admin endpoints."""
        regular_user = UserInDB(**user_doc)

        with pytest.raises(HTTPException) as exc_info:
            await require_admin(regular_user)

        assert exc_info.value.status_code == 403
        assert "administrator privileges" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_require_admin_blocks_moderator(self, moderator_doc):
        """Test that moderators cannot access admin-only endpoints."""
        moderator_user = UserInDB(**moderator_doc)

        with pytest.raises(HTTPException) as exc_info:
            await require_admin(moderator_user)

        assert exc_info.value.status_code == 403

    @pytest.mark.asyncio
    async def test_require_moderator_allows_moderator(self, moderator_doc):
        """Test that moderators can access moderator endpoints."""
        moderator_user = UserInDB(**moderator_doc)

        result = await require_moderator(moderator_user)

        assert result == moderator_user
        assert result.role == UserRole.MODERATOR

    @pytest.mark.asyncio
    async def test_require_moderator_allows_admin(self, admin_doc):
        """Test that admins can access moderator endpoints (role hierarchy)."""
        admin_user = UserInDB(**admin_doc)

        result = await require_moderator(admin_user)

        assert result == admin_user
        assert result.role == UserRole.ADMIN

    @pytest.mark.asyncio
    async def test_require_moderator_blocks_regular_user(self, user_doc):
        """Test that regular users cannot access moderator endpoints."""
        regular_user = UserInDB(**user_doc)

        with pytest.raises(HTTPException) as exc_info:
            await require_moderator(regular_user)

        assert exc_info.value.status_code == 403
        assert "moderator privileges" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_role_hierarchy(self, user_doc, moderator_doc, admin_doc):
        """Test that role hierarchy is correctly enforced: USER < MODERATOR < ADMIN."""
        regular_user = UserInDB(**user_doc)
        moderator_user = UserInDB(**moderator_doc)
        admin_user = UserInDB(**admin_doc)

        # Regular user cannot access moderator endpoints
        with pytest.raises(HTTPException):
            await require_moderator(regular_user)

        # Regular user cannot access admin endpoints
        with pytest.raises(HTTPException):
            await require_admin(regular_user)

        # Moderator can access moderator endpoints
        result = await require_moderator(moderator_user)
        assert result.role == UserRole.MODERATOR

        # Moderator cannot access admin endpoints
        with pytest.raises(HTTPException):
            await require_admin(moderator_user)

        # Admin can access both moderator and admin endpoints
        result = await require_moderator(admin_user)
        assert result.role == UserRole.ADMIN

        result = await require_admin(admin_user)
        assert result.role == UserRole.ADMIN

    @pytest.mark.asyncio
    async def test_require_role_factory_function(self, user_doc, moderator_doc, admin_doc):
        """Test the require_role factory function."""
        regular_user = UserInDB(**user_doc)
        moderator_user = UserInDB(**moderator_doc)
        admin_user = UserInDB(**admin_doc)

        # Create a moderator role checker
        moderator_checker = await require_role(UserRole.MODERATOR)

        # Regular user should be blocked
        with pytest.raises(HTTPException):
            await moderator_checker(regular_user)

        # Moderator should be allowed
        result = await moderator_checker(moderator_user)
        assert result.role == UserRole.MODERATOR

        # Admin should be allowed (higher in hierarchy)
        result = await moderator_checker(admin_user)
        assert result.role == UserRole.ADMIN


class TestUserModel:
    """Test User model role functionality."""

    def test_user_default_role(self):
        """Test that new users get USER role by default."""
        from app.models.user import UserInDB

        user = UserInDB(
            email="test@example.com",
            first_name="Test",
            last_name="User",
            hashed_password="hashed123"
        )

        assert user.role == UserRole.USER

    def test_user_role_enum_values(self):
        """Test UserRole enum has correct values."""
        assert UserRole.USER.value == "user"
        assert UserRole.MODERATOR.value == "moderator"
        assert UserRole.ADMIN.value == "admin"

    def test_user_can_be_created_with_different_roles(self):
        """Test users can be created with different roles."""
        from app.models.user import UserInDB

        admin = UserInDB(
            email="admin@example.com",
            first_name="Admin",
            last_name="User",
            role=UserRole.ADMIN,
            hashed_password="hashed123"
        )

        assert admin.role == UserRole.ADMIN

        moderator = UserInDB(
            email="mod@example.com",
            first_name="Mod",
            last_name="User",
            role=UserRole.MODERATOR,
            hashed_password="hashed123"
        )

        assert moderator.role == UserRole.MODERATOR


class TestAccessControlLogging:
    """Test that access control failures are logged."""

    @pytest.mark.asyncio
    async def test_access_denied_is_logged(self, caplog):
        """Test that access denials are logged with user info."""
        import logging
        from bson import ObjectId
        caplog.set_level(logging.WARNING)

        # Create a regular user directly with valid ObjectId
        regular_user = UserInDB(
            id=str(ObjectId()),
            email="regular@example.com",
            role=UserRole.USER,
            hashed_password="hashed123"
        )

        with pytest.raises(HTTPException):
            await require_admin(regular_user)

        # Check that a warning was logged
        assert any("Access denied" in record.message for record in caplog.records)
        assert any(regular_user.email in record.message for record in caplog.records)

