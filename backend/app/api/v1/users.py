"""User management endpoints."""
from typing import Annotated

from fastapi import APIRouter, HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.security import decode_token, hash_password, verify_password
from app.core.strings import AUTH_STRINGS
from app.db.mongodb import get_database
from app.models.user import UserResponse
from app.schemas.user import (
    UserProfileResponse,
    UserProfileUpdateRequest,
    PasswordChangeRequest,
    PasswordChangeResponse,
)
from bson import ObjectId
from datetime import datetime

router = APIRouter(prefix="/users", tags=["Users"])
security = HTTPBearer()


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)]
) -> dict:
    """Dependency to get current authenticated user from JWT token.

    Args:
        credentials: HTTP Bearer token from Authorization header

    Returns:
        User document from database

    Raises:
        HTTPException: If token is invalid or user not found (401)
    """
    token = credentials.credentials
    payload = decode_token(token)

    if not payload or payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "TOKEN_INVALID",
                "message": AUTH_STRINGS["TOKEN_INVALID"],
            },
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "UNAUTHORIZED",
                "message": AUTH_STRINGS["UNAUTHORIZED"],
            },
        )

    # Fetch user from database
    db = get_database()
    user_doc = await db.users.find_one({"_id": ObjectId(user_id)})

    if not user_doc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "UNAUTHORIZED",
                "message": AUTH_STRINGS["UNAUTHORIZED"],
            },
        )

    return user_doc


@router.get(
    "/me",
    response_model=UserProfileResponse,
    summary="Get current user profile with statistics",
    responses={
        401: {"description": "Unauthorized - invalid or missing token"},
    },
)
async def get_me(
    current_user: Annotated[dict, Depends(get_current_user)]
) -> UserProfileResponse:
    """Get the authenticated user's profile information with usage statistics.

    Requires a valid JWT access token in the Authorization header.

    Returns extended profile including:
    - Basic user info (email, plan, timestamps)
    - Usage statistics (projects, sources, posts counts)
    - Storage usage in megabytes

    Args:
        current_user: Current authenticated user (injected by dependency)

    Returns:
        UserProfileResponse with profile data and statistics
    """
    db = get_database()
    user_id = ObjectId(current_user["_id"])

    # Get usage statistics
    total_projects = await db.projects.count_documents({"userId": user_id})
    total_sources = await db.sources.count_documents({"userId": user_id})
    total_posts = await db.posts.count_documents({
        "userId": user_id,
        "deletedAt": None  # Exclude soft-deleted posts
    })

    # Calculate storage usage (sum of all source file sizes)
    storage_pipeline = [
        {"$match": {"userId": user_id}},
        {"$group": {"_id": None, "total": {"$sum": "$fileSize"}}}
    ]
    storage_result = await db.sources.aggregate(storage_pipeline).to_list(length=1)
    storage_bytes = storage_result[0]["total"] if storage_result else 0
    storage_mb = round(storage_bytes / (1024 * 1024), 2)

    return UserProfileResponse(
        id=str(current_user["_id"]),
        email=current_user["email"],
        plan=current_user["plan"],
        created_at=current_user["created_at"],
        updated_at=current_user.get("updated_at", current_user["created_at"]),
        total_projects=total_projects,
        total_sources=total_sources,
        total_posts=total_posts,
        storage_used_mb=storage_mb,
    )


@router.put(
    "/me",
    response_model=UserProfileResponse,
    summary="Update current user profile",
    responses={
        400: {"description": "Bad request - invalid data"},
        401: {"description": "Unauthorized - invalid or missing token"},
        409: {"description": "Conflict - email already in use"},
    },
)
async def update_me(
    profile_data: UserProfileUpdateRequest,
    current_user: Annotated[dict, Depends(get_current_user)]
) -> UserProfileResponse:
    """Update the authenticated user's profile information.

    Currently supports updating:
    - Email address (with uniqueness validation)

    Future additions:
    - Name/display name
    - Notification preferences
    - Theme preferences

    Args:
        profile_data: Profile update data
        current_user: Current authenticated user (injected by dependency)

    Returns:
        UserProfileResponse with updated profile data

    Raises:
        HTTPException: 409 if new email already exists
    """
    db = get_database()
    user_id = ObjectId(current_user["_id"])

    # Build update document
    update_data = {}

    # Handle email update
    if profile_data.email:
        # Check if email already exists (for another user)
        existing_user = await db.users.find_one({
            "email": profile_data.email,
            "_id": {"$ne": user_id}
        })

        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email address already in use"
            )

        update_data["email"] = profile_data.email

    # If no updates, return current profile
    if not update_data:
        # Re-fetch to get statistics
        return await get_me(current_user)

    # Add updated timestamp
    update_data["updated_at"] = datetime.utcnow()

    # Update user
    await db.users.update_one(
        {"_id": user_id},
        {"$set": update_data}
    )

    # Fetch updated user
    updated_user = await db.users.find_one({"_id": user_id})

    # Get statistics
    total_projects = await db.projects.count_documents({"userId": user_id})
    total_sources = await db.sources.count_documents({"userId": user_id})
    total_posts = await db.posts.count_documents({
        "userId": user_id,
        "deletedAt": None
    })

    storage_pipeline = [
        {"$match": {"userId": user_id}},
        {"$group": {"_id": None, "total": {"$sum": "$fileSize"}}}
    ]
    storage_result = await db.sources.aggregate(storage_pipeline).to_list(length=1)
    storage_bytes = storage_result[0]["total"] if storage_result else 0
    storage_mb = round(storage_bytes / (1024 * 1024), 2)

    return UserProfileResponse(
        id=str(updated_user["_id"]),
        email=updated_user["email"],
        plan=updated_user["plan"],
        created_at=updated_user["created_at"],
        updated_at=updated_user["updated_at"],
        total_projects=total_projects,
        total_sources=total_sources,
        total_posts=total_posts,
        storage_used_mb=storage_mb,
    )


@router.post(
    "/me/password",
    response_model=PasswordChangeResponse,
    summary="Change user password",
    responses={
        400: {"description": "Bad request - invalid password"},
        401: {"description": "Unauthorized - invalid or missing token or wrong current password"},
    },
)
async def change_password(
    password_data: PasswordChangeRequest,
    current_user: Annotated[dict, Depends(get_current_user)]
) -> PasswordChangeResponse:
    """Change the authenticated user's password.

    Requires:
    - Current password (for verification)
    - New password (must meet strength requirements)

    Password requirements:
    - Minimum 8 characters
    - At least one uppercase letter
    - At least one lowercase letter
    - At least one digit

    Args:
        password_data: Password change data
        current_user: Current authenticated user (injected by dependency)

    Returns:
        PasswordChangeResponse with success message

    Raises:
        HTTPException: 401 if current password is incorrect
    """
    db = get_database()
    user_id = ObjectId(current_user["_id"])

    # Verify current password
    if not verify_password(password_data.current_password, current_user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Current password is incorrect"
        )

    # Hash new password
    new_hashed_password = hash_password(password_data.new_password)

    # Update password
    await db.users.update_one(
        {"_id": user_id},
        {
            "$set": {
                "hashed_password": new_hashed_password,
                "updated_at": datetime.utcnow()
            }
        }
    )

    return PasswordChangeResponse(
        message="Password updated successfully"
    )
