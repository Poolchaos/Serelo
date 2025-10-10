"""Authentication request and response schemas."""
from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional


class RegisterRequest(BaseModel):
    """Request schema for user registration."""

    email: EmailStr
    password: str = Field(..., min_length=8)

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
                "password": "SecurePass123!"
            }
        }


class RegisterResponse(BaseModel):
    """Response schema for successful registration."""

    message: str
    user_id: str

    class Config:
        json_schema_extra = {
            "example": {
                "message": "Account created successfully",
                "user_id": "507f1f77bcf86cd799439011"
            }
        }


class LoginRequest(BaseModel):
    """Request schema for user login."""

    email: EmailStr
    password: str

    class Config:
        json_schema_extra = {
            "example": {
                "email": "user@example.com",
                "password": "SecurePass123!"
            }
        }


class TokenResponse(BaseModel):
    """Response schema for successful authentication.

    Note: The refresh token is now returned as an HttpOnly cookie for security.
    Only the access token is included in the JSON response.
    """

    access_token: str
    token_type: str = "bearer"

    class Config:
        json_schema_extra = {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer"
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
