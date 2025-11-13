# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Health Check Endpoints

Provides health and readiness endpoints for:
- Load balancers (AWS ALB, GCP Load Balancer, etc.)
- Kubernetes liveness/readiness probes
- Monitoring systems (Datadog, New Relic, etc.)
- Uptime monitoring (Pingdom, UptimeRobot, etc.)

Endpoints:
- /health: Simple liveness check (always returns 200 if app is running)
- /ready: Readiness check (verifies dependencies: MongoDB, Redis, S3)
"""
import logging
import time
from typing import Dict, Any

from fastapi import APIRouter, status, Depends
from fastapi.responses import JSONResponse
from motor.motor_asyncio import AsyncIOMotorDatabase
from redis.asyncio import Redis

from app.db.mongodb import get_database
from app.db.redis import get_redis
from app.core.config import settings

logger = logging.getLogger(__name__)
router = APIRouter(tags=["health"])

# Track application start time for uptime calculation
_app_start_time = time.time()


@router.get("/health", status_code=status.HTTP_200_OK)
async def health_check() -> Dict[str, str]:
    """
    Basic health check endpoint (liveness probe).
    
    Returns 200 OK if the application is running.
    Does not check dependencies - use /ready for that.
    
    Use this for:
    - Load balancer health checks
    - Kubernetes liveness probe
    - Simple uptime monitoring
    
    Response:
        {
            "status": "healthy",
            "timestamp": "2025-11-13T15:30:00Z"
        }
    """
    from datetime import datetime
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }


@router.get("/ready", status_code=status.HTTP_200_OK)
async def readiness_check(
    db: AsyncIOMotorDatabase = Depends(get_database),
    redis: Redis = Depends(get_redis)
) -> JSONResponse:
    """
    Readiness check endpoint with dependency verification.
    
    Checks:
    1. MongoDB connection and basic query
    2. Redis connection and ping
    3. S3/MinIO connection (optional - won't fail if unavailable)
    
    Returns:
    - 200 OK if all critical dependencies are healthy
    - 503 Service Unavailable if any critical dependency fails
    
    Use this for:
    - Kubernetes readiness probe
    - Before allowing traffic to new instances
    - Monitoring dependency health
    
    Response (healthy):
        {
            "status": "ready",
            "checks": {
                "mongodb": "healthy",
                "redis": "healthy",
                "s3": "healthy"
            },
            "uptime_seconds": 3600,
            "timestamp": "2025-11-13T15:30:00Z"
        }
    
    Response (unhealthy):
        {
            "status": "not_ready",
            "checks": {
                "mongodb": "unhealthy",
                "redis": "healthy",
                "s3": "unknown"
            },
            "errors": ["MongoDB connection failed"],
            "uptime_seconds": 3600,
            "timestamp": "2025-11-13T15:30:00Z"
        }
    """
    from datetime import datetime
    
    checks: Dict[str, str] = {}
    errors: list[str] = []
    overall_status = "ready"
    
    # Calculate uptime
    uptime_seconds = int(time.time() - _app_start_time)
    
    # Check MongoDB
    try:
        # Perform a simple query to verify connection
        await db.command("ping")
        checks["mongodb"] = "healthy"
        logger.debug("MongoDB health check: PASS")
    except Exception as e:
        checks["mongodb"] = "unhealthy"
        errors.append(f"MongoDB connection failed: {str(e)}")
        overall_status = "not_ready"
        logger.error(f"MongoDB health check: FAIL - {e}")
    
    # Check Redis
    try:
        await redis.ping()
        checks["redis"] = "healthy"
        logger.debug("Redis health check: PASS")
    except Exception as e:
        checks["redis"] = "unhealthy"
        errors.append(f"Redis connection failed: {str(e)}")
        overall_status = "not_ready"
        logger.error(f"Redis health check: FAIL - {e}")
    
    # Check S3/MinIO (non-critical)
    try:
        from miniopy_async import Minio
        s3_client = Minio(
            settings.S3_ENDPOINT.replace("http://", "").replace("https://", ""),
            access_key=settings.S3_ACCESS_KEY,
            secret_key=settings.S3_SECRET_KEY,
            secure=settings.S3_ENDPOINT.startswith("https://")
        )
        # Check if bucket exists
        bucket_exists = await s3_client.bucket_exists(settings.S3_BUCKET_NAME)
        if bucket_exists:
            checks["s3"] = "healthy"
            logger.debug("S3 health check: PASS")
        else:
            checks["s3"] = "degraded"
            logger.warning(f"S3 bucket {settings.S3_BUCKET_NAME} not found")
    except Exception as e:
        checks["s3"] = "unknown"
        # S3 failure is not critical - don't mark overall status as not_ready
        logger.warning(f"S3 health check: SKIP - {e}")
    
    # Build response
    response_data: Dict[str, Any] = {
        "status": overall_status,
        "checks": checks,
        "uptime_seconds": uptime_seconds,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }
    
    if errors:
        response_data["errors"] = errors
    
    # Return 503 if not ready, 200 if ready
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE if overall_status == "not_ready" else status.HTTP_200_OK
    
    return JSONResponse(
        status_code=status_code,
        content=response_data
    )


@router.get("/version", status_code=status.HTTP_200_OK)
async def version_info() -> Dict[str, Any]:
    """
    Application version and environment information.
    
    Useful for:
    - Verifying deployments
    - Debugging environment-specific issues
    - Monitoring deployment versions
    
    Response:
        {
            "version": "1.0.0",
            "environment": "production",
            "python_version": "3.11.3",
            "uptime_seconds": 3600
        }
    """
    import sys
    
    uptime_seconds = int(time.time() - _app_start_time)
    
    return {
        "version": "1.0.0",  # TODO: Read from package.json or version file
        "environment": settings.ENVIRONMENT,
        "python_version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "uptime_seconds": uptime_seconds
    }
