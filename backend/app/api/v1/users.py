"""User management endpoints."""
from typing import Annotated

from fastapi import APIRouter, HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.security import decode_token
from app.core.strings import AUTH_STRINGS
from app.db.mongodb import get_database
from app.models.user import UserResponse
from bson import ObjectId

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
    response_model=UserResponse,
    summary="Get current user information",
    responses={
        401: {"description": "Unauthorized - invalid or missing token"},
    },
)
async def get_me(
    current_user: Annotated[dict, Depends(get_current_user)]
) -> UserResponse:
    """Get the authenticated user's profile information.
    
    Requires a valid JWT access token in the Authorization header.
    
    Args:
        current_user: Current authenticated user (injected by dependency)
        
    Returns:
        UserResponse with user profile data
    """
    return UserResponse(
        id=str(current_user["_id"]),
        email=current_user["email"],
        plan=current_user["plan"],
        created_at=current_user["created_at"],
    )
