# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""OAuth 2.0 authentication schemas and models."""
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class OAuthProvider(str, Enum):
    """Supported OAuth providers."""
    GOOGLE = "google"
    GITHUB = "github"
    MICROSOFT = "microsoft"


class OAuthState(BaseModel):
    """OAuth state data stored in session."""
    state_token: str
    code_verifier: str  # PKCE code verifier
    provider: OAuthProvider
    redirect_after: Optional[str] = None  # Where to redirect after auth
    linking_mode: bool = False  # True if user is linking account (not logging in)
    user_id: Optional[str] = None  # Set if linking_mode=True


class OAuthCallbackResponse(BaseModel):
    """Response from OAuth callback endpoint."""
    success: bool
    message: str
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    user: Optional[dict] = None
    action_required: Optional[str] = None  # "verify_password" for account linking


class LinkAccountRequest(BaseModel):
    """Request to link a social account (user must be authenticated)."""
    provider: OAuthProvider


class UnlinkAccountRequest(BaseModel):
    """Request to unlink a social account."""
    provider: OAuthProvider


class SetPasswordRequest(BaseModel):
    """Request to set a password for OAuth-only account."""
    password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str


class AccountConnectionResponse(BaseModel):
    """Response for account connection operations."""
    success: bool
    message: str
    provider: OAuthProvider
    connection: Optional[dict] = None


class SocialConnectionInfo(BaseModel):
    """Information about a linked social account."""
    provider: str
    email: Optional[str] = None
    username: Optional[str] = None
    connected_at: str


class AccountConnectionsResponse(BaseModel):
    """Response showing all connected social accounts."""
    has_password: bool
    connections: list[SocialConnectionInfo]
