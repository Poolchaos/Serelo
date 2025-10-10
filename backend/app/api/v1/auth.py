"""Authentication endpoints for user registration, login, and token refresh."""
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, status, Depends, Request, Response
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
from app.models.user import User, UserInDB
from app.schemas.auth import (
    RegisterRequest,
    RegisterResponse,
    LoginRequest,
    TokenResponse,
    RefreshTokenRequest,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])
security = HTTPBearer()

# Import rate limiter from core module (configured with test mode support)
from app.core.rate_limit import limiter


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    responses={
        400: {"description": "Email already exists or validation error"},
        429: {"description": "Too many registration attempts"},
    },
)
@limiter.limit("3/minute")
async def register(reg_request: RegisterRequest, request: Request) -> RegisterResponse:
    """Register a new user account.

    Creates a new user with the provided email and password. The password is
    securely hashed using bcrypt before storage.

    Args:
        reg_request: Registration request containing email and password

    Returns:
        RegisterResponse with success message and user ID

    Raises:
        HTTPException: If email already exists (400)
    """
    db = get_database()

    # Check if user already exists
    existing_user = await db.users.find_one({"email": reg_request.email})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "EMAIL_EXISTS",
                "message": AUTH_STRINGS["EMAIL_EXISTS"],
            },
        )

    # Create new user
    user = UserInDB(
        email=reg_request.email,
        hashed_password=hash_password(reg_request.password),
        plan="free",
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )

    # Insert into database
    result = await db.users.insert_one(user.model_dump(by_alias=True, exclude={"id"}))

    return RegisterResponse(
        message=AUTH_STRINGS["REGISTER_SUCCESS"],
        user_id=str(result.inserted_id),
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login and obtain access tokens",
    responses={
        401: {"description": "Invalid credentials"},
        429: {"description": "Too many login attempts"},
    },
)
@limiter.limit("5/minute")
async def login(login_request: LoginRequest, request: Request) -> TokenResponse:
    """Authenticate a user and return JWT tokens.

    Validates credentials and returns both an access token (short-lived)
    and a refresh token (long-lived) for subsequent authentication.

    Args:
        login_request: Login request containing email and password

    Returns:
        TokenResponse with access and refresh tokens

    Raises:
        HTTPException: If credentials are invalid (401)
    """
    db = get_database()

    # Find user by email
    user_doc = await db.users.find_one({"email": login_request.email})
    if not user_doc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "LOGIN_FAILED",
                "message": AUTH_STRINGS["LOGIN_FAILED"],
            },
        )

    # Verify password
    if not verify_password(login_request.password, user_doc["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "LOGIN_FAILED",
                "message": AUTH_STRINGS["LOGIN_FAILED"],
            },
        )

    # Create tokens
    token_data = {"sub": str(user_doc["_id"]), "email": user_doc["email"]}
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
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
async def refresh_token(refresh_request: RefreshTokenRequest, request: Request) -> TokenResponse:
    """Obtain a new access token using a refresh token.

    Validates the refresh token and issues a new access token if valid.

    Args:
        refresh_request: Refresh token request

    Returns:
        TokenResponse with new access token and same refresh token

    Raises:
        HTTPException: If refresh token is invalid or expired (401)
    """
    # Decode and validate refresh token
    payload = decode_token(refresh_request.refresh_token)

    if not payload or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "INVALID_REFRESH_TOKEN",
                "message": AUTH_STRINGS["INVALID_REFRESH_TOKEN"],
            },
        )

    # Create new access token
    token_data = {"sub": payload["sub"], "email": payload["email"]}
    new_access_token = create_access_token(token_data)

    return TokenResponse(
        access_token=new_access_token,
        refresh_token=refresh_request.refresh_token,
    )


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
