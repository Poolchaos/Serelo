# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""WordPress integration models for MongoDB."""
from datetime import datetime
from typing import Optional, Any
from enum import Enum

from pydantic import BaseModel, Field, GetCoreSchemaHandler, validator
from pydantic_core import core_schema
from bson import ObjectId


class PyObjectId(ObjectId):
    """Custom ObjectId for Pydantic v2 compatibility."""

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


class WordPressConnectionStatus(str, Enum):
    """WordPress connection status."""
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"
    TESTING = "testing"


class WordPressConnection(BaseModel):
    """WordPress site connection model.

    Stores credentials and metadata for WordPress REST API connections.
    Supports both user-level and organization-level connections.
    """
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    user_id: PyObjectId  # Owner of the connection
    organization_id: Optional[PyObjectId] = None  # If set, connection is org-wide

    # WordPress site details
    site_url: str  # Base URL of WordPress site (e.g., "https://example.com")
    site_name: Optional[str] = None  # Friendly name for display

    # Authentication (Application Password method)
    username: str  # WordPress admin username
    application_password: str  # WordPress application password (encrypted in DB)

    # Connection metadata
    status: WordPressConnectionStatus = WordPressConnectionStatus.CONNECTED
    last_tested_at: Optional[datetime] = None
    last_sync_at: Optional[datetime] = None
    error_message: Optional[str] = None

    # WordPress site info (cached from API)
    wp_version: Optional[str] = None
    wp_user_id: Optional[int] = None  # WordPress user ID of authenticated user
    wp_user_roles: Optional[list[str]] = None  # WordPress user roles
    seo_plugin: Optional[str] = None  # Detected SEO plugin: 'yoast', 'rankmath', 'aioseo', or None

    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    @validator('site_url')
    def normalize_site_url(cls, v):
        """Ensure site URL doesn't have trailing slash."""
        return v.rstrip('/')

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {
            ObjectId: str,
            datetime: lambda v: v.isoformat()
        }


class WordPressPublishStatus(str, Enum):
    """WordPress post publish status."""
    DRAFT = "draft"
    PUBLISH = "publish"
    PENDING = "pending"
    PRIVATE = "private"


class WordPressPublishRecord(BaseModel):
    """Record of a Serelo post published to WordPress.

    Tracks the mapping between Serelo posts and WordPress posts
    for updates and synchronization.
    """
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")

    # Serelo post reference
    post_id: PyObjectId  # Serelo post ID
    user_id: PyObjectId
    organization_id: Optional[PyObjectId] = None

    # WordPress connection reference
    connection_id: PyObjectId  # WordPressConnection ID

    # WordPress post details
    wp_post_id: int  # WordPress post ID
    wp_post_url: str  # Full URL to WordPress post
    wp_status: WordPressPublishStatus

    # Publishing metadata
    published_at: datetime = Field(default_factory=datetime.utcnow)
    last_updated_at: Optional[datetime] = None

    # Publishing options used
    categories: Optional[list[int]] = None  # WordPress category IDs
    tags: Optional[list[int]] = None  # WordPress tag IDs
    featured_image_id: Optional[int] = None  # WordPress media ID

    # Error tracking
    error_message: Optional[str] = None
    retry_count: int = 0

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {
            ObjectId: str,
            datetime: lambda v: v.isoformat()
        }
