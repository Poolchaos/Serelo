"""
Social Media Account Management API

Endpoints for connecting, managing, and disconnecting social media accounts.
Supports OAuth flows for Facebook and LinkedIn.
"""

import logging
import os
from typing import List, Optional
from datetime import datetime

from fastapi import APIRouter, HTTPException, status, Depends, Request, Query
from fastapi.responses import RedirectResponse
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId

from app.db.mongodb import get_database
from app.core.security import decode_token
from app.models.social_media import (
    ConnectedAccount,
    SocialPlatform,
    AccountStatus,
    SocialMediaQuota,
    PLAN_QUOTAS,
)
from app.services.oauth_service import get_oauth_service
from app.services.facebook_service import get_facebook_service, FacebookAPIError
from app.services.linkedin_service import get_linkedin_service, LinkedInAPIError


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/social", tags=["Social Media"])


# ============================================================================
# Dependency: Get current user from JWT token
# ============================================================================

async def get_current_user(
    authorization: str = Depends(lambda req: req.headers.get("Authorization")),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Extract and validate user from JWT token."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid authorization header"
        )

    token = authorization.replace("Bearer ", "")

    try:
        payload = decode_token(token)
        user_id = payload.get("sub")

        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token payload"
            )

        # Get user from database
        user = await db.users.find_one({"_id": ObjectId(user_id)})
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )

        return user

    except Exception as e:
        logger.error(f"Token validation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )


async def get_or_create_quota(
    user_id: str,
    user_plan: str,
    db: AsyncIOMotorDatabase,
) -> SocialMediaQuota:
    """Get or create quota record for user."""
    quota_doc = await db.social_media_quotas.find_one({"user_id": ObjectId(user_id)})

    if quota_doc:
        return SocialMediaQuota(**quota_doc)

    # Create new quota based on plan
    plan_limits = PLAN_QUOTAS.get(user_plan, PLAN_QUOTAS["free"])

    quota = SocialMediaQuota(
        user_id=ObjectId(user_id),
        **plan_limits
    )

    result = await db.social_media_quotas.insert_one(quota.dict(by_alias=True, exclude={"id"}))
    quota.id = result.inserted_id

    return quota


# ============================================================================
# OAuth Initiation Endpoints
# ============================================================================

@router.get("/auth/{platform}/initiate")
async def initiate_oauth(
    platform: str,
    user=Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """
    Initiate OAuth flow for a social media platform.

    Returns authorization URL to redirect user to.
    """
    # Validate platform
    if platform.lower() not in ["facebook", "linkedin"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported platform: {platform}"
        )

    # Check quota limits
    quota = await get_or_create_quota(str(user["_id"]), user.get("plan", "free"), db)

    if not quota.is_within_limit("accounts"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Account limit reached. Your plan allows {quota.max_connected_accounts} connected accounts."
        )

    # Get OAuth service
    oauth_service = get_oauth_service(db)

    # Generate authorization URL
    redirect_uri = os.getenv(f"{platform.upper()}_REDIRECT_URI")
    if not redirect_uri:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="OAuth redirect URI not configured"
        )

    try:
        auth_url, state = await oauth_service.get_authorization_url(
            platform.lower(),
            redirect_uri,
            str(user["_id"])
        )

        logger.info(f"Generated OAuth URL for {platform} (user: {user['_id']})")

        return {
            "authorization_url": auth_url,
            "state": state,
        }

    except Exception as e:
        logger.error(f"Failed to generate OAuth URL: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to initiate OAuth flow: {str(e)}"
        )


@router.get("/auth/{platform}/callback")
async def oauth_callback(
    platform: str,
    code: str = Query(...),
    state: str = Query(...),
    user=Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """
    Handle OAuth callback from social media platform.

    Completes the OAuth flow and saves connected account(s).
    """
    # Validate platform
    if platform.lower() not in ["facebook", "linkedin"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported platform: {platform}"
        )

    oauth_service = get_oauth_service(db)
    redirect_uri = os.getenv(f"{platform.upper()}_REDIRECT_URI")

    try:
        if platform.lower() == "facebook":
            facebook_service = get_facebook_service(oauth_service)
            accounts = await facebook_service.handle_oauth_callback(
                code, redirect_uri, state, str(user["_id"]), db
            )

        elif platform.lower() == "linkedin":
            linkedin_service = get_linkedin_service(oauth_service)
            accounts = await linkedin_service.handle_oauth_callback(
                code, redirect_uri, state, str(user["_id"]), db
            )

        # Update quota
        quota = await get_or_create_quota(str(user["_id"]), user.get("plan", "free"), db)
        quota.increment_usage("accounts", len(accounts))

        await db.social_media_quotas.update_one(
            {"_id": quota.id},
            {"$set": quota.dict(by_alias=True, exclude={"id"})}
        )

        logger.info(f"Successfully connected {len(accounts)} {platform} accounts for user {user['_id']}")

        return {
            "success": True,
            "accounts": accounts,
            "message": f"Successfully connected {len(accounts)} {platform} account(s)"
        }

    except (FacebookAPIError, LinkedInAPIError) as e:
        logger.error(f"OAuth callback error for {platform}: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error in OAuth callback: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to complete OAuth flow: {str(e)}"
        )


# ============================================================================
# Account Management Endpoints
# ============================================================================

@router.get("/accounts")
async def list_connected_accounts(
    platform: Optional[str] = Query(None),
    user=Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """
    List all connected social media accounts for the current user.

    Optionally filter by platform.
    """
    query = {"user_id": user["_id"]}

    if platform:
        if platform.lower() not in ["facebook", "linkedin"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid platform: {platform}"
            )
        query["platform"] = platform.lower()

    accounts = []
    async for account_doc in db.connected_accounts.find(query):
        account = ConnectedAccount(**account_doc)

        # Don't expose encrypted tokens in API response
        accounts.append({
            "id": str(account.id),
            "platform": account.platform,
            "account_type": account.account_type,
            "account_name": account.account_name,
            "account_id": account.account_id,
            "profile_image_url": account.profile_image_url,
            "status": account.status,
            "connected_at": account.connected_at.isoformat(),
            "last_verified_at": account.last_verified_at.isoformat(),
            "posts_published": account.posts_published,
            "last_published_at": account.last_published_at.isoformat() if account.last_published_at else None,
            "token_expires_at": account.token_expires_at.isoformat(),
        })

    # Get quota information
    quota = await get_or_create_quota(str(user["_id"]), user.get("plan", "free"), db)

    return {
        "accounts": accounts,
        "quota": {
            "connected_accounts": quota.connected_accounts_count,
            "max_connected_accounts": quota.max_connected_accounts,
            "can_connect_more": quota.is_within_limit("accounts"),
        }
    }


@router.get("/accounts/{account_id}")
async def get_connected_account(
    account_id: str,
    user=Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Get details of a specific connected account."""
    try:
        account_doc = await db.connected_accounts.find_one({
            "_id": ObjectId(account_id),
            "user_id": user["_id"]
        })

        if not account_doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Connected account not found"
            )

        account = ConnectedAccount(**account_doc)

        return {
            "id": str(account.id),
            "platform": account.platform,
            "account_type": account.account_type,
            "account_name": account.account_name,
            "account_id": account.account_id,
            "profile_image_url": account.profile_image_url,
            "status": account.status,
            "error_message": account.error_message,
            "connected_at": account.connected_at.isoformat(),
            "last_verified_at": account.last_verified_at.isoformat(),
            "posts_published": account.posts_published,
            "last_published_at": account.last_published_at.isoformat() if account.last_published_at else None,
            "token_expires_at": account.token_expires_at.isoformat(),
            "scopes": account.scopes,
        }

    except Exception as e:
        logger.error(f"Error fetching account {account_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch account details"
        )


@router.post("/accounts/{account_id}/verify")
async def verify_connected_account(
    account_id: str,
    user=Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """
    Verify that a connected account is still valid.

    Makes a test API call to the platform to check token validity.
    """
    try:
        account_doc = await db.connected_accounts.find_one({
            "_id": ObjectId(account_id),
            "user_id": user["_id"]
        })

        if not account_doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Connected account not found"
            )

        account = ConnectedAccount(**account_doc)
        oauth_service = get_oauth_service(db)

        # Get decrypted token
        access_token = await oauth_service.get_decrypted_token(account_id)

        if not access_token:
            # Update status to expired
            await db.connected_accounts.update_one(
                {"_id": ObjectId(account_id)},
                {"$set": {"status": AccountStatus.EXPIRED, "error_message": "Token expired"}}
            )

            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Account token has expired. Please reconnect."
            )

        # Platform-specific verification
        is_valid = False
        error_message = None

        try:
            if account.platform == SocialPlatform.FACEBOOK:
                facebook_service = get_facebook_service(oauth_service)
                # Try to get page info as verification
                await facebook_service.get_page_info(account.account_id, access_token)
                is_valid = True

            elif account.platform == SocialPlatform.LINKEDIN:
                linkedin_service = get_linkedin_service(oauth_service)
                # Try to get profile as verification
                await linkedin_service.get_user_profile(access_token)
                is_valid = True

        except (FacebookAPIError, LinkedInAPIError) as e:
            error_message = str(e)
            logger.warning(f"Account verification failed for {account_id}: {e}")

        # Update account status
        update_data = {
            "last_verified_at": datetime.utcnow(),
            "status": AccountStatus.ACTIVE if is_valid else AccountStatus.ERROR,
        }

        if error_message:
            update_data["error_message"] = error_message

        await db.connected_accounts.update_one(
            {"_id": ObjectId(account_id)},
            {"$set": update_data}
        )

        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Account verification failed: {error_message}"
            )

        return {
            "success": True,
            "message": "Account verified successfully",
            "verified_at": datetime.utcnow().isoformat(),
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error verifying account {account_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to verify account"
        )


@router.delete("/accounts/{account_id}")
async def disconnect_account(
    account_id: str,
    user=Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """
    Disconnect (revoke) a social media account.

    Sets the account status to 'revoked' and decrements quota.
    """
    try:
        oauth_service = get_oauth_service(db)

        success = await oauth_service.disconnect_account(account_id, str(user["_id"]))

        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Connected account not found"
            )

        # Update quota
        quota = await get_or_create_quota(str(user["_id"]), user.get("plan", "free"), db)
        quota.increment_usage("accounts", -1)  # Decrement

        await db.social_media_quotas.update_one(
            {"_id": quota.id},
            {"$set": {"connected_accounts_count": quota.connected_accounts_count}}
        )

        logger.info(f"Disconnected account {account_id} for user {user['_id']}")

        return {
            "success": True,
            "message": "Account disconnected successfully"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error disconnecting account {account_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to disconnect account"
        )


# ============================================================================
# Quota Management
# ============================================================================

@router.get("/quota")
async def get_quota_status(
    user=Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Get current quota status and limits for the user's plan."""
    quota = await get_or_create_quota(str(user["_id"]), user.get("plan", "free"), db)

    return {
        "plan": user.get("plan", "free"),
        "current_usage": {
            "connected_accounts": quota.connected_accounts_count,
            "posts_scheduled_this_month": quota.posts_scheduled_this_month,
            "posts_published_this_month": quota.posts_published_this_month,
            "ai_images_generated_this_month": quota.ai_images_generated_this_month,
        },
        "limits": {
            "max_connected_accounts": quota.max_connected_accounts if quota.max_connected_accounts != -1 else "unlimited",
            "max_posts_per_month": quota.max_posts_per_month if quota.max_posts_per_month != -1 else "unlimited",
            "max_ai_images_per_month": quota.max_ai_images_per_month if quota.max_ai_images_per_month != -1 else "unlimited",
        },
        "within_limits": {
            "accounts": quota.is_within_limit("accounts"),
            "posts": quota.is_within_limit("posts"),
            "images": quota.is_within_limit("images"),
        },
        "quota_period": {
            "start": quota.quota_period_start.isoformat(),
            "end": quota.quota_period_end.isoformat(),
        }
    }


# ============================================================================
# Publishing Profiles Management
# ============================================================================

@router.post("/profiles")
async def create_publishing_profile(
    profile_data: dict,
    user=Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """
    Create a new publishing profile.
    
    A publishing profile groups multiple social accounts for batch publishing.
    """
    from app.models.publishing_profile import PublishingProfileCreate, PublishingProfile
    
    try:
        # Validate input
        profile_create = PublishingProfileCreate(**profile_data)
        
        # Verify all account IDs belong to user
        account_ids = [ObjectId(aid) for aid in profile_create.account_ids]
        accounts_count = await db.connected_accounts.count_documents({
            "_id": {"$in": account_ids},
            "user_id": user["_id"]
        })
        
        if accounts_count != len(account_ids):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="One or more account IDs are invalid or don't belong to you"
            )
        
        # If this is set as default, unset other defaults
        if profile_create.is_default:
            await db.publishing_profiles.update_many(
                {"user_id": user["_id"]},
                {"$set": {"isDefault": False}}
            )
        
        # Create profile
        profile = PublishingProfile(
            user_id=user["_id"],
            name=profile_create.name,
            description=profile_create.description,
            account_ids=profile_create.account_ids,
            is_default=profile_create.is_default,
        )
        
        result = await db.publishing_profiles.insert_one(
            profile.dict(by_alias=True, exclude={"id"})
        )
        
        profile.id = result.inserted_id
        
        logger.info(f"Created publishing profile {profile.id} for user {user['_id']}")
        
        return {
            "id": str(profile.id),
            "name": profile.name,
            "description": profile.description,
            "accountIds": profile.account_ids,
            "isDefault": profile.is_default,
            "createdAt": profile.created_at.isoformat(),
            "updatedAt": profile.updated_at.isoformat(),
        }
        
    except Exception as e:
        logger.error(f"Error creating publishing profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create publishing profile"
        )


@router.get("/profiles")
async def list_publishing_profiles(
    user=Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """
    List all publishing profiles for the current user with account details.
    """
    try:
        profiles = []
        
        async for profile_doc in db.publishing_profiles.find({"user_id": user["_id"]}):
            # Get account details for this profile
            account_ids = [ObjectId(aid) for aid in profile_doc.get("accountIds", [])]
            accounts = []
            
            async for account_doc in db.connected_accounts.find({"_id": {"$in": account_ids}}):
                accounts.append({
                    "id": str(account_doc["_id"]),
                    "platform": account_doc["platform"],
                    "accountName": account_doc["accountName"],
                    "accountType": account_doc["accountType"],
                    "profileImageUrl": account_doc.get("profileImageUrl"),
                    "status": account_doc["status"],
                })
            
            profiles.append({
                "id": str(profile_doc["_id"]),
                "name": profile_doc["name"],
                "description": profile_doc.get("description"),
                "accountIds": profile_doc.get("accountIds", []),
                "accounts": accounts,
                "isDefault": profile_doc.get("isDefault", False),
                "createdAt": profile_doc["createdAt"].isoformat(),
                "updatedAt": profile_doc["updatedAt"].isoformat(),
            })
        
        return {"profiles": profiles}
        
    except Exception as e:
        logger.error(f"Error listing publishing profiles: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list publishing profiles"
        )


@router.get("/profiles/{profile_id}")
async def get_publishing_profile(
    profile_id: str,
    user=Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Get details of a specific publishing profile."""
    try:
        profile_doc = await db.publishing_profiles.find_one({
            "_id": ObjectId(profile_id),
            "user_id": user["_id"]
        })
        
        if not profile_doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Publishing profile not found"
            )
        
        # Get account details
        account_ids = [ObjectId(aid) for aid in profile_doc.get("accountIds", [])]
        accounts = []
        
        async for account_doc in db.connected_accounts.find({"_id": {"$in": account_ids}}):
            accounts.append({
                "id": str(account_doc["_id"]),
                "platform": account_doc["platform"],
                "accountName": account_doc["accountName"],
                "accountType": account_doc["accountType"],
                "profileImageUrl": account_doc.get("profileImageUrl"),
                "status": account_doc["status"],
            })
        
        return {
            "id": str(profile_doc["_id"]),
            "name": profile_doc["name"],
            "description": profile_doc.get("description"),
            "accountIds": profile_doc.get("accountIds", []),
            "accounts": accounts,
            "isDefault": profile_doc.get("isDefault", False),
            "createdAt": profile_doc["createdAt"].isoformat(),
            "updatedAt": profile_doc["updatedAt"].isoformat(),
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching profile {profile_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch publishing profile"
        )


@router.put("/profiles/{profile_id}")
async def update_publishing_profile(
    profile_id: str,
    profile_data: dict,
    user=Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Update a publishing profile."""
    from app.models.publishing_profile import PublishingProfileUpdate
    
    try:
        # Verify profile exists and belongs to user
        profile_doc = await db.publishing_profiles.find_one({
            "_id": ObjectId(profile_id),
            "user_id": user["_id"]
        })
        
        if not profile_doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Publishing profile not found"
            )
        
        # Validate update data
        profile_update = PublishingProfileUpdate(**profile_data)
        
        # Build update dict (only include provided fields)
        update_data = {"updatedAt": datetime.utcnow()}
        
        if profile_update.name is not None:
            update_data["name"] = profile_update.name
        
        if profile_update.description is not None:
            update_data["description"] = profile_update.description
        
        if profile_update.account_ids is not None:
            # Verify all account IDs belong to user
            account_ids = [ObjectId(aid) for aid in profile_update.account_ids]
            accounts_count = await db.connected_accounts.count_documents({
                "_id": {"$in": account_ids},
                "user_id": user["_id"]
            })
            
            if accounts_count != len(account_ids):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="One or more account IDs are invalid or don't belong to you"
                )
            
            update_data["accountIds"] = profile_update.account_ids
        
        if profile_update.is_default is not None:
            # If setting as default, unset other defaults
            if profile_update.is_default:
                await db.publishing_profiles.update_many(
                    {"user_id": user["_id"], "_id": {"$ne": ObjectId(profile_id)}},
                    {"$set": {"isDefault": False}}
                )
            update_data["isDefault"] = profile_update.is_default
        
        # Update profile
        await db.publishing_profiles.update_one(
            {"_id": ObjectId(profile_id)},
            {"$set": update_data}
        )
        
        logger.info(f"Updated publishing profile {profile_id}")
        
        return {"success": True, "message": "Profile updated successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating profile {profile_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update publishing profile"
        )


@router.delete("/profiles/{profile_id}")
async def delete_publishing_profile(
    profile_id: str,
    user=Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Delete a publishing profile."""
    try:
        result = await db.publishing_profiles.delete_one({
            "_id": ObjectId(profile_id),
            "user_id": user["_id"]
        })
        
        if result.deleted_count == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Publishing profile not found"
            )
        
        logger.info(f"Deleted publishing profile {profile_id}")
        
        return {"success": True, "message": "Profile deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting profile {profile_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete publishing profile"
        )
