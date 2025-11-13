# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Social Media Account Management API

Endpoints for connecting, managing, and disconnecting social media accounts.
Supports OAuth flows for Facebook and LinkedIn.
"""

import logging
import os
from typing import List, Optional
from datetime import datetime

from fastapi import APIRouter, HTTPException, status, Depends, Request, Query, Header
from fastapi.responses import RedirectResponse
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
from pydantic import BaseModel

from app.db.mongodb import get_database
from app.core.security import decode_token
from app.models.social_media import (
    ConnectedAccount,
    SocialPlatform,
    AccountStatus,
    SocialMediaQuota,
    PLAN_QUOTAS,
)
from app.services.oauth_service import get_oauth_service, OAuthService
from app.services.facebook_service import get_facebook_service, FacebookAPIError
from app.services.linkedin_service import get_linkedin_service, LinkedInAPIError
from app.services.analytics import analytics_service
from app.security.oauth_redirect import get_redirect_validator
from app.schemas import social as schemas
from app.schemas.social import PublishNowRequest, PublishResult, PublishNowResponse


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/social", tags=["Social Media"])


# ============================================================================
# Dependency: Get current user from JWT token
# ============================================================================

async def get_current_user(
    authorization: Optional[str] = Header(None, alias="Authorization"),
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
    """Get or create quota record for user, ensuring limits match current plan."""
    quota_doc = await db.social_media_quotas.find_one({"userId": ObjectId(user_id)})

    # Get current plan limits
    plan_limits = PLAN_QUOTAS.get(user_plan, PLAN_QUOTAS["free"])

    if quota_doc:
        # Check if limits need to be updated to match current plan
        needs_update = (
            quota_doc.get("maxConnectedAccounts") != plan_limits["max_connected_accounts"] or
            quota_doc.get("maxPostsPerMonth") != plan_limits["max_posts_per_month"] or
            quota_doc.get("maxAiImagesPerMonth") != plan_limits["max_ai_images_per_month"]
        )

        if needs_update:
            # Update limits to match current plan (use camelCase for MongoDB)
            await db.social_media_quotas.update_one(
                {"userId": ObjectId(user_id)},
                {"$set": {
                    "maxConnectedAccounts": plan_limits["max_connected_accounts"],
                    "maxPostsPerMonth": plan_limits["max_posts_per_month"],
                    "maxAiImagesPerMonth": plan_limits["max_ai_images_per_month"],
                }}
            )
            # Refresh the document
            quota_doc = await db.social_media_quotas.find_one({"userId": ObjectId(user_id)})

        return SocialMediaQuota(**quota_doc)

    # Create new quota based on plan
    quota = SocialMediaQuota(
        user_id=ObjectId(user_id),
        **plan_limits
    )

    result = await db.social_media_quotas.insert_one(quota.dict(by_alias=True, exclude={"id"}))
    quota.id = result.inserted_id

    return quota


async def increment_quota(
    user_id: str,
    counter_type: str,
    db: AsyncIOMotorDatabase,
) -> None:
    """Increment a quota counter for the user.

    Args:
        user_id: User ID to increment quota for
        counter_type: Type of counter ('posts', 'ai_images')
        db: Database instance
    """
    field_map = {
        "posts": "postsPublishedThisMonth",
        "ai_images": "aiImagesGeneratedThisMonth",
    }

    if counter_type not in field_map:
        raise ValueError(f"Invalid counter type: {counter_type}")

    field_name = field_map[counter_type]

    await db.social_media_quotas.update_one(
        {"userId": ObjectId(user_id)},
        {"$inc": {field_name: 1}}
    )
    logger.debug(f"Incremented {field_name} for user {user_id}")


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

    # Get user's actual plan from subscription
    subscription_doc = await db.subscriptions.find_one({
        "user_id": user["_id"],
        "status": {"$in": ["active", "pending"]}
    })

    # Use subscription plan_type if available, otherwise fall back to user.plan or "free"
    if subscription_doc and "plan_type" in subscription_doc:
        user_plan = subscription_doc["plan_type"]
    else:
        user_plan = user.get("plan", "free")

    # Check quota limits
    quota = await get_or_create_quota(str(user["_id"]), user_plan, db)

    if not quota.is_within_limit("accounts"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Account limit reached. Your plan allows {quota.max_connected_accounts} connected accounts."
        )

    # Get OAuth service
    oauth_service = get_oauth_service(db)

    # Get redirect validator
    redirect_validator = get_redirect_validator()

    # Use validated redirect URI (always use backend endpoint)
    redirect_uri = redirect_validator.get_default_redirect_uri(platform.lower())

    # Validate the redirect URI (defense in depth)
    if not redirect_validator.validate_redirect_uri(redirect_uri, platform.lower()):
        logger.error(f"Invalid redirect URI configuration for {platform}: {redirect_uri}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="OAuth configuration error"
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

    Returns available destinations for user to choose from.
    Implements "One Connection Action = One Billable Destination" principle.
    """
    # Validate platform
    if platform.lower() not in ["facebook", "linkedin"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported platform: {platform}"
        )

    oauth_service = get_oauth_service(db)
    redirect_validator = get_redirect_validator()

    # Use validated redirect URI
    redirect_uri = redirect_validator.get_default_redirect_uri(platform.lower())

    # Validate redirect URI
    if not redirect_validator.validate_redirect_uri(redirect_uri, platform.lower()):
        logger.error(f"Invalid redirect URI for {platform}: {redirect_uri}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="OAuth configuration error"
        )

    try:
        if platform.lower() == "linkedin":
            linkedin_service = get_linkedin_service(oauth_service)
            result = await linkedin_service.fetch_available_destinations(
                code, redirect_uri, state, str(user["_id"])
            )

            destinations = result["destinations"]

            # Store OAuth data temporarily (encrypted) for later use
            from app.schemas.social import AvailableDestination, AvailableDestinationsResponse

            response_destinations = [
                AvailableDestination(**dest) for dest in destinations
            ]

            # Encrypt and encode OAuth data for client
            import base64
            encrypted_token = oauth_service.encryption.encrypt_token(result["access_token"])

            oauth_data = {
                "access_token": base64.b64encode(encrypted_token.encode('utf-8')).decode('utf-8'),
                "expires_in": result["expires_in"],
            }

            logger.info(f"Fetched {len(destinations)} available LinkedIn destinations for user {user['_id']}")

            return AvailableDestinationsResponse(
                platform="linkedin",
                destinations=response_destinations,
                oauth_data=oauth_data,
            )

        elif platform.lower() == "facebook":
            # Facebook not yet updated - still uses old auto-connect flow
            facebook_service = get_facebook_service(oauth_service)
            accounts = await facebook_service.handle_oauth_callback(
                code, redirect_uri, state, str(user["_id"]), db
            )

            # Update quota
            quota = await get_or_create_quota(str(user["_id"]), user.get("plan", "free"), db)
            quota.increment_usage("accounts", len(accounts))

            await db.social_media_quotas.update_one(
                {"_id": quota.id},
                {"$set": quota.dict(by_alias=True, exclude={"id"})}
            )

            # Track social account connection
            for account in accounts:
                analytics_service.track(
                    user_id=str(user["_id"]),
                    event="social_account_connected",
                    properties={
                        "platform": "facebook",
                        "account_id": account.get("account_id"),
                        "account_type": account.get("account_type", "page"),
                        "oauth_success": True,
                        "connection_method": "auto_connect"
                    }
                )

            logger.info(f"Successfully connected {len(accounts)} facebook accounts for user {user['_id']}")

            return {
                "success": True,
                "accounts": accounts,
                "message": f"Successfully connected {len(accounts)} facebook account(s)"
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


@router.post("/choose-destination")
async def choose_destination(
    request: schemas.ChooseDestinationRequest,
    user=Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """
    Save a single chosen destination from OAuth flow.

    Implements "One Connection Action = One Billable Destination" principle.
    """
    try:
        # Check quota before connecting
        quota = await get_or_create_quota(str(user["_id"]), user.get("plan", "free"), db)

        if quota.usage.get("accounts", 0) >= quota.limits.get("accounts", 0):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You've reached your plan's limit for connected destinations. Please upgrade your plan."
            )

        oauth_service = get_oauth_service(db)

        # Decrypt OAuth data
        import base64
        encrypted_token = base64.b64decode(request.oauth_data["access_token"])
        access_token = oauth_service.encryption.decrypt_token(encrypted_token.decode())
        expires_in = request.oauth_data["expires_in"]

        if request.platform.lower() == "linkedin":
            linkedin_service = get_linkedin_service(oauth_service)

            # Re-fetch destinations to get full data for the chosen one
            # (We could also pass it from the frontend, but refetching ensures data integrity)
            user_profile = await linkedin_service.get_user_profile(access_token)
            person_id = user_profile["sub"]
            person_urn = f"urn:li:person:{person_id}"

            # Find the chosen destination
            destination_data = None

            if request.destination_id == person_id:
                # Chose personal profile
                destination_data = {
                    "id": person_id,
                    "name": user_profile.get("name", "LinkedIn Profile"),
                    "account_type": "profile",
                    "profile_image_url": user_profile.get("picture"),
                    "scopes": ["openid", "profile", "w_member_social"],
                    "author_urn": person_urn,
                }
            else:
                # Chose organization page
                orgs = await linkedin_service.get_organization_access_control(access_token, person_urn)

                for org in orgs:
                    org_urn = org.get("organization")
                    if not org_urn:
                        continue

                    org_id = org_urn.split(":")[-1]

                    if org_id == request.destination_id:
                        org_name = await linkedin_service.get_organization_name(access_token, org_id)
                        destination_data = {
                            "id": org_id,
                            "name": org_name,
                            "account_type": "page",
                            "scopes": ["w_organization_social"],
                            "author_urn": org_urn,
                        }
                        break

            if not destination_data:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid destination selected"
                )

            # Save the single chosen destination
            connected_account = await oauth_service.save_connected_account(
                user_id=str(user["_id"]),
                platform="linkedin",
                access_token=access_token,
                token_expires_in=expires_in,
                account_data=destination_data,
            )

            # Increment quota by exactly 1
            quota.increment_usage("accounts", 1)
            await db.social_media_quotas.update_one(
                {"_id": quota.id},
                {"$set": quota.dict(by_alias=True, exclude={"id"})}
            )

            # Track social account connection
            analytics_service.track(
                user_id=str(user["_id"]),
                event="social_account_connected",
                properties={
                    "platform": "linkedin",
                    "account_id": destination_data["id"],
                    "account_name": destination_data["name"],
                    "account_type": destination_data["account_type"],
                    "oauth_success": True,
                    "connection_method": "choose_destination"
                }
            )

            logger.info(f"Connected 1 LinkedIn destination ({destination_data['name']}) for user {user['_id']}")

            from app.schemas.social import ConnectedAccountResponse
            return ConnectedAccountResponse(
                id=str(connected_account.id),
                platform="linkedin",
                account_name=destination_data["name"],
                account_id=destination_data["id"],
                account_type=destination_data["account_type"],
                profile_image_url=destination_data.get("profile_image_url"),
                connected_at=connected_account.connected_at.isoformat(),
            )

        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Platform {request.platform} not supported for granular destination selection yet"
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error saving chosen destination: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save destination: {str(e)}"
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
    query = {
        "userId": user["_id"],
        "status": {"$ne": "revoked"}  # Exclude disconnected accounts
    }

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

        # Update quota - decrement account count
        quota = await get_or_create_quota(str(user["_id"]), user.get("plan", "free"), db)
        quota.increment_usage("accounts", -1)  # Decrement

        await db.social_media_quotas.update_one(
            {"userId": quota.user_id},
            {"$inc": {"connectedAccountsCount": -1}}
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
    # Get user's actual plan from subscription
    subscription_doc = await db.subscriptions.find_one({
        "user_id": user["_id"],
        "status": {"$in": ["active", "pending"]}
    })

    # Use subscription plan_type if available, otherwise fall back to user.plan or "free"
    if subscription_doc and "plan_type" in subscription_doc:
        user_plan = subscription_doc["plan_type"]
    else:
        user_plan = user.get("plan", "free")

    quota = await get_or_create_quota(str(user["_id"]), user_plan, db)

    return {
        "plan": user_plan,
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


# ============================================================================
# Immediate Publishing Endpoint
# ============================================================================


@router.post("/publish", response_model=PublishNowResponse, status_code=status.HTTP_201_CREATED)
async def publish_now(
    data: PublishNowRequest,
    user=Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """
    Publish content immediately to one or more social media accounts.

    This endpoint:
    1. Validates account ownership
    2. Checks user's publishing quota
    3. Publishes to each account (LinkedIn only for now)
    4. Increments quota counter for successful publishes
    5. Returns detailed results for each account

    Args:
        data: Publishing request with content and account IDs

    Returns:
        Results for each account with success/failure status

    Raises:
        400: If account IDs are invalid or not owned by user
        429: If user has exceeded their publishing quota
        500: If all publishes fail
    """
    try:
        # Get OAuth service
        oauth_service = get_oauth_service(db)

        # Validate account ownership and fetch accounts
        account_ids = [ObjectId(acc_id) for acc_id in data.account_ids]
        accounts_cursor = db.social_accounts.find({
            "_id": {"$in": account_ids},
            "user_id": user["_id"]
        })
        accounts = await accounts_cursor.to_list(length=len(account_ids))

        if len(accounts) != len(account_ids):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="One or more accounts not found or not owned by user"
            )

        # Check quota - verify user hasn't exceeded monthly limit
        quota = await get_or_create_quota(str(user["_id"]), user.get("plan", "free"), db)
        if not quota.is_within_limit("posts"):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Monthly post quota exceeded ({quota.posts_published_this_month}/{quota.max_posts_per_month})"
            )

        # Check if publishing would exceed quota
        potential_publishes = quota.posts_published_this_month + len(accounts)
        if potential_publishes > quota.max_posts_per_month:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Publishing to {len(accounts)} accounts would exceed quota "
                       f"({potential_publishes}/{quota.max_posts_per_month})"
            )

        # Get LinkedIn and Facebook services
        linkedin_service = get_linkedin_service(oauth_service)
        facebook_service = get_facebook_service(oauth_service)

        # Publish to each account
        results = []
        success_count = 0
        failure_count = 0

        for account in accounts:
            account_id_str = str(account["_id"])
            platform = account["platform"]
            account_name = account.get("account_name", "Unknown")

            try:
                if platform == "linkedin":
                    # Get decrypted access token
                    access_token = oauth_service.decrypt_token(account["encrypted_access_token"])
                    author_urn = account.get("author_urn")

                    if not author_urn:
                        raise ValueError("Account missing author_urn")

                    # Publish via LinkedIn service
                    publish_result = await linkedin_service.publish_ugc_post(
                        access_token=access_token,
                        author_urn=author_urn,
                        text=data.content,
                        link_url=data.link_url,
                        link_title=data.link_title,
                        link_description=data.link_description,
                        image_url=data.image_url,
                    )

                    # Increment quota for successful publish
                    await increment_quota(str(user["_id"]), "posts", db)

                    # Track post published event
                    analytics_service.track(
                        user_id=str(user["_id"]),
                        event="post_published",
                        properties={
                            "platform": "linkedin",
                            "account_id": account_id_str,
                            "account_name": account_name,
                            "platform_post_id": publish_result["id"],
                            "scheduled": False,
                            "content_length": len(data.content),
                            "has_link": data.link_url is not None,
                            "has_image": data.image_url is not None
                        }
                    )

                    results.append(PublishResult(
                        account_id=account_id_str,
                        platform=platform,
                        account_name=account_name,
                        success=True,
                        platform_post_id=publish_result["id"],
                        post_url=publish_result["post_url"],
                    ))
                    success_count += 1
                    logger.info(f"Published to LinkedIn account {account_id_str}: {publish_result['id']}")

                elif platform == "facebook":
                    # Decrypt the Facebook page access token
                    page_access_token = oauth_service.decrypt_token(account["encrypted_access_token"])
                    page_id = account.get("account_id")

                    if not page_id:
                        results.append(PublishResult(
                            account_id=account_id_str,
                            platform=platform,
                            account_name=account_name,
                            success=False,
                            error_message="Facebook page ID not found"
                        ))
                        failure_count += 1
                        continue

                    # Publish to Facebook Page
                    publish_result = await facebook_service.publish_post(
                        page_id=page_id,
                        page_access_token=page_access_token,
                        message=data.content,
                        link=data.link_url,
                    )

                    # Increment quota on success
                    await increment_quota(db, quota, user.id)

                    # Track post published event
                    analytics_service.track(
                        user_id=str(user["_id"]),
                        event="post_published",
                        properties={
                            "platform": "facebook",
                            "account_id": account_id_str,
                            "account_name": account_name,
                            "platform_post_id": publish_result["id"],
                            "scheduled": False,
                            "content_length": len(data.content),
                            "has_link": data.link_url is not None
                        }
                    )

                    results.append(PublishResult(
                        account_id=account_id_str,
                        platform=platform,
                        account_name=account_name,
                        success=True,
                        platform_post_id=publish_result["id"],
                        post_url=publish_result.get("post_url", f"https://www.facebook.com/{publish_result['id']}"),
                    ))
                    success_count += 1
                    logger.info(f"Published to Facebook page {account_id_str}: {publish_result['id']}")

                else:
                    results.append(PublishResult(
                        account_id=account_id_str,
                        platform=platform,
                        account_name=account_name,
                        success=False,
                        error_message=f"Unknown platform: {platform}"
                    ))
                    failure_count += 1

            except LinkedInAPIError as e:
                logger.error(f"LinkedIn API error for account {account_id_str}: {e}")
                results.append(PublishResult(
                    account_id=account_id_str,
                    platform=platform,
                    account_name=account_name,
                    success=False,
                    error_message=f"LinkedIn error: {str(e)}"
                ))
                failure_count += 1

            except FacebookAPIError as e:
                logger.error(f"Facebook API error for account {account_id_str}: {e}")
                results.append(PublishResult(
                    account_id=account_id_str,
                    platform=platform,
                    account_name=account_name,
                    success=False,
                    error_message=f"Facebook error: {str(e)}"
                ))
                failure_count += 1

            except Exception as e:
                logger.error(f"Error publishing to account {account_id_str}: {e}")
                results.append(PublishResult(
                    account_id=account_id_str,
                    platform=platform,
                    account_name=account_name,
                    success=False,
                    error_message=str(e)
                ))
                failure_count += 1

        # Log summary
        logger.info(f"Publishing complete: {success_count} succeeded, {failure_count} failed")

        # Return results (even if some failed)
        return PublishNowResponse(
            results=results,
            success_count=success_count,
            failure_count=failure_count
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in publish_now endpoint: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to publish: {str(e)}"
        )


# ============================================================================
# Scheduled Post Publishing Endpoints
# ============================================================================

from app.models.scheduled_post import (
    ScheduledPost,
    ScheduledPostCreate,
    ScheduledPostUpdate,
    ScheduledPostResponse,
    PublishStatus,
)


@router.post("/schedule", status_code=status.HTTP_201_CREATED)
async def create_scheduled_post(
    data: ScheduledPostCreate,
    user=Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """
    Schedule a post for publication to social media accounts.

    Args:
        data: Post content, account IDs, and scheduled time

    Returns:
        The created scheduled post with ID

    Raises:
        400: If scheduled time is in the past
        400: If account IDs are invalid or not owned by user
        429: If user has exceeded their publishing quota
    """
    try:
        # Validate scheduled time is in the future
        if data.scheduled_for <= datetime.utcnow():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Scheduled time must be in the future"
            )

        # Validate account ownership
        account_ids = [ObjectId(acc_id) for acc_id in data.account_ids]
        accounts_cursor = db.social_accounts.find({
            "_id": {"$in": account_ids},
            "user_id": user["_id"]
        })
        accounts = await accounts_cursor.to_list(length=len(account_ids))

        if len(accounts) != len(account_ids):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="One or more accounts not found or not owned by user"
            )

        # Check quota (posts published this month)
        quota = await get_or_create_quota(str(user["_id"]), user.get("plan", "free"), db)
        if not quota.is_within_limit("posts"):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Monthly post quota exceeded ({quota.posts_published_this_month}/{quota.max_posts_per_month})"
            )

        # Create scheduled post
        scheduled_post = ScheduledPost(
            user_id=user["_id"],
            post_id=ObjectId(data.post_id) if data.post_id else None,
            content=data.content,
            profile_id=data.profile_id,
            account_ids=data.account_ids,
            scheduled_for=data.scheduled_for,
            status=PublishStatus.SCHEDULED,
        )

        result = await db.scheduled_posts.insert_one(scheduled_post.model_dump(by_alias=True, exclude={"id"}))
        scheduled_post.id = result.inserted_id

        # Track post scheduled event
        advance_seconds = (data.scheduled_for - datetime.utcnow()).total_seconds()
        analytics_service.track(
            user_id=str(user["_id"]),
            event="post_scheduled",
            properties={
                "scheduled_post_id": str(result.inserted_id),
                "platforms": list(set([acc["platform"] for acc in accounts])),
                "accounts_count": len(accounts),
                "scheduled_for": data.scheduled_for.isoformat(),
                "advance_days": advance_seconds / 86400,  # Convert to days
                "content_length": len(data.content),
                "has_profile": data.profile_id is not None,
                "has_post_id": data.post_id is not None
            }
        )

        logger.info(f"Created scheduled post {result.inserted_id} for user {user['_id']}")

        # Return response with account details
        response_data = scheduled_post.model_dump(by_alias=True)
        response_data["id"] = str(response_data.pop("_id"))
        response_data["accounts"] = [
            {
                "id": str(acc["_id"]),
                "platform": acc["platform"],
                "account_name": acc.get("account_name", "Unknown"),
                "profile_image_url": acc.get("profile_image_url"),
            }
            for acc in accounts
        ]

        return response_data

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating scheduled post: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create scheduled post"
        )


@router.get("/schedule")
async def list_scheduled_posts(
    status_filter: Optional[str] = Query(None, alias="status"),
    platform: Optional[str] = Query(None),
    date_from: Optional[datetime] = Query(None, alias="dateFrom"),
    date_to: Optional[datetime] = Query(None, alias="dateTo"),
    user=Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """
    List scheduled posts for the current user.

    Query params:
        status: Filter by status (scheduled, published, failed, cancelled)
        platform: Filter by platform (facebook, linkedin)
        dateFrom: Filter posts scheduled after this date
        dateTo: Filter posts scheduled before this date

    Returns:
        List of scheduled posts with account details
    """
    try:
        # Build query
        query = {"user_id": user["_id"]}

        # By default, exclude cancelled posts unless explicitly requested
        if status_filter:
            query["status"] = status_filter
        else:
            # Hide cancelled posts by default
            query["status"] = {"$ne": PublishStatus.CANCELLED}

        if date_from or date_to:
            query["scheduled_for"] = {}
            if date_from:
                query["scheduled_for"]["$gte"] = date_from
            if date_to:
                query["scheduled_for"]["$lte"] = date_to

        # Get scheduled posts
        cursor = db.scheduled_posts.find(query).sort("scheduled_for", 1)
        scheduled_posts = await cursor.to_list(length=1000)

        # If platform filter, need to filter by accounts
        if platform:
            filtered_posts = []
            for post in scheduled_posts:
                # Get accounts for this post
                account_ids = [ObjectId(acc_id) for acc_id in post["account_ids"]]
                accounts_cursor = db.social_accounts.find({
                    "_id": {"$in": account_ids},
                    "platform": platform
                })
                platform_accounts = await accounts_cursor.to_list(length=100)

                if platform_accounts:
                    filtered_posts.append(post)

            scheduled_posts = filtered_posts

        # Populate account details
        result = []
        for post in scheduled_posts:
            account_ids = [ObjectId(acc_id) for acc_id in post["account_ids"]]
            accounts_cursor = db.social_accounts.find({"_id": {"$in": account_ids}})
            accounts = await accounts_cursor.to_list(length=100)

            post_data = {
                "id": str(post["_id"]),
                "content": post["content"],
                "postId": str(post["post_id"]) if post.get("post_id") else None,
                "profileId": post.get("profile_id"),
                "accountIds": post["account_ids"],
                "accounts": [
                    {
                        "id": str(acc["_id"]),
                "platform": acc["platform"],
                        "account_name": acc.get("account_name", "Unknown"),
                        "profile_image_url": acc.get("profile_image_url"),
                    }
                    for acc in accounts
                ],
                "scheduledFor": post["scheduled_for"].isoformat() if post["scheduled_for"].tzinfo else post["scheduled_for"].isoformat() + 'Z',
                "status": post["status"],
                "publishResults": post.get("publish_results", []),
                "createdAt": post["created_at"].isoformat() if post["created_at"].tzinfo else post["created_at"].isoformat() + 'Z',
                "updatedAt": post["updated_at"].isoformat() if post["updated_at"].tzinfo else post["updated_at"].isoformat() + 'Z',
                "publishedAt": (post["published_at"].isoformat() if post["published_at"].tzinfo else post["published_at"].isoformat() + 'Z') if post.get("published_at") else None,
                "cancelledAt": (post["cancelled_at"].isoformat() if post["cancelled_at"].tzinfo else post["cancelled_at"].isoformat() + 'Z') if post.get("cancelled_at") else None,
                "errorMessage": post.get("error_message"),
            }
            result.append(post_data)

        return result

    except Exception as e:
        logger.error(f"Error listing scheduled posts: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list scheduled posts"
        )


@router.get("/schedule/{post_id}")
async def get_scheduled_post(
    post_id: str,
    user=Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Get a specific scheduled post by ID."""
    try:
        post = await db.scheduled_posts.find_one({
            "_id": ObjectId(post_id),
            "user_id": user["_id"]
        })

        if not post:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Scheduled post not found"
            )

        # Populate account details
        account_ids = [ObjectId(acc_id) for acc_id in post["account_ids"]]
        accounts_cursor = db.social_accounts.find({"_id": {"$in": account_ids}})
        accounts = await accounts_cursor.to_list(length=100)

        return {
            "id": str(post["_id"]),
            "content": post["content"],
            "postId": str(post["post_id"]) if post.get("post_id") else None,
            "profileId": post.get("profile_id"),
            "accountIds": post["account_ids"],
            "accounts": [
                {
                    "id": str(acc["_id"]),
                    "platform": acc["platform"],
                    "account_name": acc.get("account_name", "Unknown"),
                    "profile_image_url": acc.get("profile_image_url"),
                }
                for acc in accounts
            ],
            "scheduledFor": post["scheduled_for"].isoformat(),
            "status": post["status"],
            "publishResults": post.get("publish_results", []),
            "createdAt": post["created_at"].isoformat(),
            "updatedAt": post["updated_at"].isoformat(),
            "publishedAt": post["published_at"].isoformat() if post.get("published_at") else None,
            "cancelledAt": post["cancelled_at"].isoformat() if post.get("cancelled_at") else None,
            "errorMessage": post.get("error_message"),
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting scheduled post {post_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get scheduled post"
        )


@router.put("/schedule/{post_id}")
async def update_scheduled_post(
    post_id: str,
    data: ScheduledPostUpdate,
    user=Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """
    Update a scheduled post (reschedule or modify content).

    Only allowed if the post status is SCHEDULED (not yet published or in progress).
    """
    try:
        # Get existing post
        post = await db.scheduled_posts.find_one({
            "_id": ObjectId(post_id),
            "user_id": user["_id"]
        })

        if not post:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Scheduled post not found"
            )

        # Only allow updates if status is SCHEDULED
        if post["status"] != PublishStatus.SCHEDULED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot update post with status '{post['status']}'. Only scheduled posts can be updated."
            )

        # Build update document
        update_doc = {"updated_at": datetime.utcnow()}

        if data.content is not None:
            logger.info(f"Updating content: {data.content[:50]}...")
            update_doc["content"] = data.content

        if data.account_ids is not None:
            logger.info(f"Updating account_ids: {data.account_ids}")
            # Validate account ownership
            account_ids = [ObjectId(acc_id) for acc_id in data.account_ids]
            accounts_cursor = db.social_accounts.find({
                "_id": {"$in": account_ids},
                "user_id": user["_id"]
            })
            accounts = await accounts_cursor.to_list(length=len(account_ids))

            if len(accounts) != len(account_ids):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="One or more accounts not found or not owned by user"
                )

            update_doc["account_ids"] = data.account_ids

        if data.scheduled_for is not None:
            logger.info(f"Updating scheduled_for: {data.scheduled_for}")
            # Validate scheduled time is in the future
            # Make both datetimes timezone-aware for comparison
            scheduled_time = data.scheduled_for.replace(tzinfo=None) if data.scheduled_for.tzinfo else data.scheduled_for
            current_time = datetime.utcnow()

            if scheduled_time <= current_time:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Scheduled time must be in the future"
                )
            update_doc["scheduled_for"] = data.scheduled_for

        logger.info(f"Final update_doc: {update_doc}")

        # Update post
        result = await db.scheduled_posts.update_one(
            {"_id": ObjectId(post_id)},
            {"$set": update_doc}
        )

        if result.modified_count == 0:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update scheduled post"
            )

        logger.info(f"Updated scheduled post {post_id}")

        # Return updated post
        updated_post = await db.scheduled_posts.find_one({"_id": ObjectId(post_id)})

        # Populate account details
        account_ids = [ObjectId(acc_id) for acc_id in updated_post["account_ids"]]
        accounts_cursor = db.social_accounts.find({"_id": {"$in": account_ids}})
        accounts = await accounts_cursor.to_list(length=100)

        return {
            "id": str(updated_post["_id"]),
            "content": updated_post["content"],
            "postId": str(updated_post["post_id"]) if updated_post.get("post_id") else None,
            "profileId": updated_post.get("profile_id"),
            "accountIds": updated_post["account_ids"],
            "accounts": [
                {
                    "id": str(acc["_id"]),
                    "platform": acc["platform"],
                    "account_name": acc.get("account_name", "Unknown"),
                    "profile_image_url": acc.get("profile_image_url"),
                }
                for acc in accounts
            ],
            "scheduledFor": updated_post["scheduled_for"].isoformat(),
            "status": updated_post["status"],
            "publishResults": updated_post.get("publish_results", []),
            "createdAt": updated_post["created_at"].isoformat(),
            "updatedAt": updated_post["updated_at"].isoformat(),
            "publishedAt": updated_post["published_at"].isoformat() if updated_post.get("published_at") else None,
            "cancelledAt": updated_post["cancelled_at"].isoformat() if updated_post.get("cancelled_at") else None,
            "errorMessage": updated_post.get("error_message"),
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating scheduled post {post_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update scheduled post"
        )


@router.delete("/schedule/{post_id}")
async def cancel_scheduled_post(
    post_id: str,
    user=Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """
    Cancel a scheduled post.

    Only allowed if the post status is SCHEDULED (not yet published or in progress).
    """
    try:
        # Get existing post
        post = await db.scheduled_posts.find_one({
            "_id": ObjectId(post_id),
            "user_id": user["_id"]
        })

        if not post:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Scheduled post not found"
            )

        # Only allow cancellation if status is SCHEDULED
        if post["status"] != PublishStatus.SCHEDULED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot cancel post with status '{post['status']}'. Only scheduled posts can be cancelled."
            )

        # Update status to CANCELLED
        result = await db.scheduled_posts.update_one(
            {"_id": ObjectId(post_id)},
            {
                "$set": {
                    "status": PublishStatus.CANCELLED,
                    "cancelled_at": datetime.utcnow(),
                    "updated_at": datetime.utcnow()
                }
            }
        )

        if result.modified_count == 0:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to cancel scheduled post"
            )

        logger.info(f"Cancelled scheduled post {post_id}")

        return {"success": True, "message": "Scheduled post cancelled successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cancelling scheduled post {post_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to cancel scheduled post"
        )
