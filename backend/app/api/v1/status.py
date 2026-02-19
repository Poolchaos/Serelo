"""
System status API for monitoring and user communication.

Provides real-time status of:
- OpenAI API (via circuit breaker)
- Database connectivity
- Redis connectivity
"""
from fastapi import APIRouter, Depends
import logging

from app.api.v1.users import get_current_user
from app.db.redis_client import get_redis_client, check_redis_health
from app.db.mongodb import get_database
from app.services.circuit_breaker_service import get_circuit_breaker

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/status", tags=["status"])


@router.get("")
async def get_system_status(current_user: dict = Depends(get_current_user)):
    """
    Get current system status.

    Returns service health for:
    - OpenAI API (circuit breaker state)
    - MongoDB (database connectivity)
    - Redis (cache/broker connectivity)

    Response format:
    {
        "services": {
            "openai": {
                "status": "operational" | "degraded" | "major_outage",
                "message": "...",
                "since": "2025-11-04T10:30:00Z"  # When status changed
            },
            "database": {"status": "operational"},
            "redis": {"status": "operational"}
        }
    }
    """
    services = {}

    # Check OpenAI via circuit breaker
    try:
        redis_client = await get_redis_client()
        circuit_breaker = await get_circuit_breaker(redis_client)
        metrics = await circuit_breaker.get_metrics()

        if metrics["status"] == "TRIPPED":
            services["openai"] = {
                "status": "degraded",
                "message": "AI provider experiencing intermittent issues. Generation requests are queued and will process automatically when service is restored.",
                "since": metrics.get("tripped_at")
            }
        else:
            services["openai"] = {
                "status": "operational",
                "message": "All systems operational",
                "last_check": metrics.get("last_check")
            }
    except Exception as e:
        logger.error(f"Failed to check OpenAI status: {e}")
        services["openai"] = {
            "status": "unknown",
            "message": "Unable to determine status"
        }

    # Check MongoDB
    try:
        db = get_database()  # Not async - returns the global instance
        # Simple ping to check connection
        await db.command("ping")
        services["database"] = {"status": "operational"}
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        services["database"] = {
            "status": "degraded",
            "message": "Database connectivity issues"
        }

    # Check Redis
    try:
        is_healthy = await check_redis_health()
        services["redis"] = {
            "status": "operational" if is_healthy else "degraded"
        }
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
        services["redis"] = {"status": "degraded"}

    return {"services": services}
