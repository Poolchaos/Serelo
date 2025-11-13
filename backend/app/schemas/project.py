# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Project request and response schemas."""
from typing import Optional, List

from pydantic import BaseModel, Field


class ProjectCreateRequest(BaseModel):
    """Request schema for creating a new project."""

    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    organization_id: Optional[str] = Field(default=None, alias="organizationId")

    class Config:
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "name": "My SaaS Blog",
                "description": "Technical blog for our SaaS product",
                "organizationId": "507f1f77bcf86cd799439013"
            }
        }


class ProjectUpdateRequest(BaseModel):
    """Request schema for updating a project."""

    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Updated Blog Name",
                "description": "Updated description"
            }
        }


class ProjectResponse(BaseModel):
    """Response schema for a single project."""

    id: str
    user_id: str = Field(alias="userId")
    organization_id: Optional[str] = Field(default=None, alias="organizationId")
    name: str
    description: Optional[str]
    sources_count: int = Field(default=0, alias="sourcesCount")
    posts_count: int = Field(default=0, alias="postsCount")
    published_count: int = Field(default=0, alias="publishedCount")
    created_at: str = Field(alias="createdAt")
    updated_at: str = Field(alias="updatedAt")

    class Config:
        populate_by_name = True
        # Serialize using aliases (camelCase) for API responses
        by_alias = True
        json_schema_extra = {
            "example": {
                "id": "507f1f77bcf86cd799439011",
                "userId": "507f1f77bcf86cd799439012",
                "organizationId": "507f1f77bcf86cd799439013",
                "name": "My SaaS Blog",
                "description": "Technical blog for our SaaS product",
                "sourcesCount": 5,
                "postsCount": 12,
                "publishedCount": 8,
                "createdAt": "2025-10-08T12:00:00",
                "updatedAt": "2025-10-08T12:00:00"
            }
        }


class ProjectListResponse(BaseModel):
    """Response schema for list of projects."""

    projects: List[ProjectResponse]
    total: int

    class Config:
        json_schema_extra = {
            "example": {
                "projects": [
                    {
                        "id": "507f1f77bcf86cd799439011",
                        "userId": "507f1f77bcf86cd799439012",
                        "name": "My SaaS Blog",
                        "description": "Technical blog",
                        "createdAt": "2025-10-08T12:00:00",
                        "updatedAt": "2025-10-08T12:00:00"
                    }
                ],
                "total": 1
            }
        }


class DeleteResponse(BaseModel):
    """Response schema for successful deletion."""

    message: str
    deleted_id: str

    class Config:
        json_schema_extra = {
            "example": {
                "message": "Project deleted successfully",
                "deleted_id": "507f1f77bcf86cd799439011"
            }
        }
