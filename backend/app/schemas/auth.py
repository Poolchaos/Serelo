"""Authentication request and response schemas."""
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional

from app.models.user import UserResponse


class RegisterRequest(BaseModel):
    """Request schema for user registration."""

    email: EmailStr
    password: str = Field(..., min_length=8)
    first_name: str = Field(..., min_length=1, max_length=50)
    last_name: str = Field(..., min_length=1, max_length=50)
    captcha_token: Optional[str] = None  # hCaptcha response token

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        """Validate password meets minimum requirements."""
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "email": "newuser@example.com",
                "password": "SecurePass123!",
                "first_name": "John",
                "last_name": "Doe",
                "captcha_token": "optional-captcha-token-here"
            }
        }


class RegisterResponse(BaseModel):
    """Response schema for successful registration."""

    message: str
    user: UserResponse

    class Config:
        json_schema_extra = {
            "example": {
                "message": "Account created successfully",
                "user": {
                    "id": "507f1f77bcf86cd799439011",
                    "email": "newuser@example.com",
                    "first_name": "John",
                    "last_name": "Doe",
                    "is_verified": False,
                    "created_at": "2025-10-08T12:00:00"
                }
            }
        }


class LoginRequest(BaseModel):
    """Request schema for user login."""

    email: EmailStr
    password: str
    captcha_token: Optional[str] = None  # hCaptcha response token

    class Config:
        json_schema_extra = {
            "example": {
                "email": "user@example.com",
                "password": "SecurePass123!",
                "captcha_token": "optional-captcha-token-here"
            }
        }


class TokenResponse(BaseModel):
    """Response schema for successful authentication.

    Note: The refresh token is now returned as an HttpOnly cookie for security.
    Only the access token is included in the JSON response.
    """

    access_token: str
    token_type: str = "bearer"
    expires_in: int = Field(..., description="Token expiry time in seconds")
    user: UserResponse

    class Config:
        json_schema_extra = {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
                "expires_in": 1800,
                "user": {
                    "id": "507f1f77bcf86cd799439011",
                    "email": "user@example.com",
                    "first_name": "John",
                    "last_name": "Doe",
                    "is_verified": True,
                    "created_at": "2025-10-08T12:00:00"
                }
            }
        }


class ErrorResponse(BaseModel):
    """Standard error response schema."""

    detail: dict[str, str]

    class Config:
        json_schema_extra = {
            "example": {
                "detail": {
                    "code": "EMAIL_EXISTS",
                    "message": "An account with this email already exists"
                }
            }
        }


class VerifyEmailRequest(BaseModel):
    """Request schema for email verification."""

    token: str = Field(..., min_length=1)

    class Config:
        json_schema_extra = {
            "example": {
                "token": "abc123def456..."
            }
        }


class VerifyEmailResponse(BaseModel):
    """Response schema for successful email verification."""

    message: str

    class Config:
        json_schema_extra = {
            "example": {
                "message": "Email verified successfully"
            }
        }


class ResendVerificationRequest(BaseModel):
    """Request schema for resending verification email."""

    email: EmailStr

    class Config:
        json_schema_extra = {
            "example": {
                "email": "user@example.com"
            }
        }


class ResendVerificationResponse(BaseModel):
    """Response schema for resending verification email."""

    message: str

    class Config:
        json_schema_extra = {
            "example": {
                "message": "Verification email sent"
            }
        }


class PasswordResetRequest(BaseModel):
    """Request schema for requesting a password reset."""

    email: EmailStr

    class Config:
        json_schema_extra = {
            "example": {
                "email": "user@example.com"
            }
        }


class PasswordResetResponse(BaseModel):
    """Response schema for password reset request."""

    message: str

    class Config:
        json_schema_extra = {
            "example": {
                "message": "If an account exists with this email, a password reset link has been sent"
            }
        }


class PasswordResetConfirmRequest(BaseModel):
    """Request schema for confirming a password reset."""

    token: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8)

    @field_validator("new_password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        """Validate password meets minimum requirements."""
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "token": "abc123def456...",
                "new_password": "NewSecurePass123!"
            }
        }


class PasswordResetConfirmResponse(BaseModel):
    """Response schema for successful password reset."""

    message: str

    class Config:
        json_schema_extra = {
            "example": {
                "message": "Password reset successfully"
            }
        }
