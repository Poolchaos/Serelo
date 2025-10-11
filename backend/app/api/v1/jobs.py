"""Job status API endpoints for tracking async tasks."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from bson import ObjectId

from app.api.v1.users import get_current_user
from app.db.mongodb import get_database
from app.schemas.job import JobResponse, JobStatus
from app.core.strings import JOB_STRINGS

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("/{job_id}", response_model=JobResponse, response_model_by_alias=True)
async def get_job_status(
    job_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Get status of an async job.

    Users can only access their own jobs.
    Returns 404 if job doesn't exist or belongs to another user.
    """
    db = get_database()

    # Validate ObjectId format
    try:
        job_oid = ObjectId(job_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=JOB_STRINGS["NOT_FOUND"]
        )

    # Find job with ownership check
    job = await db.jobs.find_one({
        "_id": job_oid,
        "userId": ObjectId(current_user["_id"])
    })

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=JOB_STRINGS["NOT_FOUND"]
        )

    # Convert ObjectIds to strings and transform field names from camelCase to snake_case
    transformed_job = {
        "id": str(job["_id"]),
        "user_id": str(job["userId"]),
        "project_id": str(job["projectId"]) if job.get("projectId") else None,
        "job_type": job["jobType"],
        "status": job["status"],
        "celery_task_id": job.get("celeryTaskId"),
        "progress": job.get("progress", 0),
        "total_items": job.get("totalItems"),
        "completed_items": job.get("completedItems", 0),
        "result": job.get("result"),
        "result_post_ids": [str(pid) for pid in job.get("resultPostIds", [])],
        "error_message": job.get("errorMessage"),
        "logs": job.get("logs", []),
        "created_at": job["createdAt"],
        "updated_at": job["updatedAt"],
        "completed_at": job.get("completedAt")
    }

    return JobResponse(**transformed_job)


@router.get("/", response_model=List[JobResponse], response_model_by_alias=True)
async def get_jobs(
    project_id: str = Query(..., description="Filter jobs by project ID"),
    job_status: str = Query(None, description="Filter by status (PENDING, RUNNING, COMPLETED, FAILED)"),
    current_user: dict = Depends(get_current_user)
):
    """
    Get jobs for a specific project, optionally filtered by status.

    Users can only access their own jobs.
    Useful for checking if there are active jobs on page load.
    """
    db = get_database()
    user_id = current_user["_id"]

    # Validate project_id format
    try:
        project_oid = ObjectId(project_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid project ID format"
        )

    # Build query
    query = {
        "projectId": project_oid,
        "userId": ObjectId(user_id)
    }

    # Add status filter if provided
    if job_status:
        # Validate status value
        valid_statuses = [JobStatus.PENDING.value, JobStatus.RUNNING.value,
                         JobStatus.COMPLETED.value, JobStatus.FAILED.value]
        if job_status not in valid_statuses:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
            )
        query["status"] = job_status

    # Find jobs
    jobs_cursor = db.jobs.find(query).sort("createdAt", -1).limit(50)
    jobs = await jobs_cursor.to_list(length=50)

    # Transform jobs
    transformed_jobs = []
    for job in jobs:
        transformed_job = {
            "id": str(job["_id"]),
            "user_id": str(job["userId"]),
            "project_id": str(job["projectId"]) if job.get("projectId") else None,
            "job_type": job["jobType"],
            "status": job["status"],
            "celery_task_id": job.get("celeryTaskId"),
            "progress": job.get("progress", 0),
            "total_items": job.get("totalItems"),
            "completed_items": job.get("completedItems", 0),
            "result": job.get("result"),
            "result_post_ids": [str(pid) for pid in job.get("resultPostIds", [])],
            "error_message": job.get("errorMessage"),
            "logs": job.get("logs", []),
            "created_at": job["createdAt"],
            "updated_at": job["updatedAt"],
            "completed_at": job.get("completedAt")
        }
        transformed_jobs.append(JobResponse(**transformed_job))

    return transformed_jobs
