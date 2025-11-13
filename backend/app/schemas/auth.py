# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Authentication request and response schemas."""
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional

from app.models.user import UserResponse


class RegisterRequest(BaseModel):
    """Request schema for user registration."""

    email: EmailStr
    password: str = Field(..., min_length=8, description="User password (min 8 characters)")
    first_name: Optional[str] = Field(None, description="User's first name")
    last_name: Optional[str] = Field(None, description="User's last name")
    captcha_token: Optional[str] = None  # Google reCAPTCHA v3 response token
    accepted_terms: bool = Field(..., description="User accepted Terms of Service and Privacy Policy")

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        """Validate password meets minimum requirements."""
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long")
        return v

    @field_validator("accepted_terms")
    @classmethod
    def validate_terms(cls, v: bool) -> bool:
        """Validate user accepted terms of service."""
        if not v:
            raise ValueError("You must accept the Terms of Service and Privacy Policy to register")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "email": "newuser@example.com",
                "password": "************",  # Must meet: 12+ chars, uppercase, lowercase, digit, special
                "first_name": "John",
                "last_name": "Doe",
                "captcha_token": "optional-captcha-token-here",
                "accepted_terms": True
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
    """Login request model"""
    email: str = Field(..., description="User email address")
    password: str = Field(..., description="User password")
    captcha_token: Optional[str] = None  # Google reCAPTCHA v3 response token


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


class PasswordStrengthRequest(BaseModel):
    """Request schema for password strength check."""

    password: str = Field(..., description="Password to check strength")
    email: Optional[str] = Field(None, description="User email (for context-aware validation)")

    class Config:
        json_schema_extra = {
            "example": {
                "password": "************",  # Your strong password here (12+ chars)
                "email": "user@example.com"
            }
        }


class PasswordStrengthResponse(BaseModel):
    """Response schema for password strength check."""

    strength: str = Field(..., description="Password strength level: weak, fair, good, or strong")
    score: int = Field(..., ge=0, le=100, description="Password strength score (0-100)")
    feedback: list[str] = Field(..., description="List of suggestions for improvement")
    is_valid: bool = Field(..., description="Whether password meets minimum requirements")
    validation_issues: Optional[list[str]] = Field(None, description="Validation errors if is_valid=False")

    class Config:
        json_schema_extra = {
            "example": {
                "strength": "strong",
                "score": 85,
                "feedback": [],
                "is_valid": True,
                "validation_issues": None
            }
        }
