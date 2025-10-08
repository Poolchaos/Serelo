"""Authentication endpoints for user registration, login, and token refresh."""
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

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


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    responses={
        400: {"description": "Email already exists or validation error"},
    },
)
async def register(request: RegisterRequest) -> RegisterResponse:
    """Register a new user account.
    
    Creates a new user with the provided email and password. The password is
    securely hashed using bcrypt before storage.
    
    Args:
        request: Registration request containing email and password
        
    Returns:
        RegisterResponse with success message and user ID
        
    Raises:
        HTTPException: If email already exists (400)
    """
    db = get_database()
    
    # Check if user already exists
    existing_user = await db.users.find_one({"email": request.email})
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
        email=request.email,
        hashed_password=hash_password(request.password),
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
    },
)
async def login(request: LoginRequest) -> TokenResponse:
    """Authenticate a user and return JWT tokens.
    
    Validates credentials and returns both an access token (short-lived)
    and a refresh token (long-lived) for subsequent authentication.
    
    Args:
        request: Login request containing email and password
        
    Returns:
        TokenResponse with access and refresh tokens
        
    Raises:
        HTTPException: If credentials are invalid (401)
    """
    db = get_database()
    
    # Find user by email
    user_doc = await db.users.find_one({"email": request.email})
    if not user_doc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "LOGIN_FAILED",
                "message": AUTH_STRINGS["LOGIN_FAILED"],
            },
        )
    
    # Verify password
    if not verify_password(request.password, user_doc["hashed_password"]):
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
    },
)
async def refresh_token(request: RefreshTokenRequest) -> TokenResponse:
    """Obtain a new access token using a refresh token.
    
    Validates the refresh token and issues a new access token if valid.
    
    Args:
        request: Refresh token request
        
    Returns:
        TokenResponse with new access token and same refresh token
        
    Raises:
        HTTPException: If refresh token is invalid or expired (401)
    """
    # Decode and validate refresh token
    payload = decode_token(request.refresh_token)
    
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
        refresh_token=request.refresh_token,
    )
