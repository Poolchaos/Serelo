"""
OpenAI health checker - runs externally to monitor API health.

Can be deployed as:
- AWS Lambda (scheduled via EventBridge)
- Google Cloud Function (scheduled via Cloud Scheduler)
- Standalone cron job (docker exec)
- Celery Beat task (for simplicity in MVP)
"""
import asyncio
import logging
import os
from datetime import datetime

from openai import AsyncOpenAI, OpenAIError, APIError, RateLimitError

from app.db.redis_client import get_redis_client
from app.services.circuit_breaker_service import get_circuit_breaker

logger = logging.getLogger(__name__)


async def check_openai_health() -> bool:
    """
    Perform comprehensive OpenAI health check.

    Checks:
    1. Can connect to OpenAI API
    2. Can make a lightweight API call (gpt-4o-mini for cost savings)

    Returns:
        True if OpenAI is healthy, False otherwise
    """
    try:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            logger.error("OPENAI_API_KEY not set")
            return False

        client = AsyncOpenAI(
            api_key=api_key,
            timeout=10.0,  # 10-second timeout for health check
        )

        # Make a VERY cheap test call (gpt-4o-mini, 10 tokens max)
        response = await client.chat.completions.create(
            model="gpt-4o-mini",  # Cheapest model
            messages=[
                {"role": "user", "content": "ping"}  # Minimal prompt
            ],
            max_tokens=5,  # Minimal response
        )

        # Check response is valid
        if not response.choices or not response.choices[0].message.content:
            logger.warning("OpenAI health check returned empty response")
            return False

        logger.info("✅ OpenAI health check PASSED")
        return True

    except (RateLimitError, APIError, OpenAIError) as e:
        logger.warning(f"❌ OpenAI health check FAILED: {e}")
        return False
    except Exception as e:
        logger.error(f"❌ OpenAI health check ERROR: {e}")
        return False


async def run_health_check():
    """
    Run health check and update circuit breaker.

    Logic:
    - If OpenAI is healthy → reset circuit breaker
    - If OpenAI is unhealthy → record failure (will trip after 3 failures)
    """
    redis_client = await get_redis_client()
    circuit_breaker = await get_circuit_breaker(redis_client)

    is_healthy = await check_openai_health()

    if is_healthy:
        # OpenAI is healthy - reset circuit breaker
        await circuit_breaker.reset()
    else:
        # OpenAI is unhealthy - record failure
        await circuit_breaker.record_failure()


# Celery task wrapper (for MVP - can be externalized later)
from app.core.celery_app import celery_app

@celery_app.task(name="openai_health_check")
def openai_health_check_task():
    """Celery Beat task to run OpenAI health checks."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(run_health_check())
    finally:
        loop.close()
