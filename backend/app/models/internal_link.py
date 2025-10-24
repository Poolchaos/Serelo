# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Internal link opportunity data model."""
from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field
from bson import ObjectId

from app.models.user import PyObjectId


class LinkPriority(str, Enum):
    """Priority level for internal link opportunities."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class InternalLink(BaseModel):
    """
    Internal link opportunity model.

    Represents a page that can be linked to, with various anchor text options.
    Used by the linking processor to automatically insert internal links.
    """
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    project_id: PyObjectId = Field(alias="projectId")
    source_page: str = Field(
        alias="sourcePage",
        description="Descriptive name of the target page (e.g., 'API Security Guide')"
    )
    target_url: str = Field(
        alias="targetUrl",
        description="Relative or absolute URL to link to (e.g., '/guides/api-security')"
    )
    anchor_texts: List[str] = Field(
        alias="anchorTexts",
        description="List of anchor text variations for this link"
    )
    priority: LinkPriority = Field(
        default=LinkPriority.MEDIUM,
        description="Priority level: high priority links matched first"
    )
    created_at: datetime = Field(default_factory=datetime.utcnow, alias="createdAt")
    updated_at: datetime = Field(default_factory=datetime.utcnow, alias="updatedAt")

    class Config:
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "projectId": "507f1f77bcf86cd799439011",
                "sourcePage": "OAuth 2.0 Authentication Guide",
                "targetUrl": "/guides/oauth-authentication",
                "anchorTexts": [
                    "OAuth 2.0",
                    "OAuth authentication",
                    "OAuth 2.0 guide"
                ],
                "priority": "high"
            }
        }


class InternalLinkCreate(BaseModel):
    """Schema for creating internal link opportunity."""
    project_id: PyObjectId = Field(alias="projectId")
    source_page: str = Field(alias="sourcePage")
    target_url: str = Field(alias="targetUrl")
    anchor_texts: List[str] = Field(alias="anchorTexts")
    priority: LinkPriority = Field(default=LinkPriority.MEDIUM)

    class Config:
        populate_by_name = True


class InternalLinkOut(BaseModel):
    """Schema for internal link response."""
    id: PyObjectId = Field(alias="_id")
    project_id: PyObjectId = Field(alias="projectId")
    source_page: str = Field(alias="sourcePage")
    target_url: str = Field(alias="targetUrl")
    anchor_texts: List[str] = Field(alias="anchorTexts")
    priority: LinkPriority
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")

    class Config:
        populate_by_name = True
