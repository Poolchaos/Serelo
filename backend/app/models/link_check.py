# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Link check cache model."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field
from bson import ObjectId

from app.models.user import PyObjectId


class LinkCheck(BaseModel):
    """Link check result cache to avoid redundant URL validation."""

    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    url: str  # Normalized URL (unique indexed)
    status_code: int = Field(alias="statusCode")
    effective_url: Optional[str] = Field(default=None, alias="effectiveUrl")  # After redirects
    canonical_url: Optional[str] = Field(default=None, alias="canonicalUrl")
    is_robots_allowed: bool = Field(default=True, alias="isRobotsAllowed")
    error_message: Optional[str] = Field(default=None, alias="errorMessage")
    last_checked: datetime = Field(default_factory=datetime.utcnow, alias="lastChecked")

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}
