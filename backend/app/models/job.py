# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Job tracking model for async tasks."""
from datetime import datetime
from enum import Enum
from typing import Optional, List

from pydantic import BaseModel, Field
from bson import ObjectId

from app.models.user import PyObjectId


class JobStatus(str, Enum):
    """Status of async job."""
    PENDING = "pending"
    RUNNING = "running"
    RETRYING = "retrying"  # Waiting to retry after rate limit or transient error
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    QUEUED_FOR_PROCESSING = "queued_for_processing"  # Waiting for OpenAI recovery


class JobType(str, Enum):
    """Type of job."""
    DOCUMENT_PARSING = "document_parsing"
    POST_GENERATION = "post_generation"  # Release 0.5: Single post generation
    SINGLE_POST = "single_post"  # Legacy (for backward compatibility)
    BULK_GENERATION = "bulk_generation"
    URL_VALIDATION = "url_validation"


class Job(BaseModel):
    """Job model for tracking Celery task execution."""

    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    user_id: PyObjectId = Field(alias="userId")
    project_id: Optional[PyObjectId] = Field(default=None, alias="projectId")
    job_type: JobType = Field(alias="jobType")
    status: JobStatus = JobStatus.PENDING

    # Task details
    celery_task_id: Optional[str] = Field(default=None, alias="celeryTaskId")
    progress: int = Field(default=0, ge=0, le=100)  # 0-100%
    total_items: Optional[int] = Field(default=None, alias="totalItems")
    completed_items: int = Field(default=0, alias="completedItems")

    # Results
    result: Optional[dict] = Field(default=None)  # Generic result dict for any job type
    result_post_ids: List[str] = Field(default_factory=list, alias="resultPostIds")
    error_message: Optional[str] = Field(default=None, alias="errorMessage")
    logs: List[str] = Field(default_factory=list)

    created_at: datetime = Field(default_factory=datetime.utcnow, alias="createdAt")
    updated_at: datetime = Field(default_factory=datetime.utcnow, alias="updatedAt")
    completed_at: Optional[datetime] = Field(default=None, alias="completedAt")

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}
        use_enum_values = True
