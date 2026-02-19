# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""User management endpoints."""
from typing import Annotated, Optional

from fastapi import APIRouter, HTTPException, status, Depends, Body
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.security import decode_token, hash_password, verify_password
from app.core.strings import AUTH_STRINGS
from app.db.mongodb import get_database
from app.models.user import UserResponse, UserStatus
from app.schemas.user import (
    UserProfileResponse,
    UserProfileUpdateRequest,
    PasswordChangeRequest,
    PasswordChangeResponse,
)
from app.services.account_deletion_service import get_deletion_service
from bson import ObjectId
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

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
    # Only count successful posts (generated, published, scheduled)
    total_posts = await db.posts.count_documents({
        "userId": user_id,
        "deletedAt": None,
        "status": {"$in": ["generated", "published", "scheduled"]}
    })

    # Calculate storage usage (sum of all source file sizes)
    storage_pipeline = [
        {"$match": {"userId": user_id}},
        {"$group": {"_id": None, "total": {"$sum": "$fileSize"}}}
    ]
    storage_result = await db.sources.aggregate(storage_pipeline).to_list(length=1)
    storage_bytes = storage_result[0]["total"] if storage_result else 0
    storage_mb = round(storage_bytes / (1024 * 1024), 2)

    # Ensure created_at and updated_at exist (should always be present)
    created_at = current_user.get("created_at")
    if not created_at:
        # This should never happen, but if it does, set it now and update the user
        created_at = datetime.utcnow()
        await db.users.update_one(
            {"_id": user_id},
            {"$set": {"created_at": created_at, "updated_at": created_at}}
        )
        logger.warning(f"User {user_id} missing created_at timestamp - added retroactively")

    updated_at = current_user.get("updated_at", created_at)

    # Get active subscription information for UI display
    subscription = await db.subscriptions.find_one({
        "user_id": user_id,
        "status": {"$in": ["active", "pending"]}
    })

    subscription_tier = None
    posts_used = None
    posts_limit = None

    if subscription:
        subscription_tier = subscription.get("plan_type")
        posts_used = subscription.get("postsGenerated", 0)  # Updated field name
        posts_limit = subscription.get("postsLimit")

    return UserProfileResponse(
        id=str(current_user["_id"]),
        email=current_user["email"],
        plan=current_user["plan"],
        is_verified=current_user.get("is_verified", False),
        created_at=created_at,
        updated_at=updated_at,
        total_projects=total_projects,
        total_sources=total_sources,
        total_posts=total_posts,
        storage_used_mb=storage_mb,
        status=current_user.get("status", "active"),
        deletion_requested_at=current_user.get("deletion_requested_at"),
        deletion_scheduled_at=current_user.get("deletion_scheduled_at"),
        deletion_reason=current_user.get("deletion_reason"),
        subscription_tier=subscription_tier,
        posts_used=posts_used,
        posts_limit=posts_limit,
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
        # Check if email is different from current
        if profile_data.email == current_user["email"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New email is the same as current email"
            )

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

        # Generate verification token for new email
        from app.services.email_service import email_service, generate_verification_token
        from datetime import timedelta

        verification_token = generate_verification_token()
        verification_expires = datetime.utcnow() + timedelta(hours=24)

        # Update email but mark as unverified
        update_data["email"] = profile_data.email
        update_data["is_verified"] = False
        update_data["verification_token"] = verification_token
        update_data["verification_token_expires"] = verification_expires

        # Send verification email to NEW address
        old_email = current_user["email"]
        try:
            user_name = f"{current_user.get('first_name', '')} {current_user.get('last_name', '')}".strip()
            if not user_name:
                user_name = current_user["email"].split('@')[0]

            await email_service.send_verification_email(
                to_email=profile_data.email,
                user_name=user_name,
                verification_token=verification_token
            )
        except Exception as e:
            logger.error(f"Failed to send verification email to new address: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to send verification email. Please try again."
            )

        # Send notification to OLD email address (security best practice)
        try:
            await email_service.send_email_change_notification(
                old_email=old_email,
                new_email=profile_data.email,
                user_name=user_name,
                change_timestamp=datetime.utcnow()
            )
        except Exception as e:
            # Log but don't fail the request if notification fails
            logger.warning(f"Failed to send email change notification to old address: {e}")

        logger.info(f"User {user_id} changed email from {old_email} to {profile_data.email} - verification required")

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
        is_verified=updated_user.get("is_verified", False),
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

    # Validate new password strength
    from app.services.password_validation_service import (
        get_password_service,
        PasswordValidationError
    )

    password_service = get_password_service()
    try:
        password_service.validate_password(
            password_data.new_password,
            user_email=current_user.get("email")
        )
    except PasswordValidationError as e:
        logger.warning(
            f"Password change BLOCKED: Weak password for user {user_id} "
            f"(issues: {', '.join(e.issues)})"
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": "Password does not meet security requirements",
                "issues": e.issues
            }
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


@router.get(
    "/me/activity",
    summary="Get recent user activity",
    responses={
        401: {"description": "Unauthorized - invalid or missing token"},
    },
)
async def get_activity(
    current_user: Annotated[dict, Depends(get_current_user)],
    limit: int = 10
):
    """Get recent activity for the authenticated user.

    Returns a timeline of recent actions including:
    - Projects created
    - Posts generated
    - Sources uploaded

    Args:
        current_user: Current authenticated user (injected by dependency)
        limit: Maximum number of activities to return (default 10)

    Returns:
        List of activity items sorted by timestamp (newest first)
    """
    db = get_database()
    user_id = ObjectId(current_user["_id"])

    activities = []

    # Get recent projects (with creation date)
    recent_projects = await db.projects.find(
        {"userId": user_id}
    ).sort("createdAt", -1).limit(limit).to_list(length=limit)

    for project in recent_projects:
        activities.append({
            "id": f"project_{project['_id']}",
            "type": "project_created",
            "title": "Created project",
            "subtitle": project["name"],
            "timestamp": project["createdAt"].isoformat(),
            "project_id": str(project["_id"])
        })

    # Get recent posts (only successful ones - generated, published, scheduled)
    recent_posts = await db.posts.find(
        {
            "userId": user_id,
            "deletedAt": None,
            "status": {"$in": ["generated", "published", "scheduled"]}
        }
    ).sort("createdAt", -1).limit(limit).to_list(length=limit)

    for post in recent_posts:
        # Get project name for context
        project = await db.projects.find_one({"_id": post["projectId"]})
        project_name = project["name"] if project else "Unknown Project"

        title = post.get('title') or 'Untitled'
        activities.append({
            "id": f"post_{post['_id']}",
            "type": "post_generated",
            "title": "Generated post",
            "subtitle": f"{title[:50]}..." if len(title) > 50 else title,
            "timestamp": post["createdAt"].isoformat(),
            "project_id": str(post["projectId"]),
            "project_name": project_name
        })

    # Get recent sources (with upload date)
    recent_sources = await db.sources.find(
        {"userId": user_id}
    ).sort("createdAt", -1).limit(limit).to_list(length=limit)

    for source in recent_sources:
        # Get project name for context
        project = await db.projects.find_one({"_id": source["projectId"]})
        project_name = project["name"] if project else "Unknown Project"

        activities.append({
            "id": f"source_{source['_id']}",
            "type": "source_uploaded",
            "title": "Uploaded source",
            "subtitle": source["filename"],
            "timestamp": source["createdAt"].isoformat(),
            "project_id": str(source["projectId"]),
            "project_name": project_name
        })

    # Sort all activities by timestamp (newest first) and limit
    activities.sort(key=lambda x: x["timestamp"], reverse=True)

    return activities[:limit]


@router.get(
    "/me/stats",
    summary="Get user statistics for dashboard",
    responses={
        401: {"description": "Unauthorized - invalid or missing token"},
    },
)
async def get_stats(
    current_user: Annotated[dict, Depends(get_current_user)],
    days: int = 30
):
    """Get user statistics for dashboard charts and metrics.

    Returns:
    - Posts generated per day (for chart)
    - Total metrics (projects, sources, posts, storage)
    - Average posts per project

    Args:
        current_user: Current authenticated user (injected by dependency)
        days: Number of days to include in statistics (default 30)

    Returns:
        Statistics object with posts timeline and aggregated metrics
    """
    db = get_database()
    user_id = ObjectId(current_user["_id"])

    # Calculate date range
    from datetime import timedelta
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)

    # Get posts per day
    posts_timeline_pipeline = [
        {
            "$match": {
                "userId": user_id,
                "deletedAt": None,
                "status": {"$in": ["generated", "published", "scheduled"]},
                "createdAt": {"$gte": start_date}
            }
        },
        {
            "$group": {
                "_id": {
                    "$dateToString": {
                        "format": "%Y-%m-%d",
                        "date": "$createdAt"
                    }
                },
                "count": {"$sum": 1}
            }
        },
        {"$sort": {"_id": 1}}
    ]

    posts_timeline = await db.posts.aggregate(posts_timeline_pipeline).to_list(length=days)

    # Format timeline data with all days (fill gaps with 0)
    timeline_data = []
    current_date = start_date
    timeline_dict = {item["_id"]: item["count"] for item in posts_timeline}

    while current_date <= end_date:
        date_str = current_date.strftime("%Y-%m-%d")
        timeline_data.append({
            "date": date_str,
            "count": timeline_dict.get(date_str, 0)
        })
        current_date += timedelta(days=1)

    # Get total counts
    total_projects = await db.projects.count_documents({"userId": user_id})
    total_sources = await db.sources.count_documents({"userId": user_id})
    total_posts = await db.posts.count_documents({
        "userId": user_id,
        "deletedAt": None,
        "status": {"$in": ["generated", "published", "scheduled"]}
    })

    # Calculate storage usage
    storage_pipeline = [
        {"$match": {"userId": user_id}},
        {"$group": {"_id": None, "total": {"$sum": "$fileSize"}}}
    ]
    storage_result = await db.sources.aggregate(storage_pipeline).to_list(length=1)
    storage_bytes = storage_result[0]["total"] if storage_result else 0
    storage_mb = round(storage_bytes / (1024 * 1024), 2)

    # Calculate average posts per project
    avg_posts_per_project = round(total_posts / total_projects, 1) if total_projects > 0 else 0

    # Calculate total word count from all posts
    word_count_pipeline = [
        {
            "$match": {
                "userId": user_id,
                "deletedAt": None,
                "status": {"$in": ["generated", "published", "scheduled"]}
            }
        },
        {
            "$group": {
                "_id": None,
                "total": {"$sum": "$wordCount"}
            }
        }
    ]
    word_count_result = await db.posts.aggregate(word_count_pipeline).to_list(length=1)
    total_word_count = word_count_result[0]["total"] if word_count_result else 0

    return {
        "posts_timeline": timeline_data,
        "totals": {
            "projects": total_projects,
            "sources": total_sources,
            "posts": total_posts,
            "storage_mb": storage_mb,
            "word_count": total_word_count
        },
        "averages": {
            "posts_per_project": avg_posts_per_project
        }
    }


# ============================================================================
# ACCOUNT DELETION ENDPOINTS (GDPR Right to Erasure)
# ============================================================================

@router.post("/me/request-deletion")
async def request_account_deletion(
    current_user: dict = Depends(get_current_user),
    reason: Optional[str] = Body(None, embed=True),
    immediate: bool = Body(False, embed=True),
    db=Depends(get_database)
):
    """
    Request account deletion (GDPR Art. 17 Right to Erasure).

    - **Soft Delete**: 30-day grace period (default)
    - **Immediate Delete**: Skip grace period if user confirms

    Args:
        reason: Optional user-provided reason for deletion
        immediate: If true, skip 30-day grace period

    Returns:
        Deletion request confirmation with scheduled date
    """
    user_id = str(current_user["_id"])
    deletion_service = get_deletion_service(db)

    try:
        result = await deletion_service.request_deletion(
            user_id=user_id,
            reason=reason,
            immediate=immediate
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to request account deletion: {str(e)}"
        )


@router.post("/me/cancel-deletion")
async def cancel_account_deletion(
    current_user: dict = Depends(get_current_user),
    db=Depends(get_database)
):
    """
    Cancel pending account deletion (restore to active status).

    Returns:
        Cancellation confirmation
    """
    user_id = str(current_user["_id"])
    deletion_service = get_deletion_service(db)

    try:
        result = await deletion_service.cancel_deletion(user_id)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to cancel account deletion: {str(e)}"
        )


@router.get("/me/deletion-status")
async def get_deletion_status(
    current_user: dict = Depends(get_current_user)
):
    """
    Get current account deletion status.

    Returns:
        Status, scheduled date (if pending), and grace period info
    """
    status_val = current_user.get("status", UserStatus.ACTIVE)

    if status_val == UserStatus.PENDING_DELETION:
        return {
            "status": "pending_deletion",
            "is_deletion_pending": True,
            "deletion_info": {
                "requested_at": current_user.get("deletion_requested_at"),
                "hard_delete_at": current_user.get("deletion_scheduled_at"),
                "reason": current_user.get("deletion_reason"),
            },
            "deletion_requested_at": current_user.get("deletion_requested_at"),
            "deletion_scheduled_at": current_user.get("deletion_scheduled_at"),
            "deletion_reason": current_user.get("deletion_reason"),
            "can_cancel": True,
            "message": "Account is scheduled for deletion. You can cancel this request."
        }
    elif status_val == UserStatus.DELETED:
        return {
            "status": "deleted",
            "is_deletion_pending": False,
            "message": "Account has been permanently deleted"
        }
    else:
        return {
            "status": "active",
            "is_deletion_pending": False,
            "message": "Account is active"
        }


# ============================================================================
# DATA EXPORT / PORTABILITY (GDPR Art. 20 / POPIA s. 23) — RT-10
# ============================================================================

@router.get("/me/export-data")
async def export_user_data(
    current_user: dict = Depends(get_current_user),
    db=Depends(get_database),
):
    """
    Export all user data in machine-readable JSON format.

    Returns a comprehensive dump of the user's profile, projects, posts,
    sources, templates, organizations, subscriptions, and connected accounts.
    Required for GDPR Art. 20 (data portability) and POPIA s. 23.
    """
    from datetime import datetime
    from bson import ObjectId

    user_id = current_user["_id"]
    user_oid = ObjectId(str(user_id)) if not isinstance(user_id, ObjectId) else user_id

    def _serialize(doc):
        """Convert MongoDB document to JSON-serializable dict."""
        if doc is None:
            return None
        result = {}
        for k, v in doc.items():
            if isinstance(v, ObjectId):
                result[k] = str(v)
            elif isinstance(v, datetime):
                result[k] = v.isoformat()
            elif isinstance(v, dict):
                result[k] = _serialize(v)
            elif isinstance(v, list):
                result[k] = [_serialize(i) if isinstance(i, dict) else str(i) if isinstance(i, ObjectId) else i for i in v]
            else:
                result[k] = v
        return result

    # Fetch user profile (exclude sensitive fields)
    user_doc = await db.users.find_one({"_id": user_oid})
    profile = _serialize(user_doc) if user_doc else {}
    for field in ["password", "hashed_password", "password_hash"]:
        profile.pop(field, None)

    # Fetch user's projects
    projects = await db.projects.find({"userId": user_oid}).to_list(None)
    project_ids = [p["_id"] for p in projects]

    # Fetch posts
    posts = []
    if project_ids:
        posts = await db.posts.find({"projectId": {"$in": project_ids}}).to_list(None)

    # Fetch sources (metadata only, not full parsed text)
    sources = []
    if project_ids:
        sources_cursor = db.sources.find(
            {"projectId": {"$in": project_ids}},
            {"parsedText": 0}  # Exclude large text blobs
        )
        sources = await sources_cursor.to_list(None)

    # Fetch other user data
    templates = await db.templates.find({"userId": user_oid}).to_list(None)
    prompt_templates = await db.prompt_templates.find({"userId": user_oid}).to_list(None)
    connected_accounts = await db.connected_accounts.find(
        {"userId": user_oid},
        {"access_token": 0, "refresh_token": 0}  # Exclude tokens
    ).to_list(None)
    subscriptions = await db.subscriptions.find({"userId": user_oid}).to_list(None)
    jobs = await db.jobs.find({"userId": user_oid}).to_list(None)

    # Organizations where user is a member
    memberships = await db.organization_members.find({"userId": user_oid}).to_list(None)
    org_ids = [m.get("organizationId") for m in memberships if m.get("organizationId")]
    organizations = []
    if org_ids:
        organizations = await db.organizations.find({"_id": {"$in": org_ids}}).to_list(None)

    export_data = {
        "export_date": datetime.utcnow().isoformat(),
        "format_version": "1.0",
        "profile": profile,
        "projects": [_serialize(p) for p in projects],
        "posts": [_serialize(p) for p in posts],
        "sources": [_serialize(s) for s in sources],
        "templates": [_serialize(t) for t in templates],
        "prompt_templates": [_serialize(t) for t in prompt_templates],
        "connected_accounts": [_serialize(a) for a in connected_accounts],
        "subscriptions": [_serialize(s) for s in subscriptions],
        "jobs": [_serialize(j) for j in jobs],
        "organizations": [_serialize(o) for o in organizations],
        "organization_memberships": [_serialize(m) for m in memberships],
    }

    return export_data


# ============================================================================
# CONSENT WITHDRAWAL (GDPR Art. 7(3) / POPIA s. 11(2)(b))
# ============================================================================

@router.post("/me/withdraw-consent")
async def withdraw_consent(
    current_user: dict = Depends(get_current_user),
    reason: Optional[str] = Body(None, embed=True),
    confirm: bool = Body(..., embed=True),
    db=Depends(get_database),
):
    """
    Withdraw consent for data processing (GDPR Art. 7(3) / POPIA s. 11(2)(b)).

    Withdrawal of consent must be as easy as giving consent. This endpoint:
    1. Clears the tos_accepted_at field.
    2. Records consent_withdrawn_at timestamp and optional reason.
    3. Triggers account deactivation (schedules deletion via 30-day grace).
    4. Logs an audit event.

    Args:
        reason: Optional reason for consent withdrawal.
        confirm: Must be True to proceed — destructive operation.
    """
    if not confirm:
        raise HTTPException(
            status_code=400,
            detail="Consent withdrawal requires explicit confirmation (confirm=True)."
        )

    from datetime import datetime

    user_id = str(current_user["_id"])
    now = datetime.utcnow()

    # Update user record: clear consent, record withdrawal
    await db.users.update_one(
        {"_id": current_user["_id"]},
        {
            "$set": {
                "tos_accepted_at": None,
                "consent_withdrawn_at": now,
                "consent_withdrawal_reason": reason,
                "status": UserStatus.PENDING_DELETION,
                "deletion_requested_at": now,
                "deletion_reason": reason or "Consent withdrawn",
                "updated_at": now,
            }
        }
    )

    # Log audit event
    try:
        from app.services.audit_log_service import AuditEventType
        from app.services.audit_log_service import get_audit_service

        audit_service = get_audit_service(db)
        await audit_service.log_event(
            event_type=AuditEventType.CONSENT_WITHDRAWN,
            user_id=user_id,
            details={
                "reason": reason,
                "tos_was_accepted_at": str(current_user.get("tos_accepted_at")),
            },
        )
    except Exception:
        # Audit logging is best-effort — don't fail the consent withdrawal
        pass

    return {
        "consent_withdrawn": True,
        "consent_withdrawn_at": now.isoformat(),
        "status": "pending_deletion",
        "message": (
            "Your consent has been withdrawn. Your account has been scheduled "
            "for deletion with a 30-day grace period. You may cancel this "
            "within the grace period by contacting support."
        ),
    }


# ============================================================================
# Session Management Endpoints
# ============================================================================


@router.get(
    "/me/sessions",
    summary="List active sessions",
    responses={
        200: {"description": "List of active sessions"},
        401: {"description": "Not authenticated"},
    },
)
async def list_my_sessions(
    current_user: dict = Depends(get_current_user),
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> dict:
    """Get list of all active sessions for the current user.

    Returns information about each active session including:
    - Session ID
    - Device information
    - IP address
    - Created timestamp
    - Last activity timestamp
    - Whether it's the current session

    This is useful for security monitoring - users can see where they're logged in
    and log out suspicious sessions.

    Args:
        current_user: Current authenticated user
        credentials: JWT token (to identify current session)

    Returns:
        dict: List of active sessions with metadata
    """
    from app.db.redis import get_redis
    from app.services.session_manager import get_session_manager

    # Try to get Redis client - gracefully handle if unavailable (e.g., in tests)
    redis_client = None
    session_manager = None
    try:
        redis_client = await get_redis()
        session_manager = get_session_manager(redis_client)
    except Exception as e:
        logger.warning(f"Redis unavailable for session management: {e}")

    # If Redis is not available, return empty list
    if not session_manager:
        return {
            "sessions": [],
            "total": 0,
        }

    try:
        # Get current session ID from token
        token = credentials.credentials
        payload = decode_token(token)
        current_session_id = payload.get("jti") if payload else None

        # Get all sessions for user
        user_id = str(current_user["_id"])
        sessions = await session_manager.get_user_sessions(user_id)

        # Format sessions for response
        session_list = []
        for session in sessions:
            session_dict = session.to_dict()
            session_dict["is_current"] = session.session_id == current_session_id
            session_list.append(session_dict)

        # Sort by last activity (most recent first)
        session_list.sort(key=lambda x: x["last_activity"], reverse=True)

        return {
            "sessions": session_list,
            "total": len(session_list),
        }

    except Exception as e:
        logger.error(f"Failed to list sessions for user {current_user['_id']}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "code": "SESSION_LIST_FAILED",
                "message": "Failed to retrieve sessions",
            }
        )


@router.delete(
    "/me/sessions/{session_id}",
    summary="Logout specific session",
    responses={
        200: {"description": "Session terminated"},
        400: {"description": "Cannot logout current session"},
        401: {"description": "Not authenticated"},
        404: {"description": "Session not found"},
    },
)
async def logout_session(
    session_id: str,
    current_user: dict = Depends(get_current_user),
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> dict:
    """Terminate a specific session (logout from a specific device).

    This allows users to remotely log out from other devices. For example,
    if you left your phone somewhere, you can log it out from your computer.

    You cannot use this endpoint to logout your current session - use the
    /logout endpoint for that.

    Args:
        session_id: ID of the session to terminate
        current_user: Current authenticated user
        credentials: JWT token (to identify current session)

    Returns:
        dict: Success message
    """
    from app.db.redis import get_redis
    from app.services.session_manager import get_session_manager

    # Try to get Redis client - gracefully handle if unavailable (e.g., in tests)
    redis_client = None
    session_manager = None
    try:
        redis_client = await get_redis()
        session_manager = get_session_manager(redis_client)
    except Exception as e:
        logger.warning(f"Redis unavailable for session management: {e}")

    # If Redis is not available, return graceful message
    if not session_manager:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "SESSION_NOT_FOUND",
                "message": "Session not found",
            }
        )

    try:
        # Get current session ID from token
        token = credentials.credentials
        payload = decode_token(token)
        current_session_id = payload.get("jti") if payload else None

        # Don't allow logging out the current session
        if session_id == current_session_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "code": "CANNOT_LOGOUT_CURRENT_SESSION",
                    "message": "Cannot logout your current session. Use /logout endpoint instead.",
                }
            )

        # Verify the session belongs to the current user
        session = await session_manager.get_session(session_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "code": "SESSION_NOT_FOUND",
                    "message": "Session not found",
                }
            )

        # Verify ownership
        if session.user_id != str(current_user["_id"]):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "code": "SESSION_NOT_YOURS",
                    "message": "Cannot logout another user's session",
                }
            )

        # Destroy the session
        await session_manager.destroy_session(session_id, reason="user_logout_other")
        logger.info(f"User {current_user['_id']} logged out session {session_id}")

        return {
            "message": "Session terminated successfully",
            "session_id": session_id,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to logout session {session_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "code": "SESSION_LOGOUT_FAILED",
                "message": "Failed to terminate session",
            }
        )


@router.delete(
    "/me/sessions",
    summary="Logout all other sessions",
    responses={
        200: {"description": "All other sessions terminated"},
        401: {"description": "Not authenticated"},
    },
)
async def logout_all_other_sessions(
    current_user: dict = Depends(get_current_user),
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> dict:
    """Terminate all sessions except the current one.

    This is useful for security purposes - if you suspect your account
    has been compromised, you can log out all other devices while keeping
    your current session active.

    Args:
        current_user: Current authenticated user
        credentials: JWT token (to identify current session)

    Returns:
        dict: Success message with count of terminated sessions
    """
    from app.db.redis import get_redis
    from app.services.session_manager import get_session_manager

    # Try to get Redis client - gracefully handle if unavailable (e.g., in tests)
    redis_client = None
    session_manager = None
    try:
        redis_client = await get_redis()
        session_manager = get_session_manager(redis_client)
    except Exception as e:
        logger.warning(f"Redis unavailable for session management: {e}")

    # If Redis is not available, return success with 0 count
    if not session_manager:
        return {
            "message": "No other sessions to terminate",
            "count": 0,
        }

    try:
        # Get current session ID from token
        token = credentials.credentials
        payload = decode_token(token)
        current_session_id = payload.get("jti") if payload else None

        if not current_session_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "code": "NO_SESSION_ID",
                    "message": "Could not identify current session",
                }
            )

        # Destroy all other sessions
        user_id = str(current_user["_id"])

        count = await session_manager.destroy_all_user_sessions(
            user_id,
            except_session_id=current_session_id,
            reason="user_logout_all_other"
        )

        logger.info(f"User {user_id} logged out {count} other sessions")

        return {
            "message": f"Successfully logged out {count} other session(s)",
            "terminated_count": count,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to logout all other sessions: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "code": "SESSION_LOGOUT_ALL_FAILED",
                "message": "Failed to terminate other sessions",
            }
        )
