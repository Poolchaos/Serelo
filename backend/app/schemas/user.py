# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""User profile and settings schemas."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, field_validator


class UserProfileResponse(BaseModel):
    """Extended user profile with usage statistics."""

    id: str
    email: EmailStr
    plan: str
    is_verified: bool = Field(default=False, alias="isVerified")
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")

    # Usage statistics
    total_projects: int = Field(default=0, alias="totalProjects")
    total_sources: int = Field(default=0, alias="totalSources")
    total_posts: int = Field(default=0, alias="totalPosts")
    storage_used_mb: float = Field(default=0.0, alias="storageUsedMb")

    # Account deletion fields (GDPR compliance)
    status: Optional[str] = None
    deletion_requested_at: Optional[datetime] = Field(default=None, alias="deletionRequestedAt")
    deletion_scheduled_at: Optional[datetime] = Field(default=None, alias="deletionScheduledAt")
    deletion_reason: Optional[str] = Field(default=None, alias="deletionReason")

    # Subscription plan information (for UI display)
    subscription_tier: Optional[str] = Field(default=None, alias="subscriptionTier")
    posts_used: Optional[int] = Field(default=None, alias="postsUsed")
    posts_limit: Optional[int] = Field(default=None, alias="postsLimit")

    class Config:
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "id": "507f1f77bcf86cd799439011",
                "email": "user@example.com",
                "plan": "free",
                "createdAt": "2025-10-08T12:00:00Z",
                "updatedAt": "2025-10-08T12:00:00Z",
                "totalProjects": 5,
                "totalSources": 23,
                "totalPosts": 18,
                "storageUsedMb": 45.6
            }
        }


class UserProfileUpdateRequest(BaseModel):
    """Request schema for updating user profile."""

    email: Optional[EmailStr] = None

    @field_validator('email')
    @classmethod
    def email_must_be_valid(cls, v: Optional[EmailStr]) -> Optional[EmailStr]:
        """Validate email if provided."""
        if v and '@' not in str(v):
            raise ValueError('Invalid email format')
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "email": "newemail@example.com"
            }
        }


class PasswordChangeRequest(BaseModel):
    """Request schema for changing password."""

    current_password: str = Field(..., min_length=1, alias="currentPassword")
    new_password: str = Field(..., min_length=8, alias="newPassword")

    @field_validator('new_password')
    @classmethod
    def password_strength(cls, v: str) -> str:
        """Validate password strength."""
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')

        has_upper = any(c.isupper() for c in v)
        has_lower = any(c.islower() for c in v)
        has_digit = any(c.isdigit() for c in v)

        if not (has_upper and has_lower and has_digit):
            raise ValueError(
                'Password must contain at least one uppercase letter, '
                'one lowercase letter, and one digit'
            )

        return v

    class Config:
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "currentPassword": "OldPass123!",
                "newPassword": "NewPass123!"
            }
        }


class PasswordChangeResponse(BaseModel):
    """Response schema for password change."""

    message: str

    class Config:
        json_schema_extra = {
            "example": {
                "message": "Password updated successfully"
            }
        }
