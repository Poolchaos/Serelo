# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Admin endpoints for bulk generation monitoring and control."""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import Optional, List, Dict, Any
from datetime import datetime

from app.api.v1.users import get_current_user
from app.db.mongodb import get_database
from app.core.feature_flags import feature_flags, rollout_manager, FeatureFlag, emergency_disable, emergency_enable
from app.monitoring.bulk_monitoring import metrics_collector, HealthChecker, bulk_logger
from app.core.safeguards import get_system_safeguards

router = APIRouter(prefix="/admin/bulk", tags=["Admin - Bulk Generation"])


def require_admin_access(current_user: dict = Depends(get_current_user)):
    """Require admin access for admin endpoints."""
    # In production, check actual admin role/permissions
    # For now, allow any authenticated user (would be restricted in production)
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required"
        )

    # TODO: Add actual admin role check
    # if current_user.get("role") != "admin":
    #     raise HTTPException(
    #         status_code=status.HTTP_403_FORBIDDEN,
    #         detail="Admin access required"
    #     )

    return current_user


@router.get("/health")
async def get_bulk_system_health(
    include_metrics: bool = Query(default=True),
    include_resources: bool = Query(default=False),
    admin_user: dict = Depends(require_admin_access),
    db=Depends(get_database),
):
    """
    Get comprehensive health status of bulk generation system.

    Returns health information including database, Redis, system resources,
    and operational metrics.
    """
    health_status = {
        "overall_status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "components": {}
    }

    # Check database health
    try:
        db_health = await HealthChecker.check_database_health(db)
        health_status["components"]["database"] = db_health
    except Exception as e:
        health_status["components"]["database"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        health_status["overall_status"] = "degraded"

    # Check Redis health (concurrency management)
    try:
        from app.core.concurrency import get_concurrency_manager
        concurrency_mgr = await get_concurrency_manager().__anext__()
        redis_health = await HealthChecker.check_redis_health(concurrency_mgr.redis)
        health_status["components"]["redis"] = redis_health
    except Exception as e:
        health_status["components"]["redis"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        health_status["overall_status"] = "degraded"

    # Check system safeguards
    try:
        safeguards = await get_system_safeguards(db)
        safeguards_health = await safeguards.get_system_health_status()
        health_status["components"]["safeguards"] = {
            "status": "healthy" if safeguards_health.get("capacity_used_percent", 0) < 90 else "degraded",
            "capacity_used_percent": safeguards_health.get("capacity_used_percent", 0),
            "pending_jobs": safeguards_health.get("pending_jobs", 0),
            "running_jobs": safeguards_health.get("running_jobs", 0)
        }
    except Exception as e:
        health_status["components"]["safeguards"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        health_status["overall_status"] = "degraded"

    # Include metrics if requested
    if include_metrics:
        health_status["metrics"] = metrics_collector.get_metrics()

    # Include system resources if requested
    if include_resources:
        health_status["resources"] = HealthChecker.check_system_resources()

    # Check feature flags
    health_status["feature_flags"] = {
        "bulk_generation_enabled": feature_flags.is_enabled(FeatureFlag.BULK_GENERATION_ENABLED),
        "sse_enabled": feature_flags.is_enabled(FeatureFlag.BULK_GENERATION_SSE),
        "concurrency_enabled": feature_flags.is_enabled(FeatureFlag.BULK_GENERATION_CONCURRENCY),
        "monitoring_enabled": feature_flags.is_enabled(FeatureFlag.BULK_GENERATION_MONITORING)
    }

    return health_status


@router.get("/metrics")
async def get_bulk_metrics(
    reset: bool = Query(default=False),
    admin_user: dict = Depends(require_admin_access),
):
    """
    Get operational metrics for bulk generation system.

    Optionally reset metrics after retrieval.
    """
    metrics = metrics_collector.get_metrics()

    if reset:
        metrics_collector.reset_metrics()
        bulk_logger.logger.info(
            "Bulk generation metrics reset by admin",
            extra={
                "event": "metrics_reset",
                "admin_user": admin_user.get("_id"),
                "timestamp": datetime.utcnow().isoformat()
            }
        )

    return metrics


@router.get("/feature-flags")
async def get_feature_flags(
    admin_user: dict = Depends(require_admin_access),
):
    """Get current feature flag configuration."""
    return feature_flags.get_all_flags()


@router.post("/feature-flags/{flag_name}")
async def update_feature_flag(
    flag_name: str,
    enabled: bool,
    admin_user: dict = Depends(require_admin_access),
):
    """Update a feature flag value."""
    try:
        flag = FeatureFlag(flag_name)
        feature_flags.set_flag(flag, enabled)

        bulk_logger.logger.warning(
            f"Feature flag {flag_name} updated",
            extra={
                "event": "feature_flag_updated",
                "flag": flag_name,
                "new_value": enabled,
                "admin_user": admin_user.get("_id"),
                "timestamp": datetime.utcnow().isoformat()
            }
        )

        return {
            "success": True,
            "flag": flag_name,
            "new_value": enabled,
            "updated_by": admin_user.get("_id"),
            "timestamp": datetime.utcnow().isoformat()
        }

    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid feature flag: {flag_name}"
        )


@router.post("/emergency-disable")
async def emergency_disable_bulk_generation(
    reason: str = Query(..., description="Reason for emergency disable"),
    admin_user: dict = Depends(require_admin_access),
):
    """Emergency disable all bulk generation features."""
    emergency_disable()

    bulk_logger.logger.critical(
        "EMERGENCY DISABLE: Bulk generation disabled by admin",
        extra={
            "event": "emergency_disable",
            "reason": reason,
            "admin_user": admin_user.get("_id"),
            "timestamp": datetime.utcnow().isoformat()
        }
    )

    return {
        "success": True,
        "action": "emergency_disable",
        "reason": reason,
        "disabled_by": admin_user.get("_id"),
        "timestamp": datetime.utcnow().isoformat()
    }


@router.post("/emergency-enable")
async def emergency_enable_bulk_generation(
    admin_user: dict = Depends(require_admin_access),
):
    """Re-enable bulk generation features after emergency disable."""
    emergency_enable()

    bulk_logger.logger.warning(
        "Bulk generation re-enabled by admin",
        extra={
            "event": "emergency_enable",
            "admin_user": admin_user.get("_id"),
            "timestamp": datetime.utcnow().isoformat()
        }
    )

    return {
        "success": True,
        "action": "emergency_enable",
        "enabled_by": admin_user.get("_id"),
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/active-jobs")
async def get_active_bulk_jobs(
    limit: int = Query(default=50, le=200),
    status_filter: Optional[str] = Query(default=None),
    admin_user: dict = Depends(require_admin_access),
    db=Depends(get_database),
):
    """Get list of active bulk generation jobs."""
    try:
        # Build query filter
        query = {"jobType": "bulk_generation"}

        if status_filter:
            query["status"] = status_filter
        else:
            # Default to active statuses
            query["status"] = {"$in": ["pending", "running"]}

        # Get jobs from database
        jobs = await db.jobs.find(query).sort("createdAt", -1).limit(limit).to_list(length=None)

        # Process job data for admin view
        processed_jobs = []
        for job in jobs:
            processed_job = {
                "job_id": str(job["_id"]),
                "user_id": job.get("userId"),
                "project_id": job.get("projectId"),
                "status": job.get("status"),
                "total_posts": job.get("totalItems", 0),
                "created_at": job.get("createdAt"),
                "updated_at": job.get("updatedAt"),
                "individual_jobs": len(job.get("result", {}).get("individual_job_ids", []))
            }

            # Add progress information if available
            if "result" in job:
                result = job["result"]
                processed_job["progress"] = {
                    "completed": result.get("completed_posts", 0),
                    "failed": result.get("failed_posts", 0),
                    "running": result.get("running_posts", 0),
                    "pending": result.get("pending_posts", 0)
                }

            processed_jobs.append(processed_job)

        return {
            "jobs": processed_jobs,
            "total_count": len(processed_jobs),
            "query_limit": limit,
            "status_filter": status_filter,
            "timestamp": datetime.utcnow().isoformat()
        }

    except Exception as e:
        bulk_logger.log_error("admin_active_jobs_error", str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve active jobs"
        )


@router.post("/jobs/{job_id}/cancel")
async def cancel_bulk_job(
    job_id: str,
    reason: str = Query(..., description="Reason for cancellation"),
    admin_user: dict = Depends(require_admin_access),
    db=Depends(get_database),
):
    """Cancel a specific bulk generation job."""
    try:
        from bson import ObjectId

        # Update job status to cancelled
        result = await db.jobs.update_one(
            {"_id": ObjectId(job_id)},
            {
                "$set": {
                    "status": "cancelled",
                    "errorMessage": f"Cancelled by admin: {reason}",
                    "updatedAt": datetime.utcnow()
                }
            }
        )

        if result.modified_count == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Job not found"
            )

        bulk_logger.logger.warning(
            f"Bulk job {job_id} cancelled by admin",
            extra={
                "event": "job_cancelled",
                "job_id": job_id,
                "reason": reason,
                "admin_user": admin_user.get("_id"),
                "timestamp": datetime.utcnow().isoformat()
            }
        )

        return {
            "success": True,
            "job_id": job_id,
            "action": "cancelled",
            "reason": reason,
            "cancelled_by": admin_user.get("_id"),
            "timestamp": datetime.utcnow().isoformat()
        }

    except Exception as e:
        bulk_logger.log_error("admin_job_cancel_error", str(e), {"job_id": job_id})
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to cancel job"
        )


@router.get("/user-stats")
async def get_user_bulk_stats(
    user_id: Optional[str] = Query(default=None),
    days: int = Query(default=7, le=90),
    admin_user: dict = Depends(require_admin_access),
    db=Depends(get_database),
):
    """Get bulk generation statistics by user."""
    try:
        from datetime import timedelta

        # Build query
        start_date = datetime.utcnow() - timedelta(days=days)
        query = {
            "jobType": "bulk_generation",
            "createdAt": {"$gte": start_date}
        }

        if user_id:
            query["userId"] = user_id

        # Aggregate statistics
        pipeline = [
            {"$match": query},
            {
                "$group": {
                    "_id": "$userId",
                    "total_jobs": {"$sum": 1},
                    "total_posts": {"$sum": "$totalItems"},
                    "completed_jobs": {
                        "$sum": {"$cond": [{"$eq": ["$status", "completed"]}, 1, 0]}
                    },
                    "failed_jobs": {
                        "$sum": {"$cond": [{"$eq": ["$status", "failed"]}, 1, 0]}
                    },
                    "last_job": {"$max": "$createdAt"}
                }
            },
            {"$sort": {"total_posts": -1}},
            {"$limit": 100}
        ]

        stats = await db.jobs.aggregate(pipeline).to_list(length=None)

        return {
            "user_stats": stats,
            "period_days": days,
            "total_users": len(stats),
            "query_user_id": user_id,
            "timestamp": datetime.utcnow().isoformat()
        }

    except Exception as e:
        bulk_logger.log_error("admin_user_stats_error", str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve user statistics"
        )