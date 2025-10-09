"""Job status API endpoints for tracking async tasks."""
from fastapi import APIRouter, Depends, HTTPException, status
from bson import ObjectId

from app.api.v1.users import get_current_user
from app.db.mongodb import get_database
from app.schemas.job import JobResponse
from app.core.strings import JOB_STRINGS

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("/{job_id}", response_model=JobResponse, response_model_by_alias=False)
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
