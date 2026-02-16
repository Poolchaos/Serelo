# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Pydantic schemas for WordPress integration API."""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, validator

from app.models.wordpress import WordPressConnectionStatus, WordPressPublishStatus


# ========== WordPress Connection Schemas ==========

class WordPressConnectionCreate(BaseModel):
    """Schema for creating a new WordPress connection."""
    site_url: str = Field(..., description="WordPress site URL (e.g., https://example.com)")
    site_name: Optional[str] = Field(None, description="Friendly name for the connection")
    username: str = Field(..., description="WordPress admin username")
    application_password: str = Field(..., description="WordPress application password")
    organization_id: Optional[str] = Field(None, description="Organization ID (if org-level connection)")

    @validator('site_url')
    def validate_site_url(cls, v):
        """Ensure site URL is valid."""
        v = v.strip().rstrip('/')
        if not v.startswith('http'):
            raise ValueError("Site URL must start with http:// or https://")
        return v

    @validator('application_password')
    def validate_application_password(cls, v):
        """Ensure application password is not empty."""
        v = v.strip()
        if not v:
            raise ValueError("Application password cannot be empty")
        return v


class WordPressConnectionResponse(BaseModel):
    """Schema for WordPress connection response."""
    id: str
    user_id: str
    organization_id: Optional[str] = None
    site_url: str
    site_name: Optional[str] = None
    username: str
    status: WordPressConnectionStatus
    last_tested_at: Optional[datetime] = None
    last_sync_at: Optional[datetime] = None
    error_message: Optional[str] = None
    wp_version: Optional[str] = None
    wp_user_id: Optional[int] = None
    wp_user_roles: Optional[List[str]] = None
    seo_plugin: Optional[str] = None  # Detected SEO plugin
    created_at: datetime
    updated_at: datetime


class WordPressConnectionTestResponse(BaseModel):
    """Schema for connection test response."""
    status: str  # "connected" or "error"
    message: str
    wp_version: Optional[str] = None
    wp_user_id: Optional[int] = None
    wp_user_name: Optional[str] = None
    wp_user_roles: Optional[List[str]] = None
    site_name: Optional[str] = None
    seo_plugin: Optional[str] = None  # Detected SEO plugin: 'yoast', 'rankmath', 'aioseo'
    tested_at: str


# ========== WordPress Publishing Schemas ==========

class WordPressCategoryTag(BaseModel):
    """Schema for WordPress category or tag."""
    id: int
    name: str
    slug: str
    count: int


class WordPressPublishRequest(BaseModel):
    """Schema for publishing a post to WordPress."""
    connection_id: str = Field(..., description="WordPress connection ID")
    status: WordPressPublishStatus = Field(
        WordPressPublishStatus.DRAFT,
        description="Publish status (draft, publish, pending, private)"
    )
    categories: Optional[List[int]] = Field(None, description="WordPress category IDs")
    tags: Optional[List[int]] = Field(None, description="WordPress tag IDs")
    featured_image_id: Optional[int] = Field(
        None,
        description="WordPress media ID for featured image"
    )
    update_existing: bool = Field(
        False,
        description="If true and post was previously published, update existing post"
    )


class WordPressPublishResponse(BaseModel):
    """Schema for WordPress publish response."""
    success: bool
    message: str
    wp_post_id: int
    wp_post_url: str
    wp_status: str
    published_at: datetime
    record_id: str  # WordPressPublishRecord ID


class WordPressPublishRecordResponse(BaseModel):
    """Schema for WordPress publish record."""
    id: str
    post_id: str
    connection_id: str
    wp_post_id: int
    wp_post_url: str
    wp_status: WordPressPublishStatus
    published_at: datetime
    last_updated_at: Optional[datetime] = None
    categories: Optional[List[int]] = None
    tags: Optional[List[int]] = None
    featured_image_id: Optional[int] = None
    error_message: Optional[str] = None


# ========== WordPress Site Info Schemas ==========

class WordPressSiteInfo(BaseModel):
    """Schema for WordPress site information."""
    categories: List[WordPressCategoryTag]
    tags: List[WordPressCategoryTag]
