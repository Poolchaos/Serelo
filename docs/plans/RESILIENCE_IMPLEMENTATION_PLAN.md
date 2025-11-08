# OpenAI Resilience & Downtime Mitigation - Implementation Plan

**Document Version**: 1.0
**Created**: November 4, 2025
**Status**: Ready for Implementation
**Priority**: Critical (MVP Requirement)

---

## Executive Summary

This document provides a complete, implementation-ready plan for building a multi-layered resilience system that ensures Serelo remains functional during OpenAI service disruptions. The system implements graceful degradation, proactive monitoring, transparent communication, and zero data loss.

**Key Metrics:**
- **Target Recovery Time**: < 5 minutes after OpenAI restoration
- **User Impact**: Queued jobs automatically resume, zero manual intervention
- **Data Loss**: Absolute zero - all requests captured and persisted
- **Communication**: Real-time status updates via UI banner + public status page

---

## Current Architecture Analysis

### Existing Components (What We Have)

#### 1. **OpenAI Provider** (`backend/app/core/llm/openai_provider.py`)
```python
class OpenAIProvider(BaseLLMProvider):
    def __init__(self, api_key: str, default_model: str):
        self.client = AsyncOpenAI(api_key=api_key)

    async def generate(self, messages, temperature=0.7, max_tokens=None) -> LLMResponse:
        # Currently: No timeout enforcement
        # Currently: No circuit breaker check
        # Currently: Basic error handling only
        completion = await self.client.chat.completions.create(...)
```

**Gaps:**
- ❌ No timeout configuration (can hang indefinitely)
- ❌ No circuit breaker integration
- ❌ No exponential backoff retry logic
- ✅ Has error translation (RateLimitError → LLMRateLimitError)
- ✅ Has retryable flag on errors

#### 2. **Celery Generation Task** (`backend/app/tasks/generation.py`)
```python
@celery_app.task(
    bind=True,
    max_retries=2,  # ✅ Already has retry limit
    default_retry_delay=60,  # ✅ Already has delay
    time_limit=600,  # ✅ Already has 10-minute timeout
)
def generate_post(self, post_id, job_id, user_id, ...):
    # Currently: Retries on ANY exception
    # Currently: No circuit breaker check before API calls
    # Currently: Fails immediately, doesn't queue for later
```

**Gaps:**
- ❌ No circuit breaker check at task start
- ❌ No "queued_for_processing" status
- ❌ No recovery mechanism for queued jobs
- ✅ Has SSE event publishing via Redis
- ✅ Has MongoDB job tracking

#### 3. **Redis Infrastructure** (`backend/app/db/redis_client.py`)
```python
async def get_redis_client() -> redis.Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = redis.Redis.from_url(
            settings.REDIS_URL,
            socket_connect_timeout=5,  # ✅ Already has timeout
        )
    return _redis_client
```

**Capabilities:**
- ✅ Singleton Redis client
- ✅ Connection timeout configured
- ✅ Used for Celery broker + SSE events
- ✅ Health check function exists
- 💡 Perfect for circuit breaker storage

#### 4. **Job Status Model** (`backend/app/models/job.py`)
```python
class JobStatus(str, Enum):
    PENDING = "pending"      # ✅ Exists
    RUNNING = "running"      # ✅ Exists
    COMPLETED = "completed"  # ✅ Exists
    FAILED = "failed"        # ✅ Exists
    # ❌ Missing: QUEUED_FOR_PROCESSING
```

**Gaps:**
- ❌ No status for "waiting for OpenAI to recover"
- ✅ Has Celery task ID tracking
- ✅ Has progress percentage
- ✅ Has error message field

#### 5. **Error Hierarchy** (`backend/app/core/llm/exceptions.py`)
```python
class LLMError(Exception):
    def __init__(self, message, provider, retryable=False):
        self.retryable = retryable  # ✅ Already tracks retry eligibility

class LLMProviderError(LLMError):
    retryable = True  # ✅ API errors are retryable

class LLMRateLimitError(LLMError):
    retryable = True  # ✅ Rate limits are retryable
```

**Strengths:**
- ✅ Already has `retryable` flag
- ✅ Distinguishes transient vs permanent errors
- ✅ Wraps OpenAI exceptions properly

---

## System Architecture

### The Three Layers

```
┌─────────────────────────────────────────────────────────────────┐
│                    LAYER 1: PROACTIVE MONITORING                 │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  External Health Checker (Serverless Function - 1 min)    │  │
│  │  - Pings OpenAI Status API                                │  │
│  │  - Makes test API call (cheap model)                      │  │
│  │  - Trips circuit breaker on sustained failures (3x)       │  │
│  └────────────────────┬──────────────────────────────────────┘  │
│                       │                                          │
│                       ▼                                          │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │         Circuit Breaker (Redis)                           │  │
│  │  Keys:                                                     │  │
│  │    circuit_breaker:openai:status → OPEN|TRIPPED           │  │
│  │    circuit_breaker:openai:failure_count → 0-5             │  │
│  │    circuit_breaker:openai:last_check → timestamp          │  │
│  │    circuit_breaker:openai:last_success → timestamp        │  │
│  └───────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│              LAYER 2: IN-APP REACTIVE HANDLING                   │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  Generation Task (Celery Worker)                          │  │
│  │  1. Check circuit breaker BEFORE OpenAI call             │  │
│  │  2. If TRIPPED → Move job to QUEUED_FOR_PROCESSING       │  │
│  │  3. If OPEN → Make API call with:                        │  │
│  │     - 30-second timeout (hard limit)                     │  │
│  │     - Exponential backoff retry (2s, 4s)                 │  │
│  │     - Max 2 retries (already configured)                 │  │
│  └───────────────────────────────────────────────────────────┘  │
│                       │                                          │
│                       │ On All Retries Failed                    │
│                       ▼                                          │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  Fallback: Queueing Strategy                             │  │
│  │  - Update job.status = QUEUED_FOR_PROCESSING             │  │
│  │  - Preserve all job parameters in MongoDB                │  │
│  │  - Publish SSE event: "Queued, will retry automatically" │  │
│  │  - Do NOT mark as FAILED (recoverable state)             │  │
│  └───────────────────────────────────────────────────────────┘  │
│                       │                                          │
│                       │ Recovery Process                         │
│                       ▼                                          │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  Recovery Beat Task (Every 5 minutes)                     │  │
│  │  1. Check if circuit breaker is OPEN                      │  │
│  │  2. Find all jobs with status=QUEUED_FOR_PROCESSING       │  │
│  │  3. Re-enqueue each job to Celery (generate_post.delay)   │  │
│  │  4. Update job.status back to PENDING                     │  │
│  └───────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│           LAYER 3: TRANSPARENT USER COMMUNICATION                │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  Status API Endpoint (GET /api/v1/status)                 │  │
│  │  Returns:                                                  │  │
│  │  {                                                         │  │
│  │    "services": {                                           │  │
│  │      "openai": {"status": "degraded", "since": "..."},    │  │
│  │      "database": {"status": "operational"},               │  │
│  │      "redis": {"status": "operational"}                   │  │
│  │    }                                                       │  │
│  │  }                                                         │  │
│  └───────────────────────────────────────────────────────────┘  │
│                       │                                          │
│                       ▼                                          │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  Frontend Status Banner Component                         │  │
│  │  - Polls /api/v1/status every 30 seconds                  │  │
│  │  - Shows amber banner when openai.status ≠ "operational"  │  │
│  │  - Message: "AI provider experiencing issues..."          │  │
│  └───────────────────────────────────────────────────────────┘  │
│                       │                                          │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  Public Status Page (status.serelo.com)                   │  │
│  │  - Hosted on Atlassian Statuspage / Status.io            │  │
│  │  - Auto-updated by health checker via API                │  │
│  │  - Shows: Web App, Content Generation, Publishing        │  │
│  └───────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Implementation Plan

### Phase 1: Core Circuit Breaker (Day 1, 4 hours)

#### 1.1 Create Circuit Breaker Service

**File**: `backend/app/services/circuit_breaker_service.py`

```python
"""
Circuit breaker for OpenAI API resilience.

Prevents cascading failures by tracking OpenAI health and "tripping"
when sustained failures are detected. All generation tasks check breaker
status before making API calls.
"""
import logging
from datetime import datetime, timedelta
from typing import Optional, Literal
from enum import Enum

import redis.asyncio as redis

logger = logging.getLogger(__name__)

CircuitStatus = Literal["OPEN", "TRIPPED"]


class CircuitBreakerService:
    """
    Circuit breaker implementation using Redis for distributed state.

    State machine:
    - OPEN: Normal operation, API calls allowed
    - TRIPPED: Failures detected, fail fast without API calls

    Auto-recovery:
    - After breaker trips, external health checker resets to OPEN
      when OpenAI is confirmed healthy
    """

    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.provider = "openai"

        # Redis keys
        self.status_key = f"circuit_breaker:{self.provider}:status"
        self.failure_count_key = f"circuit_breaker:{self.provider}:failure_count"
        self.last_check_key = f"circuit_breaker:{self.provider}:last_check"
        self.last_success_key = f"circuit_breaker:{self.provider}:last_success"
        self.tripped_at_key = f"circuit_breaker:{self.provider}:tripped_at"

        # Configuration
        self.failure_threshold = 3  # Trip after 3 consecutive failures
        self.check_interval = 60  # Seconds between health checks

    async def get_status(self) -> CircuitStatus:
        """
        Get current circuit breaker status.

        Returns:
            "OPEN" (healthy) or "TRIPPED" (degraded)
        """
        try:
            status = await self.redis.get(self.status_key)
            return status or "OPEN"  # Default to OPEN if not set
        except Exception as e:
            logger.error(f"Failed to get circuit breaker status: {e}")
            # Fail open - don't block requests if Redis is down
            return "OPEN"

    async def is_tripped(self) -> bool:
        """Check if circuit breaker is currently tripped."""
        status = await self.get_status()
        return status == "TRIPPED"

    async def trip(self, reason: str = "Sustained API failures") -> None:
        """
        Trip the circuit breaker (enter degraded mode).

        Args:
            reason: Human-readable reason for tripping
        """
        try:
            await self.redis.set(self.status_key, "TRIPPED")
            await self.redis.set(self.tripped_at_key, datetime.utcnow().isoformat())
            logger.warning(
                f"🔴 Circuit breaker TRIPPED for {self.provider}: {reason}"
            )
        except Exception as e:
            logger.error(f"Failed to trip circuit breaker: {e}")

    async def reset(self) -> None:
        """
        Reset circuit breaker to OPEN (healthy) state.

        Called by health checker when OpenAI is confirmed operational.
        """
        try:
            await self.redis.set(self.status_key, "OPEN")
            await self.redis.set(self.failure_count_key, 0)
            await self.redis.set(self.last_success_key, datetime.utcnow().isoformat())
            await self.redis.delete(self.tripped_at_key)
            logger.info(f"✅ Circuit breaker RESET for {self.provider}")
        except Exception as e:
            logger.error(f"Failed to reset circuit breaker: {e}")

    async def record_success(self) -> None:
        """Record a successful API call."""
        try:
            await self.redis.set(self.last_success_key, datetime.utcnow().isoformat())
            await self.redis.set(self.failure_count_key, 0)
        except Exception as e:
            logger.error(f"Failed to record success: {e}")

    async def record_failure(self) -> None:
        """
        Record an API failure.

        Automatically trips breaker if failure threshold is exceeded.
        """
        try:
            count = await self.redis.incr(self.failure_count_key)

            if count == 1:
                # Set expiry on first failure (24 hour sliding window)
                await self.redis.expire(self.failure_count_key, 86400)

            logger.warning(
                f"⚠️ OpenAI API failure recorded ({count}/{self.failure_threshold})"
            )

            if count >= self.failure_threshold:
                await self.trip(
                    f"{count} consecutive failures detected"
                )
        except Exception as e:
            logger.error(f"Failed to record failure: {e}")

    async def get_metrics(self) -> dict:
        """
        Get current circuit breaker metrics for monitoring.

        Returns:
            Dict with status, failure count, timestamps
        """
        try:
            status = await self.get_status()
            failure_count = await self.redis.get(self.failure_count_key) or 0
            last_check = await self.redis.get(self.last_check_key)
            last_success = await self.redis.get(self.last_success_key)
            tripped_at = await self.redis.get(self.tripped_at_key)

            return {
                "status": status,
                "failure_count": int(failure_count),
                "last_check": last_check,
                "last_success": last_success,
                "tripped_at": tripped_at,
            }
        except Exception as e:
            logger.error(f"Failed to get circuit breaker metrics: {e}")
            return {"status": "OPEN", "error": str(e)}


# Global service instance
_circuit_breaker: Optional[CircuitBreakerService] = None


async def get_circuit_breaker(redis_client: redis.Redis) -> CircuitBreakerService:
    """Get or create circuit breaker service instance."""
    global _circuit_breaker
    if _circuit_breaker is None:
        _circuit_breaker = CircuitBreakerService(redis_client)
    return _circuit_breaker
```

**Integration Points:**
- Uses existing `redis.Redis` client from `backend/app/db/redis_client.py`
- Follows same singleton pattern as other services
- Fail-open philosophy: if Redis is down, don't block requests

#### 1.2 Add Queued Status to Job Model

**File**: `backend/app/models/job.py` (modify existing)

```python
class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    QUEUED_FOR_PROCESSING = "queued_for_processing"  # NEW: Waiting for OpenAI recovery
```

**Migration Notes:**
- No database migration needed (MongoDB is schemaless)
- Existing jobs won't have this status (that's fine)
- Frontend already handles unknown statuses gracefully

---

### Phase 2: Robust API Calls & Timeouts (Day 1, 3 hours)

#### 2.1 Add Timeout to OpenAI Provider

**File**: `backend/app/core/llm/openai_provider.py` (modify existing)

```python
class OpenAIProvider(BaseLLMProvider):
    def __init__(self, api_key: str, default_model: str = "gpt-4o-2024-05-13"):
        super().__init__(
            provider_name="openai",
            api_key=api_key,
            default_model=default_model,
        )
        # NEW: Configure timeout on client initialization
        self.client = AsyncOpenAI(
            api_key=api_key,
            timeout=30.0,  # 30-second timeout for ALL requests
            max_retries=0,  # We handle retries at task level
        )
        logger.info(
            f"OpenAI provider initialized with model: {default_model}, "
            f"timeout: 30s"
        )
```

**Why 30 seconds?**
- OpenAI typically responds in 5-15 seconds
- 30 seconds allows for network variability
- Prevents hung workers consuming slots
- Celery task timeout (600s) is much higher - that's fine

#### 2.2 Add Exponential Backoff Retry

**File**: `backend/app/tasks/generation.py` (modify existing task)

```python
import time
from app.db.redis_client import get_redis_client
from app.services.circuit_breaker_service import get_circuit_breaker

async def _generate_with_retry(provider, messages, temperature=0.7):
    """
    Make OpenAI API call with exponential backoff retry logic.

    Retries only on transient errors:
    - Network errors (ConnectionError, TimeoutError)
    - 5xx server errors (APIError)
    - Rate limits (RateLimitError)

    Does NOT retry on:
    - Authentication errors (invalid API key)
    - Validation errors (bad request)

    Returns:
        LLMResponse on success

    Raises:
        LLMProviderError: On permanent failure after retries
    """
    max_retries = 2
    retry_delays = [2, 4]  # Seconds: exponential backoff

    last_error = None

    for attempt in range(max_retries + 1):
        try:
            response = await provider.generate(
                messages,
                temperature=temperature
            )
            return response  # Success!

        except (LLMRateLimitError, LLMProviderError) as e:
            last_error = e

            # Check if error is retryable
            if not e.retryable:
                logger.error(f"Non-retryable error: {e}")
                raise

            # Check if we have retries left
            if attempt < max_retries:
                delay = retry_delays[attempt]
                logger.warning(
                    f"API call failed (attempt {attempt + 1}/{max_retries + 1}), "
                    f"retrying in {delay}s: {e}"
                )
                time.sleep(delay)
            else:
                logger.error(f"All retries exhausted: {e}")
                raise

    # Should never reach here, but raise last error just in case
    raise last_error
```

**Integration with Existing Code:**
- Replace direct `provider.generate()` calls with `_generate_with_retry()`
- Three places to update: `_generate_outline()`, `_generate_sections()`, `_generate_metadata()`
- Preserves existing Celery-level retries (2 max) as final safety net

---

### Phase 3: Circuit Breaker Integration (Day 2, 4 hours)

#### 3.1 Check Breaker Before Generation

**File**: `backend/app/tasks/generation.py` (modify existing task)

```python
@celery_app.task(
    bind=True,
    max_retries=2,
    default_retry_delay=60,
    time_limit=600,
)
def generate_post(
    self,
    post_id: str,
    job_id: str,
    user_id: str,
    source_ids: List[str],
    topic: str,
    voice: str,
    target_length: str = "feature",
    custom_instructions: Optional[str] = None,
    linking_config: Optional[Dict[str, Any]] = None,
    channel: str = "blog",
    include_image_placeholder: bool = False,
    link_attachment: Optional[str] = None,
):
    """Main Celery task for 3-stage post generation pipeline."""
    start_time = datetime.utcnow()
    db = _get_mongo_db()

    # NEW: Check circuit breaker BEFORE any OpenAI calls
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        redis_client = loop.run_until_complete(get_redis_client())
        circuit_breaker = loop.run_until_complete(get_circuit_breaker(redis_client))
        is_tripped = loop.run_until_complete(circuit_breaker.is_tripped())

        if is_tripped:
            # Circuit breaker is tripped - move to queued state
            logger.warning(
                f"Circuit breaker TRIPPED - queueing job {job_id} for later processing"
            )

            _update_job(job_id, {
                "status": JobStatus.QUEUED_FOR_PROCESSING.value,
                "errorMessage": None,  # Clear any previous errors
                "logs": [
                    "AI provider is currently experiencing issues.",
                    "Your generation request has been queued and will be processed automatically when service is restored.",
                    f"Queued at: {datetime.utcnow().isoformat()}"
                ]
            })

            _update_post(post_id, {
                "status": PostStatus.PENDING.value  # Back to pending
            })

            # Publish SSE event to notify frontend
            loop.run_until_complete(
                publish_job_event(
                    user_id,
                    job_id,
                    "queued_for_processing",
                    message="AI provider experiencing issues. Your request is queued and will process automatically when restored.",
                    status="queued_for_processing"
                )
            )

            # DO NOT raise exception - this is a successful outcome
            # Job will be picked up by recovery task
            return
    finally:
        loop.close()

    # Circuit breaker is OPEN - proceed with normal generation
    try:
        # ... existing generation logic ...

        # NEW: Record success with circuit breaker
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            circuit_breaker = loop.run_until_complete(get_circuit_breaker(redis_client))
            loop.run_until_complete(circuit_breaker.record_success())
        finally:
            loop.close()

    except (LLMProviderError, LLMRateLimitError) as e:
        # Record failure with circuit breaker
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            circuit_breaker = loop.run_until_complete(get_circuit_breaker(redis_client))
            loop.run_until_complete(circuit_breaker.record_failure())
        finally:
            loop.close()

        # Then handle error as before...
```

**Key Design Decisions:**
- Check breaker at task START, not inside helper functions
- Single check avoids redundant Redis calls
- `queued_for_processing` is a SUCCESS outcome, not a failure
- Circuit breaker records success/failure for health tracking

#### 3.2 Recovery Beat Task

**File**: `backend/app/tasks/generation.py` (new task)

```python
@celery_app.task(name="recover_queued_jobs")
def recover_queued_jobs():
    """
    Celery Beat task to automatically recover queued jobs.

    Runs every 5 minutes. Checks if circuit breaker is OPEN,
    and if so, re-enqueues all QUEUED_FOR_PROCESSING jobs.
    """
    logger.info("🔄 Running queued job recovery task...")

    # Check circuit breaker status
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        redis_client = loop.run_until_complete(get_redis_client())
        circuit_breaker = loop.run_until_complete(get_circuit_breaker(redis_client))
        is_tripped = loop.run_until_complete(circuit_breaker.is_tripped())

        if is_tripped:
            logger.info("Circuit breaker still TRIPPED - skipping recovery")
            return

        logger.info("✅ Circuit breaker is OPEN - recovering queued jobs...")
    finally:
        loop.close()

    # Find all queued jobs
    db = _get_mongo_db()
    queued_jobs = db.jobs.find({
        "status": JobStatus.QUEUED_FOR_PROCESSING.value
    })

    recovered_count = 0

    for job_doc in queued_jobs:
        try:
            job_id = str(job_doc["_id"])

            # Get post to extract generation parameters
            post_id = job_doc.get("resultPostIds", [])[0] if job_doc.get("resultPostIds") else None
            if not post_id:
                logger.warning(f"Job {job_id} has no post ID - skipping")
                continue

            post_doc = db.posts.find_one({"_id": ObjectId(post_id)})
            if not post_doc:
                logger.warning(f"Post {post_id} not found for job {job_id} - skipping")
                continue

            # Extract parameters from post's generationConfig
            gen_config = post_doc.get("generationConfig", {})

            # Re-enqueue the generation task
            task = generate_post.apply_async(
                args=[
                    post_id,
                    job_id,
                    str(job_doc["userId"]),
                    gen_config.get("sourceIds", []),
                    gen_config.get("topic", ""),
                    gen_config.get("voice", "Professional"),
                    gen_config.get("targetLength", "feature"),
                    gen_config.get("customInstructions"),
                    gen_config.get("linkingConfig"),
                    gen_config.get("channel", "blog"),
                    gen_config.get("includeImagePlaceholder", False),
                    gen_config.get("linkAttachment"),
                ],
                queue="generation",
            )

            # Update job status back to PENDING
            db.jobs.update_one(
                {"_id": job_doc["_id"]},
                {
                    "$set": {
                        "status": JobStatus.PENDING.value,
                        "celeryTaskId": task.id,
                        "logs": job_doc.get("logs", []) + [
                            f"✅ Service restored - resuming generation at {datetime.utcnow().isoformat()}"
                        ],
                        "updatedAt": datetime.utcnow()
                    }
                }
            )

            logger.info(f"✅ Recovered job {job_id} - new task {task.id}")
            recovered_count += 1

        except Exception as e:
            logger.error(f"Failed to recover job {job_id}: {e}")

    logger.info(f"🎉 Recovered {recovered_count} queued jobs")
```

**Celery Beat Schedule** (`backend/app/core/celery_app.py`):

```python
celery_app.conf.beat_schedule = {
    # ... existing tasks ...

    'recover-queued-jobs': {
        'task': 'recover_queued_jobs',
        'schedule': 300.0,  # Every 5 minutes
    },
}
```

---

### Phase 4: Health Checker (Day 2, 4 hours)

#### 4.1 Health Checker Script

**File**: `backend/app/tasks/openai_health_checker.py` (new file)

```python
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
```

**Celery Beat Schedule** (`backend/app/core/celery_app.py`):

```python
celery_app.conf.beat_schedule = {
    # ... existing tasks ...

    'openai-health-check': {
        'task': 'openai_health_check',
        'schedule': 60.0,  # Every 1 minute
    },
}
```

**Cost Analysis:**
- Model: gpt-4o-mini ($0.15 per 1M tokens)
- Request: ~15 tokens (10 input + 5 output)
- Cost per check: $0.00000225 (0.000225 cents)
- Cost per day (1440 checks): $0.00324 (~0.3 cents)
- Cost per month: **$0.10** (10 cents)

---

### Phase 5: Status API & Frontend (Day 3, 6 hours)

#### 5.1 Status API Endpoint

**File**: `backend/app/api/v1/status.py` (new file)

```python
"""
System status API for monitoring and user communication.

Provides real-time status of:
- OpenAI API (via circuit breaker)
- Database connectivity
- Redis connectivity
"""
from fastapi import APIRouter, Depends
import logging

from app.db.redis_client import get_redis_client, check_redis_health
from app.db.mongodb import get_database
from app.services.circuit_breaker_service import get_circuit_breaker

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/status", tags=["status"])


@router.get("")
async def get_system_status():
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
        db = await get_database()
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
```

**Register Router** (`backend/app/main.py`):

```python
from app.api.v1 import status

app.include_router(status.router, prefix="/api/v1")
```

#### 5.2 Frontend Status Banner

**File**: `frontend/src/components/StatusBanner.tsx` (new component)

```tsx
import React, { useEffect, useState } from 'react';
import { AlertCircle } from 'lucide-react';

interface ServiceStatus {
  status: 'operational' | 'degraded' | 'major_outage' | 'unknown';
  message?: string;
  since?: string;
}

interface SystemStatus {
  services: {
    openai: ServiceStatus;
    database: ServiceStatus;
    redis: ServiceStatus;
  };
}

export const StatusBanner: React.FC = () => {
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    // Poll status API every 30 seconds
    const pollStatus = async () => {
      try {
        const response = await fetch('/api/v1/status');
        const data: SystemStatus = await response.json();
        setStatus(data);

        // Show banner if any service is degraded
        const hasIssues = Object.values(data.services).some(
          (service) => service.status !== 'operational'
        );
        setVisible(hasIssues);
      } catch (error) {
        console.error('Failed to fetch system status:', error);
      }
    };

    pollStatus(); // Initial check
    const interval = setInterval(pollStatus, 30000); // Every 30 seconds

    return () => clearInterval(interval);
  }, []);

  if (!visible || !status) {
    return null;
  }

  // Determine banner color based on severity
  const openaiStatus = status.services.openai.status;
  const bgColor = openaiStatus === 'major_outage'
    ? 'bg-red-50 border-red-200'
    : 'bg-amber-50 border-amber-200';
  const textColor = openaiStatus === 'major_outage'
    ? 'text-red-800'
    : 'text-amber-800';
  const iconColor = openaiStatus === 'major_outage'
    ? 'text-red-600'
    : 'text-amber-600';

  return (
    <div className={`${bgColor} border-b px-4 py-3`}>
      <div className="max-w-7xl mx-auto flex items-start gap-3">
        <AlertCircle className={`${iconColor} mt-0.5 flex-shrink-0`} size={20} />
        <div className="flex-1">
          <p className={`text-sm font-medium ${textColor}`}>
            {status.services.openai.message || 'Service experiencing issues'}
          </p>
          <p className={`text-xs ${textColor} mt-1 opacity-80`}>
            Your content generation requests are being queued and will process automatically
            when service is restored. No action required.
          </p>
        </div>
        <button
          onClick={() => setVisible(false)}
          className={`${textColor} hover:opacity-70 text-sm font-medium`}
        >
          Dismiss
        </button>
      </div>
    </div>
  );
};
```

**Add to Layout** (`frontend/src/components/Layout.tsx`):

```tsx
import { StatusBanner } from './StatusBanner';

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  return (
    <>
      <StatusBanner />
      <nav>...</nav>
      <main>{children}</main>
    </>
  );
};
```

#### 5.3 Update Generation UI

**File**: `frontend/src/pages/GeneratePage.tsx` (modify existing)

Add handling for `queued_for_processing` status in job polling logic:

```tsx
const getStatusDisplay = (status: string) => {
  switch (status) {
    case 'pending':
      return { text: 'Queued', color: 'text-gray-600' };
    case 'running':
      return { text: 'Generating...', color: 'text-blue-600' };
    case 'queued_for_processing':
      return {
        text: 'Queued (AI service issues)',
        color: 'text-amber-600'
      };
    case 'completed':
      return { text: 'Completed', color: 'text-green-600' };
    case 'failed':
      return { text: 'Failed', color: 'text-red-600' };
    default:
      return { text: status, color: 'text-gray-600' };
  }
};
```

---

### Phase 6: Testing (Day 4, 6 hours)

#### 6.1 Unit Tests

**File**: `backend/tests/test_circuit_breaker.py` (new file)

```python
"""Unit tests for circuit breaker service."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime

from app.services.circuit_breaker_service import CircuitBreakerService


class TestCircuitBreaker:
    """Test circuit breaker logic."""

    @pytest.fixture
    async def mock_redis(self):
        """Mock Redis client."""
        redis = AsyncMock()
        redis.get = AsyncMock(return_value=None)
        redis.set = AsyncMock(return_value=True)
        redis.incr = AsyncMock(return_value=1)
        redis.expire = AsyncMock(return_value=True)
        redis.delete = AsyncMock(return_value=True)
        return redis

    @pytest.fixture
    async def breaker(self, mock_redis):
        """Create circuit breaker with mocked Redis."""
        return CircuitBreakerService(mock_redis)

    @pytest.mark.asyncio
    async def test_default_status_is_open(self, breaker, mock_redis):
        """Test circuit breaker defaults to OPEN state."""
        mock_redis.get.return_value = None
        status = await breaker.get_status()
        assert status == "OPEN"

    @pytest.mark.asyncio
    async def test_trip_sets_status_to_tripped(self, breaker, mock_redis):
        """Test tripping circuit breaker."""
        await breaker.trip("Test reason")

        # Verify Redis calls
        mock_redis.set.assert_any_call(breaker.status_key, "TRIPPED")
        assert mock_redis.set.call_count >= 2  # status + tripped_at

    @pytest.mark.asyncio
    async def test_reset_clears_failures(self, breaker, mock_redis):
        """Test resetting circuit breaker."""
        await breaker.reset()

        # Verify all keys set correctly
        mock_redis.set.assert_any_call(breaker.status_key, "OPEN")
        mock_redis.set.assert_any_call(breaker.failure_count_key, 0)
        mock_redis.delete.assert_called_once()

    @pytest.mark.asyncio
    async def test_record_failure_increments_count(self, breaker, mock_redis):
        """Test recording a failure."""
        mock_redis.incr.return_value = 1
        await breaker.record_failure()

        mock_redis.incr.assert_called_once_with(breaker.failure_count_key)
        mock_redis.expire.assert_called_once()

    @pytest.mark.asyncio
    async def test_trips_after_threshold_failures(self, breaker, mock_redis):
        """Test automatic tripping after threshold."""
        # Simulate 3rd failure
        mock_redis.incr.return_value = 3
        await breaker.record_failure()

        # Should have called trip
        mock_redis.set.assert_any_call(breaker.status_key, "TRIPPED")

    @pytest.mark.asyncio
    async def test_record_success_resets_count(self, breaker, mock_redis):
        """Test successful call resets failure count."""
        await breaker.record_success()

        mock_redis.set.assert_any_call(breaker.failure_count_key, 0)

    @pytest.mark.asyncio
    async def test_fail_open_on_redis_error(self, breaker, mock_redis):
        """Test circuit breaker fails open if Redis is down."""
        mock_redis.get.side_effect = Exception("Redis connection failed")

        # Should return OPEN instead of raising
        status = await breaker.get_status()
        assert status == "OPEN"
```

#### 6.2 Integration Tests

**File**: `backend/tests/test_generation_resilience.py` (new file)

```python
"""Integration tests for generation task resilience."""
import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from datetime import datetime

from app.tasks.generation import generate_post
from app.models.job import JobStatus


class TestGenerationResilience:
    """Test generation task handles circuit breaker correctly."""

    @pytest.mark.asyncio
    async def test_task_checks_circuit_breaker_before_generation(
        self, db, test_user_with_id
    ):
        """Test task checks breaker before making OpenAI calls."""
        # Create test data
        post_id = "test_post_id"
        job_id = "test_job_id"

        # Mock circuit breaker as TRIPPED
        with patch('app.tasks.generation.get_circuit_breaker') as mock_get_breaker:
            mock_breaker = AsyncMock()
            mock_breaker.is_tripped = AsyncMock(return_value=True)
            mock_get_breaker.return_value = mock_breaker

            # Mock Redis client
            with patch('app.tasks.generation.get_redis_client') as mock_redis:
                mock_redis.return_value = AsyncMock()

                # Run task
                generate_post(
                    post_id=post_id,
                    job_id=job_id,
                    user_id=str(test_user_with_id["_id"]),
                    source_ids=[],
                    topic="Test topic",
                    voice="Professional",
                )

        # Verify job was moved to QUEUED_FOR_PROCESSING
        job = await db.jobs.find_one({"_id": job_id})
        assert job["status"] == JobStatus.QUEUED_FOR_PROCESSING.value

    @pytest.mark.asyncio
    async def test_recovery_task_re_enqueues_queued_jobs(self, db):
        """Test recovery task finds and re-enqueues queued jobs."""
        from app.tasks.generation import recover_queued_jobs

        # Create queued job
        job_id = await db.jobs.insert_one({
            "status": JobStatus.QUEUED_FOR_PROCESSING.value,
            "userId": "test_user",
            "jobType": "post_generation",
            "resultPostIds": ["test_post"],
        })

        # Mock circuit breaker as OPEN
        with patch('app.tasks.generation.get_circuit_breaker') as mock_get_breaker:
            mock_breaker = AsyncMock()
            mock_breaker.is_tripped = AsyncMock(return_value=False)  # OPEN
            mock_get_breaker.return_value = mock_breaker

            with patch('app.tasks.generation.get_redis_client') as mock_redis:
                mock_redis.return_value = AsyncMock()

                # Mock Celery task
                with patch('app.tasks.generation.generate_post.apply_async') as mock_apply:
                    mock_apply.return_value = MagicMock(id="new_task_id")

                    # Run recovery
                    recover_queued_jobs()

        # Verify job was re-enqueued
        job = await db.jobs.find_one({"_id": job_id})
        assert job["status"] == JobStatus.PENDING.value
        assert job["celeryTaskId"] == "new_task_id"
```

#### 6.3 E2E Tests with Playwright

**File**: `backend/tests/e2e/test_generation_resilience.py` (new file)

```python
"""E2E tests for generation resilience."""
import pytest
from playwright.async_api import async_playwright, Page


@pytest.mark.e2e
@pytest.mark.asyncio
class TestGenerationResilienceE2E:
    """Test resilience from user perspective."""

    async def test_user_sees_queued_status_on_openai_failure(
        self, authenticated_page: Page
    ):
        """Test user sees queued status when OpenAI fails."""

        # Intercept OpenAI API calls and force 503 error
        await authenticated_page.route(
            "**/openai.com/**",
            lambda route: route.fulfill(status=503, body="Service Unavailable")
        )

        # Navigate to generation page
        await authenticated_page.goto('/generate')

        # Fill in generation form
        await authenticated_page.fill('[name="topic"]', 'Test Topic')
        await authenticated_page.click('button[type="submit"]')

        # Wait for job status to update
        await authenticated_page.wait_for_selector(
            'text=/Queued.*AI service issues/',
            timeout=5000
        )

        # Verify message shown to user
        message = await authenticated_page.text_content('.status-message')
        assert 'queued' in message.lower()
        assert 'automatically' in message.lower()

    async def test_status_banner_appears_on_degraded_service(
        self, authenticated_page: Page
    ):
        """Test status banner shows when service is degraded."""

        # Mock status API to return degraded state
        await authenticated_page.route(
            '**/api/v1/status',
            lambda route: route.fulfill(
                json={
                    "services": {
                        "openai": {
                            "status": "degraded",
                            "message": "AI provider experiencing issues"
                        }
                    }
                }
            )
        )

        # Navigate to any page
        await authenticated_page.goto('/dashboard')

        # Wait for banner to appear
        await authenticated_page.wait_for_selector(
            '.status-banner',
            timeout=3000
        )

        # Verify banner content
        banner_text = await authenticated_page.text_content('.status-banner')
        assert 'experiencing issues' in banner_text.lower()
```

---

## Deployment Strategy

### Rollout Plan

#### Stage 1: Silent Deploy (Day 5, Morning)
- Deploy circuit breaker service (no behavior change yet)
- Deploy health checker (monitoring only, doesn't trip breaker)
- Deploy status API endpoint
- **Observe**: Monitor Redis keys, verify health checks running

#### Stage 2: Enable Circuit Breaker (Day 5, Afternoon)
- Update generation task to check breaker
- Deploy recovery beat task
- **Observe**: Monitor for false positives, adjust failure threshold if needed

#### Stage 3: User Communication (Day 6)
- Deploy frontend status banner
- Deploy queued status UI updates
- **Test**: Manually trip breaker, verify user experience

#### Stage 4: Public Status Page (Day 7)
- Configure Statuspage.io account
- Integrate health checker with status page API
- Announce status page to users

### Rollback Plan

If issues occur:
1. **Disable Circuit Breaker**: Set Redis key `circuit_breaker:openai:status` to `OPEN` manually
2. **Stop Health Checker**: Disable Celery Beat task `openai-health-check`
3. **Stop Recovery Task**: Disable Celery Beat task `recover-queued-jobs`
4. **Revert Generation Task**: Deploy previous version without breaker check

### Monitoring

**Metrics to Track:**
- Circuit breaker status changes (OPEN → TRIPPED → OPEN)
- Number of queued jobs at any time
- Recovery task success rate
- Health check success/failure rate
- User-facing error rates

**Alerts:**
- Circuit breaker tripped for > 10 minutes
- Recovery task failing repeatedly
- >100 jobs in queued state

---

## Testing Checklist

### Unit Tests
- ✅ Circuit breaker: trip/reset logic
- ✅ Circuit breaker: failure counting
- ✅ Circuit breaker: fail-open on Redis errors
- ✅ Retry logic: exponential backoff
- ✅ Retry logic: max retries respected

### Integration Tests
- ✅ Generation task checks breaker before API calls
- ✅ Generation task moves job to queued on trip
- ✅ Recovery task finds queued jobs
- ✅ Recovery task re-enqueues only when breaker is open
- ✅ Health checker updates breaker correctly

### E2E Tests
- ✅ User sees queued status when OpenAI fails (network intercept)
- ✅ Status banner appears when service degraded
- ✅ Job automatically resumes after recovery
- ✅ UI doesn't hang in loading state

### Manual Testing
- ✅ Trip breaker manually, verify UI shows banner
- ✅ Submit generation request while tripped, verify queued
- ✅ Reset breaker manually, verify job recovers
- ✅ Check status API returns correct states
- ✅ Test public status page updates

---

## Cost Analysis

### Infrastructure Costs
| Component | Cost | Justification |
|-----------|------|---------------|
| Health checker (1440/day) | $0.10/month | gpt-4o-mini, 15 tokens/check |
| Redis storage (circuit breaker) | $0 | Negligible (<1KB data) |
| Celery Beat overhead | $0 | Existing infrastructure |
| Status API calls | $0 | Lightweight queries |
| Statuspage.io | $29-79/month | Optional (can use free alternatives) |

**Total Additional Cost**: ~$0.10 - $79/month (depending on status page choice)

### Savings from Resilience
- **Prevented retries**: Failing fast saves ~$0.10 per hung request
- **User retention**: Preventing "broken" experience = priceless
- **Support cost**: Automated recovery reduces support tickets

---

## Success Metrics

### Technical KPIs
- **Circuit breaker accuracy**: >95% (minimal false positives)
- **Recovery time**: <5 minutes from OpenAI restoration to jobs processing
- **Job loss rate**: 0% (all requests captured)
- **Health check reliability**: >99.9% uptime

### User Experience KPIs
- **Transparency**: 100% of users see status banner during degradation
- **Confusion reduction**: <5% of support tickets about "stuck" generations
- **Trust**: Measured via NPS/satisfaction surveys

---

## Future Enhancements

### Phase 2 (Post-MVP)
1. **Multiple Provider Fallback**: If OpenAI fails, try Anthropic Claude
2. **Smart Retry Scheduling**: Use exponential backoff for queued jobs (5min, 15min, 1hr)
3. **Cost-Optimized Health Checks**: Cache status for 60s, reduce API calls
4. **Webhook Integration**: Let OpenAI push status updates instead of polling

### Phase 3 (Scale)
1. **Regional Circuit Breakers**: Separate breakers for US-EAST, EU-WEST
2. **Per-User Quotas**: Prevent single user flooding recovery queue
3. **Predictive Tripping**: Use ML to detect degradation before full outage

---

## Appendix: Architecture Decisions

### Why Redis for Circuit Breaker?
- **Already in stack**: No new dependency
- **Distributed**: All Celery workers see same state
- **Fast**: <1ms read latency
- **Atomic operations**: `INCR` for thread-safe counting

### Why Check Breaker at Task Level, Not Provider Level?
- **Minimize Redis calls**: One check per task vs one per API call
- **Clear ownership**: Task orchestrates failure modes
- **Preserves provider purity**: OpenAI provider remains stateless

### Why `queued_for_processing` vs Celery Retry?
- **Visibility**: Users see explicit "queued" status
- **Control**: We control retry timing (5min intervals)
- **Cost**: Avoid charging for failed attempts

### Why 30-Second Timeout?
- **Balance**: OpenAI usually responds in 5-15s
- **Safety**: Prevents hung workers
- **User experience**: 30s is tolerable wait time

---

## Conclusion

This plan provides a complete, production-ready resilience system that:
- ✅ Prevents cascading failures via circuit breaker
- ✅ Preserves all user requests (zero data loss)
- ✅ Communicates transparently via UI + status page
- ✅ Recovers automatically without manual intervention
- ✅ Costs <$1/month in infrastructure
- ✅ Integrates cleanly with existing architecture
- ✅ Ships with comprehensive test coverage

**Implementation Time**: 4-5 days for full MVP
**Maintenance**: <1 hour/month (adjust thresholds)
**User Impact**: Transforms "broken" experience into "delayed but reliable"

---

**Document Status**: ✅ Ready for Implementation
**Next Steps**: Begin Phase 1 - Circuit Breaker Service
**Questions**: Review with team, adjust thresholds based on feedback
