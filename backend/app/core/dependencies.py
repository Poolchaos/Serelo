# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
FastAPI dependencies for authentication and authorization.

Provides role-based access control (RBAC) dependencies for protecting endpoints.
"""
import logging
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.security import decode_token
from app.db.mongodb import get_database
from app.models.user import User, UserRole, UserInDB
from bson import ObjectId

logger = logging.getLogger(__name__)
security = HTTPBearer()


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
    db=Depends(get_database)
) -> User:
    """
    Get the current authenticated user from JWT token.

    Args:
        credentials: HTTP Bearer token from request header
        db: Database connection

    Returns:
        User: The authenticated user

    Raises:
        HTTPException: If token is invalid or user not found
    """
    try:
        # Decode JWT token
        token = credentials.credentials
        payload = decode_token(token)

        if not payload:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )

        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token payload",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Get user from database
        users_collection = db.users
        user_doc = await users_collection.find_one({"_id": ObjectId(user_id)})

        if not user_doc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found",
                headers={"WWW-Authenticate": "Bearer"},
            )

        return UserInDB(**user_doc)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting current user: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def require_role(required_role: UserRole) -> callable:
    """
    Create a dependency that requires a specific role or higher.

    Role hierarchy: USER < MODERATOR < ADMIN

    Args:
        required_role: Minimum role required to access the endpoint

    Returns:
        Dependency function that checks user role
    """
    async def role_checker(current_user: Annotated[User, Depends(get_current_user)]) -> User:
        """Check if user has required role."""
        # Define role hierarchy
        role_hierarchy = {
            UserRole.USER: 0,
            UserRole.MODERATOR: 1,
            UserRole.ADMIN: 2
        }

        user_role_level = role_hierarchy.get(current_user.role, 0)
        required_role_level = role_hierarchy.get(required_role, 0)

        if user_role_level < required_role_level:
            logger.warning(
                f"Access denied: User {current_user.email} (role: {current_user.role}) "
                f"attempted to access {required_role} endpoint"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"This action requires {required_role.value} role or higher"
            )

        return current_user

    return role_checker


async def require_admin(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    """
    Dependency that requires admin role.

    Use this as a FastAPI dependency to protect admin-only endpoints:

    Example:
        @router.get("/admin/users")
        async def list_all_users(admin: User = Depends(require_admin)):
            # Only admins can access this endpoint
            pass
    """
    if current_user.role != UserRole.ADMIN:
        logger.warning(
            f"Access denied: User {current_user.email} (role: {current_user.role}) "
            f"attempted to access admin endpoint"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This action requires administrator privileges"
        )

    return current_user


async def require_moderator(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    """
    Dependency that requires moderator role or higher.

    Moderators and admins can access endpoints protected by this dependency.

    Example:
        @router.post("/moderate/content")
        async def moderate_content(mod: User = Depends(require_moderator)):
            # Moderators and admins can access this endpoint
            pass
    """
    role_hierarchy = {
        UserRole.USER: 0,
        UserRole.MODERATOR: 1,
        UserRole.ADMIN: 2
    }

    if role_hierarchy.get(current_user.role, 0) < role_hierarchy.get(UserRole.MODERATOR, 0):
        logger.warning(
            f"Access denied: User {current_user.email} (role: {current_user.role}) "
            f"attempted to access moderator endpoint"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This action requires moderator privileges or higher"
        )

    return current_user
