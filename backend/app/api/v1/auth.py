"""Authentication endpoints for user registration, login, and token refresh."""
import logging
import os
import secrets
from datetime import datetime, timedelta
from typing import Annotated, Optional

from fastapi import APIRouter, HTTPException, status, Depends, Request, Response, Cookie
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi_csrf_protect import CsrfProtect

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.core.strings import AUTH_STRINGS
from app.db.mongodb import get_database
from app.models.user import User, UserInDB, UserResponse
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
)
from app.services.email_service import email_service, generate_verification_token, is_token_expired

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])
security = HTTPBearer()

# Import rate limiter from core module (configured with test mode support)
from app.core.rate_limit import limiter


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
async def register_user(request: RegisterRequest, req: Request, db=Depends(get_database)):
    """Register a new user account."""
    try:
        # T&S: Verify CAPTCHA to prevent bot signups
        from app.services.captcha_service import get_captcha_service

        captcha_service = get_captcha_service()
        user_ip = req.client.host if req.client else None
        captcha_result = await captcha_service.verify_captcha(
            token=request.captcha_token or "",
            user_ip=user_ip
        )

        if not captcha_result.success:
            logger.warning(
                f"Registration BLOCKED: CAPTCHA verification failed - {request.email} "
                f"(errors: {captcha_result.error_codes})"
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=captcha_service.get_user_friendly_error_message(captcha_result)
            )

        # Check if user already exists
        users_collection = db.users
        existing_user = await users_collection.find_one({"email": request.email})

        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=AUTH_STRINGS["EMAIL_ALREADY_REGISTERED"]
            )

        # T&S: Check for disposable email addresses
        from app.services.email_validation_service import get_email_validation_service

        email_validator = get_email_validation_service()
        validation_result = email_validator.check_email(request.email, ip_address=user_ip)

        if validation_result.should_block:
            logger.warning(
                f"Registration BLOCKED: Disposable email detected - {request.email} "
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
            email=request.email,
            hashed_password=hash_password(request.password),
            first_name=request.first_name,
            last_name=request.last_name,
            is_verified=test_mode,  # Auto-verify in test mode
            verification_token=verification_token,
            verification_token_expires=verification_expires,
            created_at=datetime.utcnow(),
        )

        # Insert user into database
        result = await users_collection.insert_one(new_user.dict())

        if not result.inserted_id:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=AUTH_STRINGS["REGISTRATION_FAILED"]
            )

        # Send verification email
        try:
            await email_service.send_verification_email(
                to_email=request.email,
                user_name=f"{request.first_name} {request.last_name}",
                verification_token=verification_token
            )
        except Exception as e:
            # Log the error but don't fail registration
            print(f"Failed to send verification email: {e}")
            # Could log to proper logging system here

        return RegisterResponse(
            message=AUTH_STRINGS["REGISTRATION_SUCCESS"],
            user=UserResponse(
                id=str(result.inserted_id),
                email=new_user.email,
                first_name=new_user.first_name,
                last_name=new_user.last_name,
                plan=new_user.plan,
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
async def login_user(request: LoginRequest, req: Request, response: Response, db=Depends(get_database)):
    """Authenticate user and return access/refresh tokens."""
    try:
        # T&S: Verify CAPTCHA to prevent brute force attacks
        from app.services.captcha_service import get_captcha_service

        captcha_service = get_captcha_service()
        user_ip = req.client.host if req.client else None
        captcha_result = await captcha_service.verify_captcha(
            token=request.captcha_token or "",
            user_ip=user_ip
        )

        if not captcha_result.success:
            logger.warning(
                f"Login BLOCKED: CAPTCHA verification failed - {request.email} "
                f"(errors: {captcha_result.error_codes})"
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=captcha_service.get_user_friendly_error_message(captcha_result)
            )

        logger.info(f"Login attempt for email: {request.email}")

        # Find user by email
        users_collection = db.users
        user_doc = await users_collection.find_one({"email": request.email})

        if not user_doc:
            logger.warning(f"User not found: {request.email}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=AUTH_STRINGS["INVALID_CREDENTIALS"]
            )

        logger.info(f"User found: {request.email}, fields: {list(user_doc.keys())}")

        try:
            user = UserInDB(**user_doc)
            logger.info(f"UserInDB model created successfully, has hashed_password: {bool(user.hashed_password)}")
        except Exception as e:
            logger.error(f"Failed to create UserInDB model: {e}")
            raise

        # Verify password
        logger.info(f"Verifying password for {request.email}")
        password_valid = verify_password(request.password, user.hashed_password)
        logger.info(f"Password verification result: {password_valid}")

        if not password_valid:
            logger.warning(f"Invalid password for user: {request.email}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=AUTH_STRINGS["INVALID_CREDENTIALS"]
            )

        # Check if email is verified
        # TODO: Re-enable email verification once email service is configured
        # if not user.is_verified:
        #     logger.warning(f"Email not verified for user: {request.email}")
        #     raise HTTPException(
        #         status_code=status.HTTP_403_FORBIDDEN,
        #         detail=AUTH_STRINGS["EMAIL_NOT_VERIFIED"]
        #     )

        logger.info(f"Login successful for user: {request.email}")
        # Create tokens
        user_id_for_token = str(user.id) if user.id else str(user_doc.get("_id"))
        logger.info(f"Creating tokens for user_id: {user_id_for_token}")
        access_token = create_access_token(data={"sub": user_id_for_token})
        refresh_token = create_refresh_token(data={"sub": user_id_for_token})

        # Set refresh token as HttpOnly cookie
        logger.info("Setting refresh token cookie")
        response.set_cookie(
            key="refresh_token",
            value=refresh_token,
            httponly=True,
            secure=True,  # Enable for HTTPS in production
            samesite="strict",
            max_age=7 * 24 * 60 * 60,  # 7 days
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

        return TokenResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in=30 * 60,  # 30 minutes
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
@limiter.limit("10/minute")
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
        secure=True,
        samesite="strict",
        path="/",
    )

    return TokenResponse(
        access_token=new_access_token,
        token_type="bearer",
        expires_in=30 * 60,  # 30 minutes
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
async def logout(response: Response) -> dict:
    """Logout user by clearing the refresh token cookie.

    This endpoint clears the HttpOnly refresh token cookie, effectively
    logging out the user. The client should also discard the access token.

    Args:
        response: The HTTP response (used to clear cookie)

    Returns:
        dict: Success message
    """
    # Clear the refresh token cookie by setting max_age to 0
    response.set_cookie(
        key="refresh_token",
        value="",
        max_age=0,
        httponly=True,
        secure=True,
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
async def verify_email(request: VerifyEmailRequest, db=Depends(get_database)):
    """Verify user's email address using verification token."""
    try:
        users_collection = db.users

        # Find user by verification token
        user_doc = await users_collection.find_one({
            "verification_token": request.token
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
async def resend_verification(request: ResendVerificationRequest, db=Depends(get_database)):
    """Resend email verification to user."""
    try:
        users_collection = db.users

        # Find user by email
        user_doc = await users_collection.find_one({"email": request.email})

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
async def request_password_reset(
    request: PasswordResetRequest,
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
                # Note: This will log a warning since email service is not configured
                # The endpoint will still work, but email won't be sent
                frontend_url = os.getenv("FRONTEND_URL", "http://localhost:5173")
                reset_link = f"{frontend_url}/reset-password?token={reset_token}"

                # For now, just log the reset link since email service is not configured
                logger.info(f"Password reset requested for {request.email}")
                logger.info(f"Reset link (email service not configured): {reset_link}")

                # TODO: Uncomment when email service is configured
                # await email_service.send_password_reset_email(
                #     to_email=request.email,
                #     user_name=f"{user.get('first_name', '')} {user.get('last_name', '')}",
                #     reset_link=reset_link
                # )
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
async def confirm_password_reset(
    request: PasswordResetConfirmRequest,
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

        logger.info(f"Password reset successful for user: {user.get('email')}")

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
