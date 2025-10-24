# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Pydantic schemas for Job API requests and responses."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

from app.models.job import JobStatus, JobType


class JobResponse(BaseModel):
    """Response model for job details."""

    id: str
    user_id: str = Field(alias="userId")
    project_id: Optional[str] = Field(default=None, alias="projectId")
    job_type: JobType = Field(alias="jobType")
    status: JobStatus

    celery_task_id: Optional[str] = Field(default=None, alias="celeryTaskId")
    progress: int = 0
    total_items: Optional[int] = Field(default=None, alias="totalItems")
    completed_items: int = Field(default=0, alias="completedItems")

    result: Optional[Dict[str, Any]] = None
    result_post_ids: List[str] = Field(default_factory=list, alias="resultPostIds")
    error_message: Optional[str] = Field(default=None, alias="errorMessage")
    logs: List[str] = Field(default_factory=list)

    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")
    completed_at: Optional[datetime] = Field(default=None, alias="completedAt")

    class Config:
        from_attributes = True
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "id": "507f1f77bcf86cd799439011",
                "user_id": "507f1f77bcf86cd799439012",
                "project_id": "507f1f77bcf86cd799439013",
                "job_type": "document_parsing",
                "status": "completed",
                "celery_task_id": "abc123-def456",
                "progress": 100,
                "total_items": 1,
                "completed_items": 1,
                "result": {
                    "source_id": "507f1f77bcf86cd799439014",
                    "word_count": 1523,
                    "text_preview": "This is the beginning of the parsed text..."
                },
                "result_post_ids": [],
                "error_message": None,
                "logs": [],
                "created_at": "2025-10-09T10:00:00Z",
                "updated_at": "2025-10-09T10:00:05Z",
                "completed_at": "2025-10-09T10:00:05Z"
            }
        }
