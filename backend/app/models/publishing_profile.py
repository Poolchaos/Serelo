# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Publishing Profile Models

Defines data structures for grouping social media accounts into publishing profiles.
Users can create profiles (e.g., "All Social Media", "LinkedIn Only") to publish
to multiple accounts simultaneously.
"""

from datetime import datetime
from typing import List, Optional
from enum import Enum

from pydantic import BaseModel, Field
from bson import ObjectId


class PublishingProfile(BaseModel):
    """
    A publishing profile groups multiple social media accounts for batch publishing.

    Attributes:
        id: MongoDB ObjectId (optional, set after insert)
        user_id: User who owns this profile
        name: Profile name (e.g., "All Social Media", "LinkedIn Only")
        description: Optional description of the profile
        account_ids: List of connected account IDs included in this profile
        is_default: Whether this is the user's default profile
        created_at: Profile creation timestamp
        updated_at: Last update timestamp
    """

    id: Optional[ObjectId] = Field(None, alias="_id")
    user_id: ObjectId = Field(..., alias="userId")
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    account_ids: List[str] = Field(default_factory=list, alias="accountIds")
    is_default: bool = Field(default=False, alias="isDefault")
    created_at: datetime = Field(default_factory=datetime.utcnow, alias="createdAt")
    updated_at: datetime = Field(default_factory=datetime.utcnow, alias="updatedAt")

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {
            ObjectId: str,
            datetime: lambda v: v.isoformat(),
        }


class PublishingProfileCreate(BaseModel):
    """Request schema for creating a publishing profile."""

    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    account_ids: List[str] = Field(..., alias="accountIds", min_items=1)
    is_default: bool = Field(default=False, alias="isDefault")

    class Config:
        populate_by_name = True


class PublishingProfileUpdate(BaseModel):
    """Request schema for updating a publishing profile."""

    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    account_ids: Optional[List[str]] = Field(None, alias="accountIds", min_items=1)
    is_default: Optional[bool] = Field(None, alias="isDefault")

    class Config:
        populate_by_name = True


class PublishingProfileResponse(BaseModel):
    """Response schema for publishing profile with account details."""

    id: str
    name: str
    description: Optional[str]
    account_ids: List[str] = Field(..., alias="accountIds")
    accounts: List[dict]  # Full account details
    is_default: bool = Field(..., alias="isDefault")
    created_at: str = Field(..., alias="createdAt")
    updated_at: str = Field(..., alias="updatedAt")

    class Config:
        populate_by_name = True
