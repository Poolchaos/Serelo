# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Social media account and publishing models."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum

from pydantic import BaseModel, Field, validator
from bson import ObjectId

from app.models.user import PyObjectId


class SocialPlatform(str, Enum):
    """Supported social media platforms."""
    FACEBOOK = "facebook"
    LINKEDIN = "linkedin"
    TWITTER = "twitter"
    INSTAGRAM = "instagram"


class AccountType(str, Enum):
    """Platform-specific account types."""
    PAGE = "page"
    PROFILE = "profile"
    GROUP = "group"


class AccountStatus(str, Enum):
    """Status of connected social media account."""
    ACTIVE = "active"
    EXPIRED = "expired"
    REVOKED = "revoked"
    ERROR = "error"


class ConnectedAccount(BaseModel):
    """
    Represents a single authenticated social media account.

    Security: Access tokens MUST be encrypted before storage.
    """
    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    user_id: PyObjectId = Field(alias="userId")
    org_id: Optional[PyObjectId] = Field(default=None, alias="orgId")

    # Platform Details
    platform: SocialPlatform
    account_type: AccountType = Field(alias="accountType")
    account_name: str = Field(alias="accountName")
    account_id: str = Field(alias="accountId")
    profile_image_url: Optional[str] = Field(default=None, alias="profileImageUrl")

    # OAuth Credentials (ENCRYPTED AT REST)
    encrypted_access_token: str = Field(alias="encryptedAccessToken")
    refresh_token: Optional[str] = Field(default=None, alias="refreshToken")
    token_expires_at: datetime = Field(alias="tokenExpiresAt")
    scopes: List[str] = Field(default_factory=list)

    # Metadata
    connected_at: datetime = Field(default_factory=datetime.utcnow, alias="connectedAt")
    last_verified_at: datetime = Field(default_factory=datetime.utcnow, alias="lastVerifiedAt")
    status: AccountStatus = Field(default=AccountStatus.ACTIVE)
    error_message: Optional[str] = Field(default=None, alias="errorMessage")

    # Usage Tracking
    posts_published: int = Field(default=0, alias="postsPublished")
    last_published_at: Optional[datetime] = Field(default=None, alias="lastPublishedAt")

    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str}
        use_enum_values = True


class PublishingProfile(BaseModel):
    """
    User-defined group of connected accounts for coordinated publishing.
    Allows one-click publishing to multiple platforms.
    """
    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    user_id: PyObjectId
    org_id: Optional[PyObjectId] = None

    # Profile Configuration
    profile_name: str
    description: Optional[str] = None
    color: str = "#3B82F6"  # Hex color for calendar UI

    # Account Associations
    connected_account_ids: List[PyObjectId] = Field(default_factory=list)

    # Scheduling Preferences
    default_publish_times: List[Dict[str, str]] = Field(default_factory=list)
    # Format: [{"platform": "linkedin", "time": "09:00", "timezone": "America/New_York"}]

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    is_active: bool = True

    @validator('color')
    def validate_color(cls, v):
        """Ensure color is valid hex format."""
        if not v.startswith('#') or len(v) not in [4, 7]:
            raise ValueError('Color must be valid hex format (#RGB or #RRGGBB)')
        return v

    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str}


class PostStatus(str, Enum):
    """Status of scheduled post."""
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    PUBLISHING = "publishing"
    PUBLISHED = "published"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ContentSnapshot(BaseModel):
    """Snapshot of post content at time of scheduling."""
    title: Optional[str] = None
    body: str
    hashtags: List[str] = Field(default_factory=list)
    link_url: Optional[str] = None
    link_preview: Optional[Dict[str, str]] = None
    # link_preview format: {"title": str, "description": str, "image_url": str}


class PostImage(BaseModel):
    """Image attached to a post."""
    url: str
    alt_text: Optional[str] = None
    generated_by_ai: bool = False
    generation_prompt: Optional[str] = None


class PostEngagement(BaseModel):
    """Engagement metrics from social platform."""
    likes: int = 0
    comments: int = 0
    shares: int = 0
    impressions: int = 0
    last_synced_at: datetime = Field(default_factory=datetime.utcnow)


class ScheduledPost(BaseModel):
    """
    Represents content scheduled for publication to a social platform.
    Tracks the complete lifecycle from scheduling to publishing.
    """
    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    user_id: PyObjectId
    org_id: Optional[PyObjectId] = None

    # Content Reference
    post_content_id: Optional[PyObjectId] = None  # Links to Post model
    content_snapshot: ContentSnapshot

    # Media
    images: List[PostImage] = Field(default_factory=list)

    # Publishing Configuration
    target_account_id: PyObjectId  # ConnectedAccount reference
    publishing_profile_id: Optional[PyObjectId] = None

    # Scheduling
    scheduled_for: datetime
    timezone: str = "UTC"

    # Status Tracking
    status: PostStatus = PostStatus.SCHEDULED
    publish_attempts: int = 0
    last_attempt_at: Optional[datetime] = None

    # Results
    published_at: Optional[datetime] = None
    published_post_url: Optional[str] = None
    platform_post_id: Optional[str] = None  # ID from social platform
    error_message: Optional[str] = None
    error_code: Optional[str] = None

    # Engagement Tracking (Future feature)
    engagement: Optional[PostEngagement] = None

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str}
        use_enum_values = True


class SocialMediaQuota(BaseModel):
    """
    Track usage limits for plan enforcement.
    Resets monthly based on quota period.
    """
    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    user_id: PyObjectId = Field(alias="userId")

    # Current Usage
    connected_accounts_count: int = Field(default=0, alias="connectedAccountsCount")
    posts_scheduled_this_month: int = Field(default=0, alias="postsScheduledThisMonth")
    posts_published_this_month: int = Field(default=0, alias="postsPublishedThisMonth")
    ai_images_generated_this_month: int = Field(default=0, alias="aiImagesGeneratedThisMonth")

    # Plan Limits (cached from billing)
    max_connected_accounts: int = Field(default=0, alias="maxConnectedAccounts")  # -1 for unlimited
    max_posts_per_month: int = Field(default=0, alias="maxPostsPerMonth")  # -1 for unlimited
    max_ai_images_per_month: int = Field(default=0, alias="maxAiImagesPerMonth")  # -1 for unlimited

    # Reset Tracking
    quota_period_start: datetime = Field(default_factory=datetime.utcnow, alias="quotaPeriodStart")
    quota_period_end: datetime = Field(default_factory=datetime.utcnow, alias="quotaPeriodEnd")

    updated_at: datetime = Field(default_factory=datetime.utcnow, alias="updatedAt")

    def is_within_limit(self, resource_type: str) -> bool:
        """Check if user is within quota limit for a resource."""
        limits = {
            "accounts": (self.connected_accounts_count, self.max_connected_accounts),
            "posts": (self.posts_scheduled_this_month, self.max_posts_per_month),
            "images": (self.ai_images_generated_this_month, self.max_ai_images_per_month),
        }

        current, limit = limits.get(resource_type, (0, 0))

        # -1 means unlimited
        if limit == -1:
            return True

        return current < limit

    def increment_usage(self, resource_type: str, amount: int = 1):
        """Increment usage counter for a resource."""
        if resource_type == "accounts":
            self.connected_accounts_count += amount
        elif resource_type == "posts":
            self.posts_scheduled_this_month += amount
        elif resource_type == "images":
            self.ai_images_generated_this_month += amount

        self.updated_at = datetime.utcnow()

    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str}


# Plan-based quota definitions
PLAN_QUOTAS = {
    "free": {
        "max_connected_accounts": 0,
        "max_posts_per_month": 0,
        "max_ai_images_per_month": 0,
    },
    "starter": {
        "max_connected_accounts": 2,
        "max_posts_per_month": 10,
        "max_ai_images_per_month": 0,
    },
    "pro": {
        "max_connected_accounts": -1,  # unlimited
        "max_posts_per_month": -1,  # unlimited
        "max_ai_images_per_month": 50,
    },
    "enterprise": {
        "max_connected_accounts": -1,
        "max_posts_per_month": -1,
        "max_ai_images_per_month": -1,
    },
}
