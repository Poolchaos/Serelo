# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Project data model."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field
from bson import ObjectId

from app.models.user import PyObjectId


class Project(BaseModel):
    """Project model representing a content project in the system."""

    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    user_id: PyObjectId = Field(alias="userId")
    organization_id: Optional[PyObjectId] = Field(default=None, alias="organizationId")
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    created_at: datetime = Field(default_factory=datetime.utcnow, alias="createdAt")
    updated_at: datetime = Field(default_factory=datetime.utcnow, alias="updatedAt")

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}
        json_schema_extra = {
            "example": {
                "userId": "507f1f77bcf86cd799439011",
                "organizationId": "507f1f77bcf86cd799439013",
                "name": "My SaaS Blog",
                "description": "Technical blog for our SaaS product",
                "createdAt": "2025-10-08T12:00:00",
                "updatedAt": "2025-10-08T12:00:00"
            }
        }


class ProjectResponse(BaseModel):
    """Project response model (safe for API responses)."""

    id: str
    user_id: str
    organization_id: Optional[str] = None
    name: str
    description: Optional[str]
    created_at: str  # ISO format string for API consistency
    updated_at: str  # ISO format string for API consistency

    class Config:
        json_schema_extra = {
            "example": {
                "id": "507f1f77bcf86cd799439011",
                "user_id": "507f1f77bcf86cd799439012",
                "organization_id": "507f1f77bcf86cd799439013",
                "name": "My SaaS Blog",
                "description": "Technical blog for our SaaS product",
                "created_at": "2025-10-08T12:00:00Z",
                "updated_at": "2025-10-08T12:00:00Z"
            }
        }
