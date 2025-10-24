# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Pydantic schemas for social media publishing endpoints."""

from typing import List, Optional
from pydantic import BaseModel


class PublishNowRequest(BaseModel):
    """Request to publish content immediately to social accounts."""
    account_ids: List[str]  # Social account IDs to publish to
    content: str  # Post text content
    link_url: Optional[str] = None  # Optional link to share
    link_title: Optional[str] = None  # Optional link title
    link_description: Optional[str] = None  # Optional link description
    image_url: Optional[str] = None  # Optional image URL


class PublishResult(BaseModel):
    """Result of publishing to a single account."""
    account_id: str
    platform: str
    account_name: str
    success: bool
    platform_post_id: Optional[str] = None
    post_url: Optional[str] = None
    error_message: Optional[str] = None


class PublishNowResponse(BaseModel):
    """Response from immediate publishing."""
    results: List[PublishResult]
    success_count: int
    failure_count: int


class AvailableDestination(BaseModel):
    """A social media destination available for connection."""
    destination_id: str  # Platform-specific ID
    destination_name: str  # Display name
    destination_type: str  # "profile" or "page"
    profile_image_url: Optional[str] = None
    author_urn: str  # LinkedIn URN or Facebook ID
    scopes: List[str]  # OAuth scopes available


class AvailableDestinationsResponse(BaseModel):
    """Response containing available destinations after OAuth."""
    platform: str
    destinations: List[AvailableDestination]
    oauth_data: dict  # Temporary OAuth data to be used when saving destination


class ChooseDestinationRequest(BaseModel):
    """Request to save a chosen destination."""
    platform: str
    destination_id: str  # The chosen destination ID
    oauth_data: dict  # OAuth data from the available destinations response


class ConnectedAccountResponse(BaseModel):
    """Response after connecting a destination."""
    id: str
    platform: str
    account_name: str
    account_id: str
    account_type: str
    profile_image_url: Optional[str] = None
    connected_at: str

