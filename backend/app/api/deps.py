# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Centralized FastAPI dependencies for authentication and authorization."""
from typing import Annotated

from bson import ObjectId
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.security import decode_token
from app.db.mongodb import get_database
from app.models.user import UserRole

security = HTTPBearer()

# EPSILON-01: User statuses that are blocked from API access
BLOCKED_STATUSES = {"pending_deletion", "deleted", "suspended"}
# Endpoints that deleted/suspended users may still access
DELETION_SAFE_PATHS = {"/api/v1/users/me/deletion-status", "/api/v1/users/me/cancel-deletion"}


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)]
) -> dict:
    """Dependency to get current authenticated user from JWT token.

    BETA-01: Single source of truth for auth — all routes import from here.
    EPSILON-01: Checks user status (blocks deleted/suspended users).

    Args:
        credentials: HTTP Bearer token from Authorization header

    Returns:
        User document from database

    Raises:
        HTTPException: If token is invalid, user not found, or user blocked (401/403)
    """
    token = credentials.credentials
    payload = decode_token(token)

    if not payload or payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "TOKEN_INVALID", "message": "Invalid or expired token"},
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "UNAUTHORIZED", "message": "Unauthorized"},
        )

    # Fetch user from database
    db = get_database()
    user_doc = await db.users.find_one({"_id": ObjectId(user_id)})

    if not user_doc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "UNAUTHORIZED", "message": "User not found"},
        )

    # EPSILON-01: Block deleted, suspended, or pending-deletion users
    user_status = user_doc.get("status", "active")
    if user_status in BLOCKED_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "ACCOUNT_BLOCKED",
                "message": f"Account is {user_status}. Contact support for assistance.",
            },
        )

    return user_doc


async def get_admin_user(
    current_user: Annotated[dict, Depends(get_current_user)]
) -> dict:
    """Dependency to require admin role for protected endpoints.

    Args:
        current_user: Authenticated user from get_current_user dependency

    Returns:
        User document if user has admin role

    Raises:
        HTTPException: If user does not have admin role (403)
    """
    user_role = current_user.get("role", UserRole.USER.value)

    if user_role != UserRole.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )

    return current_user
