# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Source request/response schemas."""
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.source import SourceStatus, SourceType


class SourceUploadResponse(BaseModel):
    """Response after uploading a source file."""

    id: str = Field(description="Source ID")
    project_id: str = Field(alias="projectId")
    user_id: str = Field(alias="userId")
    filename: str
    file_type: SourceType = Field(alias="contentType")  # Frontend expects contentType
    file_size: int = Field(alias="fileSize")
    s3_key: str = Field(alias="s3Key", exclude=True)  # RT-18: exclude from API responses
    status: SourceStatus = Field(alias="parseStatus")  # Frontend expects parseStatus
    created_at: datetime = Field(alias="uploadedAt")  # Frontend expects uploadedAt

    class Config:
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "id": "507f1f77bcf86cd799439011",
                "projectId": "507f1f77bcf86cd799439012",
                "userId": "507f1f77bcf86cd799439013",
                "filename": "research_paper.pdf",
                "contentType": "pdf",
                "fileSize": 1048576,
                "s3Key": "sources/507f1f77bcf86cd799439012/abc123-research_paper.pdf",
                "parseStatus": "uploaded",
                "uploadedAt": "2025-10-09T10:30:00Z"
            }
        }


class SourceResponse(BaseModel):
    """Detailed source response including parsed text."""

    id: str = Field(description="Source ID")
    project_id: str = Field(alias="projectId")
    user_id: str = Field(alias="userId")
    filename: str
    file_type: SourceType = Field(alias="contentType")
    file_size: int = Field(alias="fileSize")
    s3_key: str = Field(alias="s3Key", exclude=True)  # RT-18: exclude from API responses
    status: SourceStatus = Field(alias="parseStatus")
    parsed_text: Optional[str] = Field(default=None, alias="parsedText")
    word_count: Optional[int] = Field(default=None, alias="wordCount")
    error_message: Optional[str] = Field(default=None, alias="errorMessage")
    created_at: datetime = Field(alias="uploadedAt")

    class Config:
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "id": "507f1f77bcf86cd799439011",
                "projectId": "507f1f77bcf86cd799439012",
                "userId": "507f1f77bcf86cd799439013",
                "filename": "research_paper.pdf",
                "contentType": "pdf",
                "fileSize": 1048576,
                "s3Key": "sources/507f1f77bcf86cd799439012/abc123-research_paper.pdf",
                "parseStatus": "parsed",
                "parsedText": "This is the extracted text from the PDF...",
                "wordCount": 1523,
                "errorMessage": None,
                "uploadedAt": "2025-10-09T10:30:00Z"
            }
        }


class SourceListResponse(BaseModel):
    """Response for listing sources in a project."""

    sources: List[SourceResponse]
    total: int
    page: int = Field(description="Current page number (1-indexed)")
    page_size: int = Field(alias="pageSize", description="Items per page")

    class Config:
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "sources": [
                    {
                        "id": "507f1f77bcf86cd799439011",
                        "projectId": "507f1f77bcf86cd799439012",
                        "userId": "507f1f77bcf86cd799439013",
                        "filename": "research_paper.pdf",
                        "contentType": "pdf",
                        "fileSize": 1048576,
                        "s3Key": "sources/507f1f77bcf86cd799439012/abc123-research_paper.pdf",
                        "parseStatus": "parsed",
                        "parsedText": "Extracted text...",
                        "wordCount": 1523,
                        "errorMessage": None,
                        "uploadedAt": "2025-10-09T10:30:00Z"
                    }
                ],
                "total": 15,
                "page": 1,
                "pageSize": 20
            }
        }


class SourceDeleteResponse(BaseModel):
    """Response after deleting a source."""

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "message": "Source deleted successfully",
                "deletedId": "507f1f77bcf86cd799439011"
            }
        }
    )

    message: str
    deleted_id: str = Field(alias="deletedId")


class SourceFilterParams(BaseModel):
    """Query parameters for filtering sources."""

    status: Optional[SourceStatus] = Field(
        default=None,
        description="Filter by parsing status"
    )
    file_type: Optional[SourceType] = Field(
        default=None,
        description="Filter by file type"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "status": "parsed",
                "file_type": "pdf"
            }
        }


class SourceUpdateRequest(BaseModel):
    """Request schema for updating a source file metadata."""

    filename: str = Field(..., min_length=1, max_length=255)

    @field_validator("filename")
    @classmethod
    def validate_filename(cls, v: str) -> str:
        """Validate filename has extension and no path traversal."""
        # Check for path traversal characters
        if ".." in v or "/" in v or "\\" in v:
            raise ValueError("Filename cannot contain path traversal characters")

        # Check has extension
        if "." not in v:
            raise ValueError("Filename must include an extension")

        # Check extension is valid (at least one char before and after dot)
        parts = v.rsplit(".", 1)
        if len(parts) != 2 or not parts[0] or not parts[1]:
            raise ValueError("Filename must have a valid extension")

        return v

    class Config:
        json_schema_extra = {
            "example": {
                "filename": "updated-research-paper.pdf"
            }
        }
