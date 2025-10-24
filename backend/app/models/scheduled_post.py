# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Scheduled Post Models

Defines data structures for scheduling social media posts for future publication.
Posts can be scheduled to one or more social media accounts with specific timing.
"""

from datetime import datetime
from typing import List, Optional
from enum import Enum

from pydantic import BaseModel, Field
from bson import ObjectId


class PublishStatus(str, Enum):
    """Status of a scheduled post."""
    SCHEDULED = "scheduled"      # Waiting to be published
    PUBLISHING = "publishing"    # Currently being published
    PUBLISHED = "published"      # Successfully published to all accounts
    PARTIAL = "partial"          # Published to some accounts, failed on others
    FAILED = "failed"            # Failed to publish to any account
    CANCELLED = "cancelled"      # User cancelled the scheduled post
    CANCELLED_BY_DOWNGRADE = "cancelled_by_downgrade"  # Cancelled due to subscription downgrade


class ScheduledPost(BaseModel):
    """
    A scheduled social media post.

    Attributes:
        id: MongoDB ObjectId (optional, set after insert)
        user_id: User who created this scheduled post
        post_id: Optional reference to generated post (if created from generator)
        content: The content to publish
        profile_id: Optional publishing profile used
        account_ids: List of account IDs to publish to
        scheduled_for: When to publish (UTC)
        status: Current publishing status
        publish_results: Results from each account's publish attempt
        created_at: When the post was scheduled
        updated_at: Last update timestamp
        published_at: When publishing actually occurred (if published)
        cancelled_at: When the post was cancelled (if cancelled)
        error_message: Error details if failed
    """

    id: Optional[ObjectId] = Field(None, alias="_id")
    user_id: ObjectId = Field(..., alias="userId")
    post_id: Optional[ObjectId] = Field(None, alias="postId")
    content: str = Field(..., min_length=1, max_length=100000)
    profile_id: Optional[str] = Field(None, alias="profileId")
    account_ids: List[str] = Field(..., alias="accountIds", min_items=1)
    scheduled_for: datetime = Field(..., alias="scheduledFor")
    status: PublishStatus = Field(default=PublishStatus.SCHEDULED)
    publish_results: List[dict] = Field(default_factory=list, alias="publishResults")
    created_at: datetime = Field(default_factory=datetime.utcnow, alias="createdAt")
    updated_at: datetime = Field(default_factory=datetime.utcnow, alias="updatedAt")
    published_at: Optional[datetime] = Field(None, alias="publishedAt")
    cancelled_at: Optional[datetime] = Field(None, alias="cancelledAt")
    error_message: Optional[str] = Field(None, alias="errorMessage")

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {
            ObjectId: str,
            datetime: lambda v: v.isoformat(),
        }


class ScheduledPostCreate(BaseModel):
    """Request schema for creating a scheduled post."""

    content: str = Field(..., min_length=1, max_length=100000)
    post_id: Optional[str] = Field(None, alias="postId")
    profile_id: Optional[str] = Field(None, alias="profileId")
    account_ids: List[str] = Field(..., alias="accountIds", min_items=1)
    scheduled_for: datetime = Field(..., alias="scheduledFor")

    class Config:
        populate_by_name = True


class ScheduledPostUpdate(BaseModel):
    """Request schema for updating a scheduled post."""

    content: Optional[str] = Field(None, min_length=1, max_length=100000)
    account_ids: Optional[List[str]] = Field(None, alias="accountIds", min_items=1)
    scheduled_for: Optional[datetime] = Field(None, alias="scheduledFor")

    class Config:
        populate_by_name = True


class ScheduledPostResponse(BaseModel):
    """Response schema for scheduled post with account details."""

    id: str
    content: str
    post_id: Optional[str] = Field(None, alias="postId")
    profile_id: Optional[str] = Field(None, alias="profileId")
    account_ids: List[str] = Field(..., alias="accountIds")
    accounts: List[dict]  # Full account details
    scheduled_for: str = Field(..., alias="scheduledFor")
    status: str
    publish_results: List[dict] = Field(..., alias="publishResults")
    created_at: str = Field(..., alias="createdAt")
    updated_at: str = Field(..., alias="updatedAt")
    published_at: Optional[str] = Field(None, alias="publishedAt")
    cancelled_at: Optional[str] = Field(None, alias="cancelledAt")
    error_message: Optional[str] = Field(None, alias="errorMessage")

    class Config:
        populate_by_name = True
