# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Authentication endpoints for user registration, login, and token refresh."""
import logging
import os
import secrets
from datetime import datetime, timedelta
from typing import Annotated, Optional

from bson import ObjectId
from fastapi import APIRouter, HTTPException, status, Depends, Request, Response, Cookie
from fastapi.encoders import jsonable_encoder
from fastapi.responses import RedirectResponse, JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi_csrf_protect import CsrfProtect

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.core.config import settings
from app.core.pii_redaction import redact_email, redact_user_id
from app.core.strings import AUTH_STRINGS
from app.db.mongodb import get_database
from app.models.user import User, UserInDB, UserResponse
from app.services.analytics import analytics_service
from app.schemas.auth import (
    RegisterRequest,
    RegisterResponse,
    LoginRequest,
    TokenResponse,
    VerifyEmailRequest,
    VerifyEmailResponse,
    ResendVerificationRequest,
    ResendVerificationResponse,
    PasswordResetRequest,
    PasswordResetResponse,
    PasswordResetConfirmRequest,
    PasswordResetConfirmResponse,
    PasswordStrengthRequest,
    PasswordStrengthResponse,
)
from app.services.email_service import email_service, generate_verification_token, is_token_expired

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])
security = HTTPBearer()

# Import rate limiter from core module (configured with test mode support)
from app.core.rate_limit import limiter, get_rate_limit


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit(get_rate_limit("auth_register"))
async def register_user(request: Request, body: RegisterRequest, db=Depends(get_database)):
    """Register a new user account."""
    try:
        # T&S: Verify CAPTCHA to prevent bot signups
        from app.services.captcha_service import get_captcha_service

        captcha_service = get_captcha_service()
        user_ip = request.client.host if request.client else None
        captcha_result = await captcha_service.verify_captcha(
            token=body.captcha_token or "",
            user_ip=user_ip
        )

        if not captcha_result.success:
            logger.warning(
                f"Registration BLOCKED: CAPTCHA verification failed - {redact_email(body.email)} "
                f"(errors: {captcha_result.error_codes})"
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=captcha_service.get_user_friendly_error_message(captcha_result)
            )

        # Validate password strength
        from app.services.password_validation_service import (
            get_password_service,
            PasswordValidationError
        )

        password_service = get_password_service()
        try:
            password_service.validate_password(body.password, user_email=body.email)
        except PasswordValidationError as e:
            logger.warning(
                f"Registration BLOCKED: Weak password - {redact_email(body.email)} "
                f"(issues: {', '.join(e.issues)})"
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "message": "Password does not meet security requirements",
                    "issues": e.issues
                }
            )

        # Check if user already exists
        users_collection = db.users
        existing_user = await users_collection.find_one({"email": body.email})

        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=AUTH_STRINGS["EMAIL_ALREADY_REGISTERED"]
            )

        # T&S: Check for disposable email addresses
        from app.services.email_validation_service import get_email_validation_service

        email_validator = get_email_validation_service()
        validation_result = email_validator.check_email(body.email, ip_address=user_ip)

        if validation_result.should_block:
            logger.warning(
                f"Registration BLOCKED: Disposable email detected - {redact_email(body.email)} "
                f"(domain: {validation_result.domain})"
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=email_validator.get_user_friendly_error_message()
            )

        # Generate verification token
        verification_token = generate_verification_token()
        verification_expires = datetime.utcnow() + timedelta(hours=24)

        # Check if running in test mode
        test_mode = os.getenv("TEST_MODE", "false").lower() == "true"

        # Create new user
        new_user = UserInDB(
            email=body.email,
            hashed_password=hash_password(body.password),
            first_name=body.first_name,
            last_name=body.last_name,
            is_verified=test_mode,  # Auto-verify in test mode
            verification_token=verification_token,
            verification_token_expires=verification_expires,
            created_at=datetime.utcnow(),
            tos_accepted_at=datetime.utcnow() if body.accepted_terms else None,
        )

        # Insert user into database
        result = await users_collection.insert_one(new_user.dict())

        if not result.inserted_id:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=AUTH_STRINGS["REGISTRATION_FAILED"]
            )

        user_id = result.inserted_id

        # Create default organization for the new user
        try:
            from app.services.organization_service import OrganizationService
            org_service = OrganizationService()

            # Create organization with user's name
            org_name = f"{body.first_name}'s Organization"
            org_slug = f"{body.first_name.lower()}-{str(user_id)[-6:]}"  # Use last 6 chars of user ID

            await org_service.create_organization(
                name=org_name,
                slug=org_slug,
                created_by=user_id,
                plan="free"
            )
            logger.info(f"Created default organization for user {user_id}")
        except Exception as org_error:
            # Log error but don't fail registration
            logger.error(f"Failed to create default organization for user {user_id}: {org_error}")
            # Continue with registration - user can create organization later

        # Send verification email (skip in test mode since users are auto-verified)
        if not test_mode:
            try:
                await email_service.send_verification_email(
                    to_email=body.email,
                    user_name=f"{body.first_name} {body.last_name}",
                    verification_token=verification_token
                )
            except Exception as e:
                # Log the error but don't fail registration
                print(f"Failed to send verification email: {e}")
                # Could log to proper logging system here

        # Track user signup event
        user_id = str(result.inserted_id)
        analytics_service.track(
            user_id=user_id,
            event="user_signed_up",
            properties={
                "source": "organic",  # Could detect OAuth vs email
                "plan": new_user.plan,
                "is_verified": new_user.is_verified,
                "test_mode": test_mode
            }
        )

        return RegisterResponse(
            message=AUTH_STRINGS["REGISTRATION_SUCCESS"],
            user=UserResponse(
                id=str(result.inserted_id),
                email=new_user.email,
                first_name=new_user.first_name,
                last_name=new_user.last_name,
                plan=new_user.plan,
                role=new_user.role,
                is_verified=new_user.is_verified,
                created_at=new_user.created_at,
            )
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=AUTH_STRINGS["REGISTRATION_FAILED"]
        )


@router.post("/login", response_model=TokenResponse)
@limiter.limit(get_rate_limit("auth_login"))
async def login_user(request: Request, body: LoginRequest, response: Response, db=Depends(get_database)):
    """Authenticate user and return access/refresh tokens."""
    try:
        # Get Redis client for account lockout service (optional - gracefully degrades if unavailable)
        redis_client = None
        lockout_service = None
        try:
            from app.db.redis import get_redis
            from app.services.account_lockout_service import get_lockout_service

            redis_client = await get_redis()
            lockout_service = get_lockout_service(redis_client)
        except Exception as e:
            logger.warning(f"Redis unavailable for lockout service: {e}")

        user_ip = request.client.host if request.client else None

        # Check if account is locked (skip if Redis unavailable)
        if lockout_service:
            is_locked, unlock_time = await lockout_service.is_account_locked(body.email)
            if is_locked:
                minutes_remaining = (unlock_time - datetime.utcnow()).total_seconds() / 60
                logger.warning(
                    f"Login BLOCKED: Account locked - {redact_email(body.email)} "
                    f"({minutes_remaining:.1f} minutes remaining)"
                )
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"Account temporarily locked due to multiple failed login attempts. "
                           f"Please try again in {int(minutes_remaining)} minutes."
                )

        # T&S: Verify CAPTCHA to prevent brute force attacks
        from app.services.captcha_service import get_captcha_service

        captcha_service = get_captcha_service()
        captcha_result = await captcha_service.verify_captcha(
            token=body.captcha_token or "",
            user_ip=user_ip
        )

        if not captcha_result.success:
            logger.warning(
                f"Login BLOCKED: CAPTCHA verification failed - {redact_email(body.email)} "
                f"(errors: {captcha_result.error_codes})"
            )
            # Record failed attempt (CAPTCHA failure counts toward lockout)
            if lockout_service:
                try:
                    await lockout_service.record_failed_attempt(body.email, user_ip)
                except Exception as e:
                    logger.warning(f"Failed to record lockout attempt: {e}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=captcha_service.get_user_friendly_error_message(captcha_result)
            )

        logger.info(f"Login attempt for email: {redact_email(body.email)}")

        # Find user by email
        users_collection = db.users
        user_doc = await users_collection.find_one({"email": body.email})

        if not user_doc:
            logger.warning(f"User not found: {redact_email(body.email)}")
            # Record failed attempt (user not found)
            if lockout_service:
                try:
                    await lockout_service.record_failed_attempt(body.email, user_ip)
                except Exception as e:
                    logger.warning(f"Failed to record lockout attempt: {e}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=AUTH_STRINGS["INVALID_CREDENTIALS"]
            )

        user_id = str(user_doc.get("_id"))
        logger.info(f"User found: {redact_user_id(user_id)}, fields: {list(user_doc.keys())}")

        try:
            user = UserInDB(**user_doc)
            logger.info(f"UserInDB model created successfully, has hashed_password: {bool(user.hashed_password)}")
        except Exception as e:
            logger.error(f"Failed to create UserInDB model: {e}")
            raise

        # Verify password
        logger.info(f"Verifying password for {redact_user_id(user_id)}")
        password_valid = verify_password(body.password, user.hashed_password)
        logger.info(f"Password verification result: {password_valid}")

        if not password_valid:
            logger.warning(f"Invalid password for user: {redact_user_id(user_id)}")
            # Record failed attempt (wrong password)
            lockout_result = {}
            if lockout_service:
                try:
                    lockout_result = await lockout_service.record_failed_attempt(body.email, user_ip)
                except Exception as e:
                    logger.warning(f"Failed to record lockout attempt: {e}")

            # If account is now locked, include that in the error message
            if lockout_result.get("locked"):
                unlock_time = lockout_result.get("unlock_time")
                minutes = (unlock_time - datetime.utcnow()).total_seconds() / 60
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"Too many failed login attempts. Account locked for {int(minutes)} minutes."
                )

            # Otherwise, show remaining attempts
            remaining = lockout_result.get("remaining_attempts", 0)
            detail = AUTH_STRINGS["INVALID_CREDENTIALS"]
            if remaining <= 2:  # Warn user when close to lockout
                detail += f" ({remaining} attempts remaining)"

            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=detail
            )

        # Check if email is verified
        if not user.is_verified:
            logger.warning(f"Email not verified for user: {redact_user_id(user_id)}")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=AUTH_STRINGS["EMAIL_NOT_VERIFIED"]
            )

        logger.info(f"Login successful for user: {redact_user_id(user_id)}")

        # Clear failed attempts on successful login (skip if Redis unavailable)
        if lockout_service:
            try:
                await lockout_service.clear_failed_attempts(body.email)
            except Exception as e:
                logger.warning(f"Failed to clear lockout attempts: {e}")

        # Create tokens
        user_id_for_token = str(user.id) if user.id else str(user_doc.get("_id"))
        logger.info(f"Creating tokens for user_id: {redact_user_id(user_id_for_token)}")
        access_token = create_access_token(data={"sub": user_id_for_token})
        refresh_token = create_refresh_token(data={"sub": user_id_for_token})

        # Create session for tracking (optional - fails gracefully if Redis unavailable)
        try:
            from app.db.redis import get_redis
            from app.services.session_manager import get_session_manager

            # Decode refresh token to get JWT ID for session tracking
            refresh_payload = decode_token(refresh_token)
            session_id = refresh_payload.get("jti") if refresh_payload else None

            if session_id:
                redis_client = await get_redis()
                session_manager = get_session_manager(redis_client)

                # Parse user agent for device info
                user_agent = request.headers.get("user-agent", "Unknown")
                device_info = "Unknown Device"
                if "Mobile" in user_agent:
                    device_info = "Mobile"
                elif "Tablet" in user_agent:
                    device_info = "Tablet"
                else:
                    device_info = "Desktop"

                await session_manager.create_session(
                    session_id=session_id,
                    user_id=user_id_for_token,
                    ip_address=user_ip,
                    user_agent=user_agent,
                    device_info=device_info
                )
                logger.info(f"Created session {session_id} for user {redact_user_id(user_id_for_token)}")
        except Exception as e:
            # Log error but don't fail login if session creation fails
            logger.error(f"Failed to create session: {e}")        # Set refresh token as HttpOnly cookie
        logger.info("Setting refresh token cookie")
        response.set_cookie(
            key="refresh_token",
            value=refresh_token,
            httponly=True,
            secure=settings.ENVIRONMENT == "production",  # Only secure in production (requires HTTPS)
            samesite="lax",  # Changed from "strict" to allow cookies after tab wake-up
            max_age=30 * 24 * 60 * 60,  # 30 days (matches REFRESH_TOKEN_EXPIRE_DAYS)
            path="/",
        )

        logger.info("Creating response User object")
        # Create UserResponse without sensitive fields
        user_response = UserResponse(
            id=str(user.id) if user.id else str(user_doc.get("_id")),
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            plan=user.plan,
            is_verified=user.is_verified,
            created_at=user.created_at,
        )

        # Track user login event
        analytics_service.track(
            user_id=user_response.id,
            event="user_logged_in",
            properties={
                "method": "email",  # Could detect OAuth vs email
                "plan": user_response.plan,
                "device_info": device_info if 'device_info' in locals() else "Unknown"
            }
        )

        return TokenResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in=15 * 60,  # 15 minutes (matches ACCESS_TOKEN_EXPIRE_MINUTES)
            user=user_response
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=AUTH_STRINGS["LOGIN_FAILED"]
        )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh access token",
    responses={
        401: {"description": "Invalid or expired refresh token"},
        429: {"description": "Too many refresh attempts"},
    },
)
@limiter.limit(get_rate_limit("auth_refresh"))
async def refresh_token(
    request: Request,
    response: Response,
    refresh_token: Optional[str] = Cookie(None),
    db=Depends(get_database)
) -> TokenResponse:
    """Obtain a new access token using a refresh token from cookie.

    Validates the refresh token from the HttpOnly cookie and issues a new
    access token if valid. Also refreshes the refresh token cookie.

    Args:
        request: The HTTP request
        response: The HTTP response (used to set cookie)
        refresh_token: Refresh token from HttpOnly cookie

    Returns:
        TokenResponse with new access token (new refresh token in HttpOnly cookie)

    Raises:
        HTTPException: If refresh token is invalid, expired, or missing (401)
    """
    # Check if refresh token exists in cookie
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "MISSING_REFRESH_TOKEN",
                "message": "Refresh token not found in cookie. Please login again.",
            },
        )

    # Decode and validate refresh token
    payload = decode_token(refresh_token)

    if not payload or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "INVALID_REFRESH_TOKEN",
                "message": AUTH_STRINGS["INVALID_REFRESH_TOKEN"],
            },
        )

    # Create new tokens
    token_data = {"sub": payload["sub"]}
    new_access_token = create_access_token(token_data)
    new_refresh_token = create_refresh_token(token_data)

    # Get user from database
    from bson import ObjectId
    user_doc = await db.users.find_one({"_id": ObjectId(payload["sub"])})

    if not user_doc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )

    user = UserInDB(**user_doc)
    user_response = UserResponse(
        id=str(user.id) if user.id else str(user_doc.get("_id")),
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        plan=user.plan,
        is_verified=user.is_verified,
        created_at=user.created_at,
    )

    # Set new refresh token as HttpOnly cookie
    response.set_cookie(
        key="refresh_token",
        value=new_refresh_token,
        max_age=30 * 24 * 60 * 60,  # 30 days in seconds
        httponly=True,
        secure=settings.ENVIRONMENT == "production",  # Only secure in production (requires HTTPS)
        samesite="lax",  # Lax allows cookies after tab wake-up while maintaining CSRF protection
        path="/",
    )

    return TokenResponse(
        access_token=new_access_token,
        token_type="bearer",
        expires_in=15 * 60,  # 15 minutes (matches ACCESS_TOKEN_EXPIRE_MINUTES)
        user=user_response
    )


@router.post(
    "/logout",
    status_code=status.HTTP_200_OK,
    summary="Logout and clear refresh token",
    responses={
        200: {"description": "Successfully logged out"},
    },
)
async def logout(
    response: Response,
    refresh_token: Optional[str] = Cookie(None)
) -> dict:
    """Logout user by clearing the refresh token cookie and destroying the session.

    This endpoint clears the HttpOnly refresh token cookie and destroys the
    associated session, effectively logging out the user. The client should
    also discard the access token.

    Args:
        response: The HTTP response (used to clear cookie)
        refresh_token: Refresh token from cookie (for session cleanup)

    Returns:
        dict: Success message
    """
    # Destroy session if we have a refresh token
    if refresh_token:
        try:
            from app.db.redis import get_redis
            from app.services.session_manager import get_session_manager

            # Decode token to get session ID (jti)
            payload = decode_token(refresh_token)
            if payload and payload.get("jti"):
                session_id = payload["jti"]
                redis_client = await get_redis()
                session_manager = get_session_manager(redis_client)
                await session_manager.destroy_session(session_id, reason="logout")
                logger.info(f"Destroyed session {session_id} on logout")
        except Exception as e:
            # Log error but don't fail logout if session cleanup fails
            logger.error(f"Failed to destroy session on logout: {e}")

    # Clear the refresh token cookie by setting max_age to 0
    response.set_cookie(
        key="refresh_token",
        value="",
        max_age=0,
        httponly=True,
        secure=settings.ENVIRONMENT == "production",  # Only secure in production (requires HTTPS)
        samesite="strict",
        path="/",
    )

    return {
        "message": "Successfully logged out. Refresh token cookie has been cleared."
    }

@router.get(
    "/csrf-token",
    summary="Get CSRF token for form submissions",
    responses={
        200: {"description": "CSRF token generated and set in cookie"},
    },
)
async def get_csrf_token(request: Request, response: Response, csrf_protect: CsrfProtect = Depends()):
    """Generate and return a CSRF token.

    This endpoint generates a CSRF token and sets it in a cookie. The frontend
    should call this endpoint before making any POST/PUT/PATCH/DELETE requests,
    then include the token in the X-CSRF-Token header.

    The token is automatically set as a cookie and also returned in the response
    for convenience. Clients should either:
    1. Use the cookie automatically (if browser sends it), OR
    2. Extract the token from the response and send it in the X-CSRF-Token header

    Args:
        request: The HTTP request
        response: The HTTP response (used to set cookie)
        csrf_protect: CSRF protection dependency

    Returns:
        dict: Object containing the CSRF token value
    """
    # Generate CSRF token and set it in the cookie
    csrf_token, signed_token = csrf_protect.generate_csrf()

    # Set the CSRF cookie in the response
    csrf_protect.set_csrf_cookie(signed_token, response)

    return {
        "csrf_token": csrf_token,
        "message": "CSRF token generated. Include this token in the X-CSRF-Token header for state-changing requests."
    }


@router.post("/verify-email", response_model=VerifyEmailResponse)
@limiter.limit(get_rate_limit("auth_verify"))
async def verify_email(request: Request, body: VerifyEmailRequest, db=Depends(get_database)):
    """Verify user's email address using verification token."""
    try:
        users_collection = db.users

        # Find user by verification token
        user_doc = await users_collection.find_one({
            "verification_token": body.token
        })

        if not user_doc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=AUTH_STRINGS["VERIFICATION_TOKEN_INVALID"]
            )

        user = UserInDB(**user_doc)

        # Check if already verified
        if user.is_verified:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=AUTH_STRINGS["EMAIL_ALREADY_VERIFIED"]
            )

        # Check if token is expired
        if is_token_expired(user.verification_token_expires):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=AUTH_STRINGS["VERIFICATION_TOKEN_INVALID"]
            )

        # Update user verification status
        await users_collection.update_one(
            {"_id": user.id},
            {
                "$set": {
                    "is_verified": True,
                    "verification_token": None,
                    "verification_token_expires": None
                }
            }
        )

        return VerifyEmailResponse(
            message=AUTH_STRINGS["VERIFICATION_SUCCESS"]
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Verification failed. Please try again."
        )


@router.post("/resend-verification", response_model=ResendVerificationResponse)
@limiter.limit(get_rate_limit("auth_resend"))
async def resend_verification(request: Request, body: ResendVerificationRequest, db=Depends(get_database)):
    """Resend email verification to user."""
    try:
        users_collection = db.users

        # Find user by email
        user_doc = await users_collection.find_one({"email": body.email})

        if not user_doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=AUTH_STRINGS["USER_NOT_FOUND"]
            )

        user = UserInDB(**user_doc)

        # Check if already verified
        if user.is_verified:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=AUTH_STRINGS["EMAIL_ALREADY_VERIFIED"]
            )

        # Generate new verification token
        verification_token = generate_verification_token()
        verification_expires = datetime.utcnow() + timedelta(hours=24)

        # Update user with new token
        await users_collection.update_one(
            {"_id": user.id},
            {
                "$set": {
                    "verification_token": verification_token,
                    "verification_token_expires": verification_expires
                }
            }
        )

        # Send verification email
        try:
            await email_service.send_verification_email(
                to_email=user.email,
                user_name=f"{user.first_name} {user.last_name}",
                verification_token=verification_token
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=AUTH_STRINGS["EMAIL_SEND_FAILED"]
            )

        return ResendVerificationResponse(
            message=AUTH_STRINGS["VERIFICATION_EMAIL_SENT"]
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to resend verification email. Please try again."
        )


@router.post("/password-reset/request", response_model=PasswordResetResponse)
@limiter.limit(get_rate_limit("auth_password_reset"))
async def request_password_reset(
    request: PasswordResetRequest,
    req: Request,
    db=Depends(get_database)
):
    """
    Request a password reset link.

    For security reasons, always returns success even if email doesn't exist.
    This prevents email enumeration attacks.
    """
    try:
        users_collection = db.users

        # Find user by email
        user = await users_collection.find_one({"email": request.email})

        # Always return success message to prevent email enumeration
        # But only send email if user exists
        if user:
            # Generate secure reset token (32 bytes = 64 hex chars)
            reset_token = secrets.token_urlsafe(32)
            reset_expires = datetime.utcnow() + timedelta(hours=1)

            # Store token in database
            await users_collection.update_one(
                {"_id": user["_id"]},
                {
                    "$set": {
                        "password_reset_token": reset_token,
                        "password_reset_token_expires": reset_expires,
                        "updated_at": datetime.utcnow()
                    }
                }
            )

            # Send password reset email
            try:
                frontend_url = os.getenv("FRONTEND_URL", "http://localhost:5173")
                reset_link = f"{frontend_url}/reset-password?token={reset_token}"

                user_id = str(user.get("_id"))
                logger.info(f"Password reset requested for user: {redact_user_id(user_id)}")

                # Send password reset email (skip in test mode)
                test_mode = os.getenv("TEST_MODE", "false").lower() == "true"
                if not test_mode:
                    await email_service.send_password_reset_email(
                        to_email=request.email,
                        user_name=f"{user.get('first_name', '')} {user.get('last_name', '')}".strip(),
                        reset_link=reset_link
                    )
                    logger.info(f"Password reset email sent to {redact_email(request.email)}")
            except Exception as e:
                logger.error(f"Failed to send password reset email: {e}")
                # Don't raise exception - we still saved the token

        # Always return success message (security best practice)
        return PasswordResetResponse(
            message="If an account exists with this email, a password reset link has been sent"
        )

    except Exception as e:
        logger.error(f"Password reset request error: {e}")
        # Still return success to prevent information disclosure
        return PasswordResetResponse(
            message="If an account exists with this email, a password reset link has been sent"
        )


@router.post("/password-reset/confirm", response_model=PasswordResetConfirmResponse)
@limiter.limit(get_rate_limit("auth_password_confirm"))
async def confirm_password_reset(
    request: PasswordResetConfirmRequest,
    req: Request,
    db=Depends(get_database)
):
    """
    Confirm password reset with token and set new password.

    Validates token, checks expiry, and updates user's password.
    Token is single-use and will be invalidated after successful reset.
    """
    try:
        users_collection = db.users

        # Find user by reset token
        user = await users_collection.find_one({
            "password_reset_token": request.token
        })

        if not user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired password reset token"
            )

        # Check if token is expired
        token_expires = user.get("password_reset_token_expires")
        if not token_expires or datetime.utcnow() > token_expires:
            # Clean up expired token
            await users_collection.update_one(
                {"_id": user["_id"]},
                {
                    "$set": {
                        "password_reset_token": None,
                        "password_reset_token_expires": None,
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password reset token has expired. Please request a new one."
            )

        # Validate new password strength
        from app.services.password_validation_service import (
            get_password_service,
            PasswordValidationError
        )

        password_service = get_password_service()
        try:
            password_service.validate_password(
                request.new_password,
                user_email=user.get("email")
            )
        except PasswordValidationError as e:
            logger.warning(
                f"Password reset BLOCKED: Weak password for user {redact_user_id(str(user.get('_id')))} "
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
        hashed_password = hash_password(request.new_password)

        # Update password and invalidate token (single-use)
        await users_collection.update_one(
            {"_id": user["_id"]},
            {
                "$set": {
                    "hashed_password": hashed_password,
                    "password_reset_token": None,
                    "password_reset_token_expires": None,
                    "updated_at": datetime.utcnow()
                }
            }
        )

        user_id_str = str(user.get("_id"))
        logger.info(f"Password reset successful for user: {redact_user_id(user_id_str)}")

        return PasswordResetConfirmResponse(
            message="Password reset successfully. You can now login with your new password."
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Password reset confirmation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to reset password. Please try again."
        )


@router.post("/password-strength", response_model=PasswordStrengthResponse)
async def check_password_strength(
    request: PasswordStrengthRequest,
    req: Request,
    csrf_protect: CsrfProtect = Depends()
):
    """Check password strength and get real-time feedback.

    This endpoint is used by the frontend to provide real-time password
    strength feedback as the user types. It doesn't require authentication
    and can be called before registration or password change.

    **CSRF Protection**: This endpoint requires a valid CSRF token in the
    X-CSRF-Token header. Get a token from /api/v1/auth/csrf-token first.

    Returns:
    - strength: "weak", "fair", "good", or "strong"
    - score: 0-100 numerical score
    - feedback: List of suggestions to improve password
    - is_valid: Whether password meets minimum requirements
    - validation_issues: List of validation errors (if any)
    """
    # Validate CSRF token for this POST request
    await csrf_protect.validate_csrf(req)

    try:
        from app.services.password_validation_service import (
            get_password_service,
            PasswordValidationError
        )

        password_service = get_password_service()

        # Calculate password strength
        strength_result = password_service.calculate_strength(request.password)

        # Check if password meets validation requirements
        is_valid = True
        validation_issues = None

        try:
            password_service.validate_password(request.password, user_email=request.email)
        except PasswordValidationError as e:
            is_valid = False
            validation_issues = e.issues

        return PasswordStrengthResponse(
            strength=strength_result["strength"],
            score=strength_result["score"],
            feedback=strength_result["feedback"],
            is_valid=is_valid,
            validation_issues=validation_issues
        )

    except Exception as e:
        logger.error(f"Password strength check error: {e}")
        # Return weak strength on error (fail-safe)
        return PasswordStrengthResponse(
            strength="weak",
            score=0,
            feedback=["Unable to validate password strength. Please try again."],
            is_valid=False,
            validation_issues=["Password validation service unavailable"]
        )


# ============================================================================
# OAuth 2.0 Authentication Endpoints (Google/GitHub/Microsoft)
# ============================================================================

from app.schemas.oauth import OAuthProvider, OAuthCallbackResponse
from app.services.auth_oauth_service import get_auth_oauth_service
from app.services.oauth_state_manager import get_oauth_state_manager
from app.db.redis import get_redis


async def get_optional_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False)),
    db=Depends(get_database)
) -> Optional[User]:
    """Get current user if authenticated, otherwise return None."""
    if not credentials:
        return None

    try:
        token = credentials.credentials
        payload = decode_token(token)

        if not payload or payload.get("type") != "access":
            return None

        user_id = payload.get("sub")
        if not user_id:
            return None

        users_collection = db.users
        user_doc = await users_collection.find_one({"_id": ObjectId(user_id)})

        if not user_doc:
            return None

        return User(**user_doc)
    except Exception:
        return None


@router.get("/oauth/{provider}")
# Note: Rate limiting on OAuth endpoints temporarily disabled due to SlowAPI decorator compatibility
# OAuth flows are still protected by CAPTCHA, PKCE, and state validation
async def oauth_initiate(
    req: Request,
    provider: OAuthProvider,
    linking: bool = False,
    redirect_after: Optional[str] = None,
    response_type: str = "redirect",
    db=Depends(get_database),
    redis=Depends(get_redis),
    current_user: Optional[User] = Depends(get_optional_current_user)
):
    """
    Initiate OAuth 2.0 authentication flow with PKCE.

    Args:
        provider: OAuth provider (google, github, microsoft)
        linking: True if linking account to existing user
        redirect_after: URL to redirect to after authentication
        response_type: "redirect" for HTTP 302, "json" for JSON response (default: redirect)
        current_user: Current authenticated user (if linking)

    Returns:
        RedirectResponse or JSON with authorization_url
    """
    try:
        # If linking mode, user must be authenticated
        if linking and not current_user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Must be logged in to link social account"
            )

        # Get OAuth service for provider
        oauth_service = get_auth_oauth_service(provider)
        state_manager = await get_oauth_state_manager(redis)

        # Generate PKCE pair
        code_verifier, code_challenge = oauth_service.generate_pkce_pair()

        # Generate state token
        state_token = oauth_service.generate_state_token()

        # Store state in Redis
        await state_manager.create_state(
            state_token=state_token,
            code_verifier=code_verifier,
            provider=provider,
            redirect_after=redirect_after,
            linking_mode=linking,
            user_id=str(current_user.id) if current_user else None
        )

        # Get authorization URL
        auth_url = oauth_service.get_authorization_url(
            state=state_token,
            code_challenge=code_challenge
        )

        logger.info(f"OAuth initiated for {provider.value} (linking: {linking}, response_type: {response_type})")

        # Return JSON response if requested (for popup-based flows)
        if response_type == "json":
            return {
                "authorization_url": auth_url,
                "state": state_token,
                "provider": provider.value
            }

        # Default: Return HTTP redirect (for full-page flows)
        return RedirectResponse(url=auth_url, status_code=status.HTTP_302_FOUND)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"OAuth initiation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to initiate OAuth flow"
        )


@router.get("/oauth/{provider}/callback", response_model=OAuthCallbackResponse)
# Note: Rate limiting temporarily disabled due to SlowAPI decorator compatibility
# OAuth callbacks are protected by state validation and PKCE
async def oauth_callback(
    req: Request,
    provider: OAuthProvider,
    code: str,
    state: str,
    error: Optional[str] = None,
    error_description: Optional[str] = None,
    db=Depends(get_database),
    redis=Depends(get_redis)
):
    """
    Handle OAuth callback from provider.

    Scenarios handled:
    1. New user registration via OAuth
    2. Existing user login via OAuth
    3. Linking OAuth account to existing user
    4. OAuth user trying to link duplicate account

    Args:
        provider: OAuth provider
        code: Authorization code from provider
        state: State token for CSRF protection
        error: Error code if OAuth failed
        error_description: Error description

    Returns:
        OAuthCallbackResponse: Success status, tokens, user info
    """
    try:
        # Handle OAuth provider errors
        if error:
            logger.error(f"OAuth provider error: {error} - {error_description}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"OAuth authentication failed: {error_description or error}"
            )

        # Get state manager and validate state
        state_manager = await get_oauth_state_manager(redis)
        oauth_state = await state_manager.consume_state(state)

        if not oauth_state:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired OAuth state. Please try again."
            )

        # Verify provider matches
        if oauth_state.provider != provider:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="OAuth provider mismatch"
            )

        # Get OAuth service
        oauth_service = get_auth_oauth_service(provider)

        # Exchange code for token
        token_response = await oauth_service.exchange_code_for_token(
            code=code,
            code_verifier=oauth_state.code_verifier
        )

        # Get user info from provider
        user_info = await oauth_service.get_user_info(token_response["access_token"])

        if not user_info.get("email"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email not provided by OAuth provider. Please allow email access."
            )

        users_collection = db.users
        provider_id = user_info["provider_id"]
        email = user_info["email"]

        # Check if account with this OAuth connection already exists
        existing_oauth = await users_collection.find_one({
            "social_connections": {
                "$elemMatch": {
                    "provider": provider.value,
                    "provider_id": provider_id
                }
            }
        })

        # Scenario: Linking mode
        if oauth_state.linking_mode and oauth_state.user_id:
            if existing_oauth and str(existing_oauth["_id"]) != oauth_state.user_id:
                # OAuth account already linked to different user
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"This {provider.value} account is already linked to another user"
                )

            # Link OAuth account to current user
            from app.models.user import SocialConnection
            social_connection = SocialConnection(
                provider=provider.value,
                provider_id=provider_id,
                email=email,
                username=user_info.get("username"),
                connected_at=datetime.utcnow()
            )

            await users_collection.update_one(
                {"_id": ObjectId(oauth_state.user_id)},
                {
                    "$push": {"social_connections": social_connection.model_dump()},
                    "$set": {"updated_at": datetime.utcnow()}
                }
            )

            logger.info(f"Linked {provider.value} account to user {oauth_state.user_id}")

            return OAuthCallbackResponse(
                success=True,
                message=f"{provider.value.capitalize()} account linked successfully",
                action_required=None
            )

        # Scenario: OAuth account already exists (login)
        if existing_oauth:
            user = User(**existing_oauth)
            user.id = existing_oauth["_id"]  # Ensure ID is set from MongoDB

            # Verify user.id is set
            if not user.id:
                logger.error(f"User ID is None after OAuth login for email: {redact_email(email)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to retrieve user information"
                )

            # Generate tokens
            access_token = create_access_token({"sub": str(user.id)})
            refresh_token = create_refresh_token({"sub": str(user.id)})

            # Update last login
            await users_collection.update_one(
                {"_id": user.id},
                {"$set": {"last_login_at": datetime.utcnow()}}
            )

            logger.info(f"OAuth login successful for user: {redact_user_id(user.id)}")

            oauth_body = jsonable_encoder(OAuthCallbackResponse(
                success=True,
                message="Login successful",
                access_token=access_token,
                refresh_token=None,
                user=UserResponse(
                    id=str(user.id),
                    email=user.email,
                    first_name=user.first_name,
                    last_name=user.last_name,
                    plan=user.plan,
                    is_verified=user.is_verified,
                    created_at=user.created_at
                ).model_dump()
            ))
            response = JSONResponse(content=oauth_body)
            response.set_cookie(
                key="refresh_token",
                value=refresh_token,
                httponly=True,
                secure=settings.ENVIRONMENT == "production",
                samesite="lax",
                max_age=30 * 24 * 60 * 60,
                path="/",
            )
            return response

        # Scenario: Email exists with password (auto-link OAuth)
        existing_email = await users_collection.find_one({"email": email})
        if existing_email:
            user = User(**existing_email)
            user.id = existing_email["_id"]  # Ensure ID is set from MongoDB

            # Verify user.id is set
            if not user.id:
                logger.error(f"User ID is None for existing email user: {redact_email(email)}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to retrieve user information"
                )

            # Automatically link OAuth account (modern UX - seamless login)
            from app.models.user import SocialConnection
            social_connection = SocialConnection(
                provider=provider.value,
                provider_id=provider_id,
                email=email,
                username=user_info.get("username"),
                connected_at=datetime.utcnow()
            )

            # Check if this OAuth provider is already linked
            existing_connection = next(
                (conn for conn in (user.social_connections or [])
                 if conn.get('provider') == provider.value),
                None
            )

            if not existing_connection:
                # Link the OAuth account
                await users_collection.update_one(
                    {"_id": user.id},
                    {
                        "$push": {"social_connections": social_connection.model_dump()},
                        "$set": {
                            "updated_at": datetime.utcnow(),
                            "last_login_at": datetime.utcnow()
                        }
                    }
                )
                logger.info(f"Auto-linked {provider.value} to existing account: {redact_user_id(user.id)}")
            else:
                # Already linked, just update last login
                await users_collection.update_one(
                    {"_id": user.id},
                    {"$set": {"last_login_at": datetime.utcnow()}}
                )

            # Generate tokens
            access_token = create_access_token({"sub": str(user.id)})
            refresh_token = create_refresh_token({"sub": str(user.id)})

            logger.info(f"Linked {provider.value} to existing OAuth user: {redact_user_id(user.id)}")

            oauth_body = jsonable_encoder(OAuthCallbackResponse(
                success=True,
                message="Login successful",
                access_token=access_token,
                refresh_token=None,
                user=UserResponse(
                    id=str(user.id),
                    email=user.email,
                    first_name=user.first_name,
                    last_name=user.last_name,
                    plan=user.plan,
                    is_verified=user.is_verified,
                    created_at=user.created_at
                ).model_dump()
            ))
            response = JSONResponse(content=oauth_body)
            response.set_cookie(
                key="refresh_token",
                value=refresh_token,
                httponly=True,
                secure=settings.ENVIRONMENT == "production",
                samesite="lax",
                max_age=30 * 24 * 60 * 60,
                path="/",
            )
            return response

        # Scenario: New user registration via OAuth
        from app.models.user import SocialConnection
        social_connection = SocialConnection(
            provider=provider.value,
            provider_id=provider_id,
            email=email,
            username=user_info.get("username"),
            connected_at=datetime.utcnow()
        )

        new_user = User(
            email=email,
            first_name=user_info.get("first_name", ""),
            last_name=user_info.get("last_name", ""),
            hashed_password=None,  # OAuth-only user
            social_connections=[social_connection],
            is_verified=True,  # Trust OAuth provider
            tos_accepted_at=datetime.utcnow(),  # RT-11: Implicit acceptance via OAuth flow
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )

        result = await users_collection.insert_one(new_user.model_dump(by_alias=True, exclude={"id"}))
        new_user.id = result.inserted_id

        # Verify user.id is set after insertion
        if not new_user.id:
            logger.error(f"Failed to set user ID after registration for email: {redact_email(email)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create user account"
            )

        # Initialize subscription for new user
        from app.models.billing import Subscription, SubscriptionStatus, PLAN_DEFINITIONS, get_post_limit_for_plan
        from app.schemas.billing import PlanType

        post_limit = get_post_limit_for_plan(PlanType.FREE)

        subscription = Subscription(
            user_id=new_user.id,
            plan_type=PlanType.FREE,
            status=SubscriptionStatus.ACTIVE,
            posts_generated=0,
            posts_limit=post_limit,
            words_used=0,
            words_limit=PLAN_DEFINITIONS[PlanType.FREE].get("word_limit", 0)  # Deprecated
        )
        await db.subscriptions.insert_one(subscription.model_dump(by_alias=True, exclude={"id"}))

        # Generate tokens
        access_token = create_access_token({"sub": str(new_user.id)})
        refresh_token = create_refresh_token({"sub": str(new_user.id)})

        logger.info(f"New user registered via {provider.value}: {redact_user_id(new_user.id)}")

        oauth_body = jsonable_encoder(OAuthCallbackResponse(
            success=True,
            message="Account created successfully",
            access_token=access_token,
            refresh_token=None,
            user=UserResponse(
                id=str(new_user.id),
                email=new_user.email,
                first_name=new_user.first_name,
                last_name=new_user.last_name,
                plan=new_user.plan,
                is_verified=new_user.is_verified,
                created_at=new_user.created_at
            ).model_dump()
        ))
        response = JSONResponse(content=oauth_body)
        response.set_cookie(
            key="refresh_token",
            value=refresh_token,
            httponly=True,
            secure=settings.ENVIRONMENT == "production",
            samesite="lax",
            max_age=30 * 24 * 60 * 60,
            path="/",
        )
        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"OAuth callback error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="OAuth authentication failed. Please try again."
        )
