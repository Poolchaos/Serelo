# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Source data model."""
from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field
from bson import ObjectId

from app.models.user import PyObjectId


class SourceStatus(str, Enum):
    """Status of source file processing."""
    UPLOADED = "uploaded"
    PARSING = "parsing"
    PARSED = "parsed"
    FAILED = "failed"


class SourceType(str, Enum):
    """Supported source file types."""
    DOCX = "docx"
    PDF = "pdf"
    MARKDOWN = "markdown"
    CSV = "csv"


class Source(BaseModel):
    """Source model representing an uploaded file in a project."""

    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    project_id: PyObjectId = Field(alias="projectId")
    user_id: PyObjectId = Field(alias="userId")
    filename: str
    file_type: SourceType = Field(alias="fileType")
    file_size: int = Field(alias="fileSize")  # in bytes
    s3_key: str = Field(alias="s3Key")  # S3/MinIO object key
    status: SourceStatus = SourceStatus.UPLOADED
    parsed_text: Optional[str] = Field(default=None, alias="parsedText")
    word_count: Optional[int] = Field(default=None, alias="wordCount")
    error_message: Optional[str] = Field(default=None, alias="errorMessage")
    created_at: datetime = Field(default_factory=datetime.utcnow, alias="createdAt")

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}
        use_enum_values = True
