# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""User data model."""
from datetime import datetime
from typing import Optional, Any
from enum import Enum

from pydantic import BaseModel, EmailStr, Field, GetCoreSchemaHandler
from pydantic_core import core_schema
from bson import ObjectId


class UserStatus(str, Enum):
    """User account status."""
    ACTIVE = "active"
    PENDING_DELETION = "pending_deletion"
    DELETED = "deleted"
    SUSPENDED = "suspended"  # For future moderation use


class UserRole(str, Enum):
    """User role for access control."""
    USER = "user"  # Regular user
    MODERATOR = "moderator"  # Can moderate content
    ADMIN = "admin"  # Full system access


class PyObjectId(ObjectId):
    """Custom ObjectId type for Pydantic v2."""

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source_type: Any, handler: GetCoreSchemaHandler
    ) -> core_schema.CoreSchema:
        return core_schema.with_info_plain_validator_function(cls.validate)

    @classmethod
    def validate(cls, v, _info):
        if isinstance(v, ObjectId):
            return v
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid ObjectId")
        return ObjectId(v)

    @classmethod
    def __get_pydantic_json_schema__(cls, core_schema, handler):
        return {"type": "string"}


class SocialConnection(BaseModel):
    """Social authentication provider connection."""
    provider: str  # "google", "github", "microsoft"
    provider_id: str  # Unique ID from the provider
    email: Optional[str] = None  # Email from provider (may differ from user email)
    username: Optional[str] = None  # Username from provider (GitHub, etc.)
    connected_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        json_schema_extra = {
            "example": {
                "provider": "google",
                "provider_id": "10987654321",
                "email": "user@gmail.com",
                "connected_at": "2025-10-19T12:00:00"
            }
        }


class User(BaseModel):
    """User model representing a user account in the system."""

    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    email: EmailStr
    hashed_password: Optional[str] = None  # Nullable for OAuth-only users
    first_name: str = ""
    last_name: str = ""
    plan: str = "free"  # "free" | "starter" | "pro"
    role: UserRole = UserRole.USER  # User access role
    is_verified: bool = False  # Email verification status (always True for OAuth users)
    social_connections: list[SocialConnection] = Field(default_factory=list)  # Linked OAuth accounts
    verification_token: Optional[str] = None  # Single-use verification token
    verification_token_expires: Optional[datetime] = None  # Token expiry
    password_reset_token: Optional[str] = None  # Single-use password reset token
    password_reset_token_expires: Optional[datetime] = None  # Token expiry (1 hour)
    status: UserStatus = UserStatus.ACTIVE  # Account status
    deletion_requested_at: Optional[datetime] = None  # When user requested deletion
    deletion_scheduled_at: Optional[datetime] = None  # When permanent deletion will occur
    deletion_reason: Optional[str] = None  # User-provided reason for deletion
    last_login_at: Optional[datetime] = None  # Track last login for inactivity cleanup
    tos_accepted_at: Optional[datetime] = None  # When user accepted Terms of Service
    consent_withdrawn_at: Optional[datetime] = None  # When user withdrew consent (GDPR Art. 7(3))
    consent_withdrawal_reason: Optional[str] = None  # User-provided reason for withdrawal
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}
        json_schema_extra = {
            "example": {
                "email": "user@example.com",
                "first_name": "John",
                "last_name": "Doe",
                "plan": "free",
                "is_verified": False,
                "created_at": "2025-10-08T12:00:00",
                "updated_at": "2025-10-08T12:00:00"
            }
        }


class UserInDB(User):
    """User model as stored in database (includes hashed_password)."""
    pass


class UserResponse(BaseModel):
    """User response model (excludes sensitive data)."""

    id: str
    email: EmailStr
    first_name: str
    last_name: str
    plan: str
    role: UserRole = UserRole.USER
    is_verified: bool
    created_at: datetime

    class Config:
        json_schema_extra = {
            "example": {
                "id": "507f1f77bcf86cd799439011",
                "email": "user@example.com",
                "first_name": "John",
                "last_name": "Doe",
                "plan": "free",
                "role": "user",
                "is_verified": True,
                "created_at": "2025-10-08T12:00:00"
            }
        }
