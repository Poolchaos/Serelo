# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Organization and team collaboration models."""
from datetime import datetime, timedelta
from typing import Optional
from enum import Enum

from pydantic import BaseModel, EmailStr, Field
from bson import ObjectId

from app.models.user import PyObjectId


class OrganizationMemberRole(str, Enum):
    """Role within an organization - defines permissions."""
    OWNER = "owner"  # Full control: billing, members, settings, all projects
    EDITOR = "editor"  # CRUD on all projects, posts, sources; no billing/member management
    WRITER = "writer"  # Limited to assigned projects only; read-only on others


class InvitationStatus(str, Enum):
    """Status of an organization invitation."""
    PENDING = "pending"  # Invitation sent, not yet accepted
    ACCEPTED = "accepted"  # User accepted and joined organization
    EXPIRED = "expired"  # Invitation expired (7 days)
    REVOKED = "revoked"  # Owner revoked before acceptance


class OrgAuditAction(str, Enum):
    """Types of auditable actions in an organization.

    NOTE: This is distinct from ``AuditAction`` in ``audit_log_service.py``
    which tracks Trust & Safety actions (ALLOW/BLOCK/MONITOR/FLAG/ERROR).
    This enum tracks fine-grained organization-level activities.
    """
    # Organization actions
    ORG_CREATED = "org.created"
    ORG_UPDATED = "org.updated"
    ORG_DELETED = "org.deleted"

    # Member actions
    MEMBER_INVITED = "member.invited"
    MEMBER_JOINED = "member.joined"
    MEMBER_ROLE_CHANGED = "member.role_changed"
    MEMBER_REMOVED = "member.removed"
    MEMBER_LEFT = "member.left"

    # Project actions
    PROJECT_CREATED = "project.created"
    PROJECT_UPDATED = "project.updated"
    PROJECT_DELETED = "project.deleted"
    PROJECT_MEMBER_ASSIGNED = "project.member_assigned"
    PROJECT_MEMBER_UNASSIGNED = "project.member_unassigned"

    # Post actions
    POST_CREATED = "post.created"
    POST_UPDATED = "post.updated"
    POST_DELETED = "post.deleted"
    POST_PUBLISHED = "post.published"

    # Billing actions
    SUBSCRIPTION_CREATED = "subscription.created"
    SUBSCRIPTION_UPDATED = "subscription.updated"
    SUBSCRIPTION_CANCELLED = "subscription.cancelled"


class OrganizationBranding(BaseModel):
    """White-label branding configuration for an organization."""
    logo_url: Optional[str] = Field(None, description="Custom logo URL")
    primary_color: Optional[str] = Field(None, description="Primary brand color (hex)", pattern=r"^#[0-9A-Fa-f]{6}$")
    secondary_color: Optional[str] = Field(None, description="Secondary brand color (hex)", pattern=r"^#[0-9A-Fa-f]{6}$")
    custom_css: Optional[str] = Field(None, description="Custom CSS for advanced branding", max_length=10000)
    favicon_url: Optional[str] = Field(None, description="Custom favicon URL")

    class Config:
        json_schema_extra = {
            "example": {
                "logo_url": "https://cdn.example.com/logo.png",
                "primary_color": "#2563eb",
                "secondary_color": "#1e40af",
                "custom_css": ".button { border-radius: 4px; }",
                "favicon_url": "https://cdn.example.com/favicon.ico"
            }
        }


class Client(BaseModel):
    """
    Client sub-account under an agency organization.

    Agencies can manage multiple clients with isolated workspaces,
    separate WordPress connections, and sub-allocated quotas.
    """
    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    organization_id: PyObjectId = Field(..., alias="organizationId", description="Parent organization (agency)")
    name: str = Field(..., min_length=1, max_length=100, description="Client name")
    slug: str = Field(..., min_length=3, max_length=50, description="URL-friendly identifier")

    # Isolation settings
    isolated_workspace: bool = Field(default=True, description="Whether client has isolated content workspace")

    # Quota management (sub-allocation from organization quota)
    posts_quota: Optional[int] = Field(None, description="Allocated posts quota for this client (None = share org quota)")
    posts_used: int = Field(default=0, description="Posts used by this client this period")

    # WordPress connections (client-specific)
    wordpress_sites: list[str] = Field(default_factory=list, description="WordPress site IDs for this client")

    # Metadata
    created_by: PyObjectId = Field(..., alias="createdBy", description="User who created this client")
    created_at: datetime = Field(default_factory=datetime.utcnow, alias="createdAt")
    updated_at: datetime = Field(default_factory=datetime.utcnow, alias="updatedAt")
    archived: bool = Field(default=False, description="Whether client is archived")

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}
        json_schema_extra = {
            "example": {
                "organization_id": "507f1f77bcf86cd799439011",
                "name": "Acme Corp",
                "slug": "acme-corp",
                "isolated_workspace": True,
                "posts_quota": 50,
                "posts_used": 12,
                "created_by": "507f1f77bcf86cd799439012"
            }
        }


class Organization(BaseModel):
    """Organization model for team collaboration."""

    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    name: str = Field(..., min_length=1, max_length=100, description="Organization display name")
    slug: str = Field(..., min_length=3, max_length=50, description="URL-friendly identifier (unique)")

    # Billing
    plan: str = "free"  # "free" | "starter" | "pro" (organization-level subscription)
    stripe_customer_id: Optional[str] = Field(default=None, alias="stripeCustomerId")  # Stripe customer ID for organization billing

    # White-label settings (Phase 5)
    branding: Optional[OrganizationBranding] = Field(None, description="Custom branding configuration")
    custom_domain: Optional[str] = Field(None, description="Custom domain for white-label (e.g., content.agency.com)")
    white_label_enabled: bool = Field(default=False, description="Whether white-label features are enabled")

    # Settings
    default_role: OrganizationMemberRole = Field(default=OrganizationMemberRole.WRITER, alias="defaultRole")  # Default role for new members

    # Metadata
    created_by: PyObjectId = Field(..., alias="createdBy", description="User ID who created the organization")
    created_at: datetime = Field(default_factory=datetime.utcnow, alias="createdAt")
    updated_at: datetime = Field(default_factory=datetime.utcnow, alias="updatedAt")

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}
        json_schema_extra = {
            "example": {
                "name": "Acme Marketing Agency",
                "slug": "acme-marketing",
                "plan": "pro",
                "default_role": "writer",
                "created_by": "507f1f77bcf86cd799439011",
                "created_at": "2025-11-13T12:00:00",
                "updated_at": "2025-11-13T12:00:00"
            }
        }


class OrganizationMember(BaseModel):
    """Organization membership - links users to organizations with roles."""

    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    organization_id: PyObjectId = Field(..., alias="organizationId", description="Organization ID")
    user_id: PyObjectId = Field(..., alias="userId", description="User ID")
    role: OrganizationMemberRole = Field(..., description="Member role in organization")

    # Project assignments (for WRITER role)
    assigned_project_ids: list[PyObjectId] = Field(
        default_factory=list,
        alias="assignedProjectIds",
        description="Projects this member can access (WRITER role only)"
    )

    # Invitation tracking
    invited_by: Optional[PyObjectId] = Field(default=None, alias="invitedBy")  # User ID who sent the invitation (None for creator)
    invited_at: Optional[datetime] = Field(default=None, alias="invitedAt")  # When invitation was sent
    joined_at: datetime = Field(default_factory=datetime.utcnow, alias="joinedAt")  # When user joined/accepted

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow, alias="createdAt")
    updated_at: datetime = Field(default_factory=datetime.utcnow, alias="updatedAt")

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}
        json_schema_extra = {
            "example": {
                "organization_id": "507f1f77bcf86cd799439011",
                "user_id": "507f1f77bcf86cd799439012",
                "role": "editor",
                "assigned_project_ids": [],
                "invited_by": "507f1f77bcf86cd799439013",
                "invited_at": "2025-11-13T12:00:00",
                "joined_at": "2025-11-13T12:05:00"
            }
        }


class OrganizationInvitation(BaseModel):
    """Pending invitation to join an organization."""

    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    organization_id: PyObjectId = Field(..., alias="organizationId", description="Organization ID")
    email: EmailStr = Field(..., description="Email address of invitee")
    role: OrganizationMemberRole = Field(..., description="Role to assign upon acceptance")

    # Token for secure acceptance link
    token: str = Field(..., description="Unique token for invitation link")

    # Invitation status
    status: InvitationStatus = InvitationStatus.PENDING

    # Metadata
    invited_by: PyObjectId = Field(..., alias="invitedBy", description="User ID who sent invitation")
    invited_at: datetime = Field(default_factory=datetime.utcnow, alias="invitedAt")
    expires_at: datetime = Field(
        default_factory=lambda: datetime.utcnow() + timedelta(days=7),
        alias="expiresAt",
        description="Invitation expires after 7 days"
    )
    accepted_at: Optional[datetime] = Field(default=None, alias="acceptedAt")  # When invitation was accepted
    revoked_at: Optional[datetime] = Field(default=None, alias="revokedAt")  # When invitation was revoked

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}
        json_schema_extra = {
            "example": {
                "organization_id": "507f1f77bcf86cd799439011",
                "email": "newuser@example.com",
                "role": "writer",
                "token": "abc123xyz789",
                "status": "pending",
                "invited_by": "507f1f77bcf86cd799439012",
                "invited_at": "2025-11-13T12:00:00",
                "expires_at": "2025-11-20T12:00:00"
            }
        }


class AuditLog(BaseModel):
    """Audit log entry for organization activities."""

    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    organization_id: PyObjectId = Field(..., alias="organizationId", description="Organization ID")

    # Actor
    user_id: PyObjectId = Field(..., alias="userId", description="User who performed the action")
    user_email: str = Field(..., alias="userEmail", description="Email of user (snapshot for history)")

    # Action details
    action: OrgAuditAction = Field(..., description="Type of action performed")
    resource_type: str = Field(..., alias="resourceType", description="Type of resource affected (e.g., 'project', 'member', 'post')")
    resource_id: Optional[str] = Field(default=None, alias="resourceId")  # ID of affected resource (if applicable)
    resource_name: Optional[str] = Field(default=None, alias="resourceName")  # Name/title of resource (for display)

    # Additional context
    metadata: dict = Field(
        default_factory=dict,
        description="Additional action-specific data (e.g., role changes, field updates)"
    )

    # IP and user agent for security audits
    ip_address: Optional[str] = Field(default=None, alias="ipAddress")
    user_agent: Optional[str] = Field(default=None, alias="userAgent")

    # Timestamp
    created_at: datetime = Field(default_factory=datetime.utcnow, alias="createdAt")

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}
        json_schema_extra = {
            "example": {
                "organization_id": "507f1f77bcf86cd799439011",
                "user_id": "507f1f77bcf86cd799439012",
                "user_email": "admin@example.com",
                "action": "project.created",
                "resource_type": "project",
                "resource_id": "507f1f77bcf86cd799439013",
                "resource_name": "New Marketing Campaign",
                "metadata": {"description": "Q4 2025 campaign"},
                "ip_address": "192.168.1.1",
                "created_at": "2025-11-13T12:00:00"
            }
        }


# Response models (safe for API responses)

class OrganizationResponse(BaseModel):
    """Organization response model (safe for API)."""

    id: str
    name: str
    slug: str
    plan: str
    default_role: OrganizationMemberRole
    created_at: str
    updated_at: str

    # Member count (computed)
    member_count: Optional[int] = None

    @classmethod
    def from_organization(cls, org: "Organization", member_count: Optional[int] = None) -> "OrganizationResponse":
        """Create OrganizationResponse from Organization model."""
        return cls(
            id=str(org.id),
            name=org.name,
            slug=org.slug,
            plan=org.plan,
            default_role=org.default_role,
            created_at=org.created_at.isoformat() if isinstance(org.created_at, datetime) else org.created_at,
            updated_at=org.updated_at.isoformat() if isinstance(org.updated_at, datetime) else org.updated_at,
            member_count=member_count,
        )

    class Config:
        json_schema_extra = {
            "example": {
                "id": "507f1f77bcf86cd799439011",
                "name": "Acme Marketing Agency",
                "slug": "acme-marketing",
                "plan": "pro",
                "default_role": "writer",
                "member_count": 5,
                "created_at": "2025-11-13T12:00:00Z",
                "updated_at": "2025-11-13T12:00:00Z"
            }
        }


class OrganizationMemberResponse(BaseModel):
    """Organization member response model."""

    id: str
    organization_id: str
    user_id: str
    user_email: str  # Included for display
    user_name: str  # Full name for display
    role: OrganizationMemberRole
    assigned_project_ids: list[str]
    joined_at: str

    class Config:
        json_schema_extra = {
            "example": {
                "id": "507f1f77bcf86cd799439011",
                "organization_id": "507f1f77bcf86cd799439012",
                "user_id": "507f1f77bcf86cd799439013",
                "user_email": "john@example.com",
                "user_name": "John Doe",
                "role": "editor",
                "assigned_project_ids": [],
                "joined_at": "2025-11-13T12:00:00Z"
            }
        }


class OrganizationInvitationResponse(BaseModel):
    """Organization invitation response model."""

    id: str
    organization_id: str
    organization_name: str  # For display
    email: EmailStr
    role: OrganizationMemberRole
    status: InvitationStatus
    invited_by_email: str  # For display
    invited_at: str
    expires_at: str

    class Config:
        json_schema_extra = {
            "example": {
                "id": "507f1f77bcf86cd799439011",
                "organization_id": "507f1f77bcf86cd799439012",
                "organization_name": "Acme Marketing Agency",
                "email": "newuser@example.com",
                "role": "writer",
                "status": "pending",
                "invited_by_email": "admin@example.com",
                "invited_at": "2025-11-13T12:00:00Z",
                "expires_at": "2025-11-20T12:00:00Z"
            }
        }


class AuditLogResponse(BaseModel):
    """Audit log response model."""

    id: str
    user_email: str
    user_name: Optional[str]  # Full name if available
    action: OrgAuditAction
    resource_type: str
    resource_id: Optional[str]
    resource_name: Optional[str]
    metadata: dict
    created_at: str

    class Config:
        json_schema_extra = {
            "example": {
                "id": "507f1f77bcf86cd799439011",
                "user_email": "admin@example.com",
                "user_name": "Admin User",
                "action": "project.created",
                "resource_type": "project",
                "resource_id": "507f1f77bcf86cd799439012",
                "resource_name": "New Marketing Campaign",
                "metadata": {"description": "Q4 2025 campaign"},
                "created_at": "2025-11-13T12:00:00Z"
            }
        }
