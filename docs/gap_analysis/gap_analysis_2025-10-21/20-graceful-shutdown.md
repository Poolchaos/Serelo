# Implementation Plan: Graceful Shutdown

**Gap ID:** GAP-O04
**Priority:** HIGH (Operational Readiness)
**Category:** Operations & Infrastructure
**Estimated Effort:** 1 day
**Dependencies:** GAP-O03 (Health Check Strategy)

---

## Overview

**Problem:** Application doesn't handle SIGTERM signal properly, leading to abrupt shutdowns that can:
- Drop in-flight requests (poor user experience)
- Leave database transactions incomplete (data corruption risk)
- Abandon background tasks mid-execution (inconsistent state)
- Cause connection pool leaks (resource exhaustion)

**Risk Level:** HIGH
- **Data Loss Risk:** In-flight requests dropped without response
- **State Corruption:** Background tasks interrupted mid-execution
- **Poor UX:** Users see timeout errors during deployments
- **Resource Leaks:** Connections not cleaned up properly

**Current Behavior:**
```bash
# Docker stop sends SIGTERM, waits 10s, then SIGKILL
docker stop serelo-api
# Application immediately stops, no cleanup
```

**Issues:**
- No SIGTERM signal handler registered
- Uvicorn default behavior: immediate shutdown
- In-flight requests dropped mid-processing
- No coordination with readiness probe

---

## Graceful Shutdown Requirements

### Shutdown Sequence (Target: <30 seconds)

```
SIGTERM received
    ↓
[Step 1] Stop accepting new requests (mark as not ready)
    ↓ (0-5 seconds)
[Step 2] Finish processing in-flight requests
    ↓ (5-25 seconds, max 30s timeout)
[Step 3] Cancel remaining background tasks gracefully
    ↓ (5 seconds)
[Step 4] Close all connections (DB, Redis, HTTP clients)
    ↓ (5 seconds)
[Step 5] Exit process with code 0
```

### Kubernetes Integration

```yaml
# Pod lifecycle
terminationGracePeriodSeconds: 60  # Total time before SIGKILL
preStop:
  exec:
    command: ["/bin/sh", "-c", "sleep 5"]  # Wait for load balancer to notice
```

**Why preStop Sleep?**
- Load balancers need time to stop routing traffic
- Readiness probe runs every 5s
- Sleep 5s ensures at least one failing probe before shutdown starts

---

## Implementation Plan

### Phase 1: Create Shutdown Manager (4 hours)

**Step 1.1: Create Shutdown State Manager**

Create: `backend/app/core/shutdown.py`

```python
"""
Graceful shutdown manager for handling SIGTERM signals.
"""
import asyncio
import signal
import logging
from typing import Callable, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class ShutdownManager:
    """
    Manages graceful shutdown of the application.

    Responsibilities:
    1. Register signal handlers (SIGTERM, SIGINT)
    2. Track shutdown state (accepting requests or not)
    3. Coordinate shutdown sequence
    4. Track in-flight requests
    5. Execute cleanup callbacks
    """

    def __init__(self, shutdown_timeout: int = 30):
        self.shutdown_timeout = shutdown_timeout
        self.is_shutting_down = False
        self.shutdown_initiated_at: Optional[datetime] = None
        self.in_flight_requests = 0
        self.cleanup_callbacks: List[Callable] = []

        # Track why shutdown was initiated
        self.shutdown_reason: Optional[str] = None

    def register_signal_handlers(self):
        """Register SIGTERM and SIGINT handlers."""
        signal.signal(signal.SIGTERM, self._handle_shutdown_signal)
        signal.signal(signal.SIGINT, self._handle_shutdown_signal)
        logger.info("Registered shutdown signal handlers (SIGTERM, SIGINT)")

    def _handle_shutdown_signal(self, signum, frame):
        """Handle shutdown signal."""
        signal_name = "SIGTERM" if signum == signal.SIGTERM else "SIGINT"
        logger.warning(f"Received {signal_name} signal, initiating graceful shutdown")

        self.shutdown_reason = signal_name
        self.is_shutting_down = True
        self.shutdown_initiated_at = datetime.utcnow()

    def add_cleanup_callback(self, callback: Callable):
        """
        Add a cleanup callback to be called during shutdown.

        Callback can be sync or async function.
        """
        self.cleanup_callbacks.append(callback)
        logger.debug(f"Registered cleanup callback: {callback.__name__}")

    def request_started(self):
        """Track that a request has started processing."""
        self.in_flight_requests += 1

    def request_finished(self):
        """Track that a request has finished processing."""
        self.in_flight_requests = max(0, self.in_flight_requests - 1)

    def is_accepting_requests(self) -> bool:
        """Check if the application should accept new requests."""
        return not self.is_shutting_down

    async def wait_for_in_flight_requests(self):
        """
        Wait for in-flight requests to complete.

        Waits up to shutdown_timeout seconds, checking every 1 second.
        """
        logger.info(f"Waiting for {self.in_flight_requests} in-flight requests to complete")

        start_time = asyncio.get_event_loop().time()

        while self.in_flight_requests > 0:
            elapsed = asyncio.get_event_loop().time() - start_time

            if elapsed >= self.shutdown_timeout:
                logger.warning(
                    f"Shutdown timeout reached ({self.shutdown_timeout}s), "
                    f"{self.in_flight_requests} requests still in-flight"
                )
                break

            logger.info(
                f"Waiting for {self.in_flight_requests} requests "
                f"(elapsed: {elapsed:.1f}s / {self.shutdown_timeout}s)"
            )
            await asyncio.sleep(1)

        if self.in_flight_requests == 0:
            logger.info("All in-flight requests completed")
        else:
            logger.warning(f"Forcing shutdown with {self.in_flight_requests} requests remaining")

    async def execute_cleanup_callbacks(self):
        """Execute all registered cleanup callbacks."""
        logger.info(f"Executing {len(self.cleanup_callbacks)} cleanup callbacks")

        for callback in self.cleanup_callbacks:
            try:
                callback_name = callback.__name__
                logger.debug(f"Executing cleanup: {callback_name}")

                # Handle both sync and async callbacks
                if asyncio.iscoroutinefunction(callback):
                    await callback()
                else:
                    callback()

                logger.debug(f"Cleanup complete: {callback_name}")

            except Exception as e:
                logger.error(f"Cleanup callback failed: {callback.__name__}: {e}", exc_info=True)

    async def shutdown(self):
        """
        Execute graceful shutdown sequence.

        Steps:
        1. Mark as shutting down (stop accepting new requests)
        2. Wait for in-flight requests
        3. Execute cleanup callbacks
        4. Log shutdown summary
        """
        logger.warning("=" * 60)
        logger.warning("GRACEFUL SHUTDOWN INITIATED")
        logger.warning(f"Reason: {self.shutdown_reason}")
        logger.warning(f"In-flight requests: {self.in_flight_requests}")
        logger.warning("=" * 60)

        # Step 1: Already marked as shutting down in signal handler

        # Step 2: Wait for in-flight requests
        if self.in_flight_requests > 0:
            await self.wait_for_in_flight_requests()

        # Step 3: Execute cleanup callbacks
        await self.execute_cleanup_callbacks()

        # Step 4: Log summary
        shutdown_duration = (
            (datetime.utcnow() - self.shutdown_initiated_at).total_seconds()
            if self.shutdown_initiated_at else 0
        )

        logger.warning("=" * 60)
        logger.warning("GRACEFUL SHUTDOWN COMPLETE")
        logger.warning(f"Duration: {shutdown_duration:.2f}s")
        logger.warning(f"Remaining requests: {self.in_flight_requests}")
        logger.warning("=" * 60)


# Global instance
shutdown_manager = ShutdownManager(shutdown_timeout=30)
```

---

### Phase 2: Integrate with FastAPI (2 hours)

**Step 2.1: Create Request Tracking Middleware**

Create: `backend/app/middleware/shutdown_middleware.py`

```python
"""
Middleware to track in-flight requests during shutdown.
"""
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from app.core.shutdown import shutdown_manager


class ShutdownMiddleware(BaseHTTPMiddleware):
    """
    Middleware to track in-flight requests and reject requests during shutdown.
    """

    async def dispatch(self, request: Request, call_next):
        """Process request with shutdown tracking."""

        # Check if accepting requests
        if not shutdown_manager.is_accepting_requests():
            # Return 503 Service Unavailable during shutdown
            return Response(
                content="Service is shutting down, please retry",
                status_code=503,
                headers={"Retry-After": "30"}
            )

        # Track request start
        shutdown_manager.request_started()

        try:
            # Process request
            response = await call_next(request)
            return response

        finally:
            # Track request finish
            shutdown_manager.request_finished()
```

**Step 2.2: Update Main Application**

Update: `backend/app/main.py`

```python
"""
FastAPI application with graceful shutdown support.
"""
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
import logging

from app.core.shutdown import shutdown_manager
from app.middleware.shutdown_middleware import ShutdownMiddleware
from app.core.database import connect_to_mongo, close_mongo_connection
from app.core.cache import connect_to_redis, close_redis_connection

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.

    Handles:
    - Startup: Connect to dependencies, register signal handlers
    - Shutdown: Execute graceful shutdown sequence
    """
    # Startup
    logger.info("Application startup initiated")

    # Connect to databases
    await connect_to_mongo()
    await connect_to_redis()

    # Register signal handlers
    shutdown_manager.register_signal_handlers()

    # Register cleanup callbacks
    shutdown_manager.add_cleanup_callback(cleanup_database_connections)
    shutdown_manager.add_cleanup_callback(cleanup_http_clients)
    shutdown_manager.add_cleanup_callback(cleanup_background_tasks)

    logger.info("Application startup complete")

    yield  # Application runs here

    # Shutdown
    logger.info("Application shutdown initiated")

    # Execute graceful shutdown
    if shutdown_manager.is_shutting_down:
        await shutdown_manager.shutdown()
    else:
        # Manual shutdown (not via signal)
        shutdown_manager.is_shutting_down = True
        await shutdown_manager.shutdown()

    logger.info("Application shutdown complete")


# Create app with lifespan
app = FastAPI(
    title="Serelo API",
    version="1.0.0",
    lifespan=lifespan
)

# Add shutdown middleware (must be early in middleware stack)
app.add_middleware(ShutdownMiddleware)

# ... rest of middleware and routes


async def cleanup_database_connections():
    """Cleanup callback: Close database connections."""
    logger.info("Closing database connections")

    try:
        await close_mongo_connection()
        await close_redis_connection()
        logger.info("Database connections closed")
    except Exception as e:
        logger.error(f"Error closing database connections: {e}")


async def cleanup_http_clients():
    """Cleanup callback: Close HTTP clients (OpenAI, httpx, etc.)."""
    logger.info("Closing HTTP clients")

    try:
        # Close OpenAI client if exists
        from app.core.openai_client import openai_client
        if hasattr(openai_client, 'close'):
            await openai_client.close()

        logger.info("HTTP clients closed")
    except Exception as e:
        logger.error(f"Error closing HTTP clients: {e}")


async def cleanup_background_tasks():
    """Cleanup callback: Cancel pending background tasks."""
    logger.info("Cancelling background tasks")

    try:
        # Get all tasks
        tasks = [t for t in asyncio.all_tasks() if not t.done()]

        if tasks:
            logger.info(f"Cancelling {len(tasks)} pending tasks")
            for task in tasks:
                task.cancel()

            # Wait for cancellation (with timeout)
            await asyncio.wait(tasks, timeout=5)

        logger.info("Background tasks cancelled")
    except Exception as e:
        logger.error(f"Error cancelling background tasks: {e}")
```

---

### Phase 3: Update Readiness Probe (1 hour)

**Step 3.1: Update Health Check to Respect Shutdown State**

Update: `backend/app/api/health.py`

```python
from app.core.shutdown import shutdown_manager

@router.get("/health/ready", response_model=HealthCheckResponse, tags=["Health"])
async def readiness_check(
    response: Response,
    db: AsyncIOMotorDatabase = Depends(get_database),
    redis_client: redis.Redis = Depends(get_redis)
):
    """
    Readiness probe: Can the service handle traffic?

    Returns 503 during graceful shutdown to stop receiving new traffic.
    """

    # Check if shutting down
    if shutdown_manager.is_shutting_down:
        response.status_code = 503
        return HealthCheckResponse(
            status=HealthStatus.UNHEALTHY,
            timestamp=datetime.utcnow().isoformat() + "Z",
            version=settings.VERSION,
            uptime_seconds=health_check_service.get_uptime(),
            dependencies={
                "shutdown": DependencyHealth(
                    status=HealthStatus.UNHEALTHY,
                    message=f"Graceful shutdown in progress ({shutdown_manager.in_flight_requests} requests remaining)"
                )
            }
        )

    # Normal readiness check (existing code)
    # ...
```

---

### Phase 4: Configure Docker & Kubernetes (1 hour)

**Step 4.1: Update Docker Compose**

Update: `docker-compose.prod.yml`

```yaml
services:
  api:
    image: serelo-api:latest
    container_name: serelo-api-prod

    # Shutdown configuration
    stop_grace_period: 60s  # Wait 60s for graceful shutdown before SIGKILL

    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health/ready"]
      interval: 5s
      timeout: 3s
      retries: 3
      start_period: 40s

    # ... rest of config
```

**Step 4.2: Update Kubernetes Deployment**

Update: `kubernetes/api-deployment.yaml`

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: serelo-api
spec:
  replicas: 3
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0  # Never have all replicas unavailable
  template:
    metadata:
      labels:
        app: serelo-api
    spec:
      terminationGracePeriodSeconds: 60  # Total time before SIGKILL

      containers:
      - name: api
        image: serelo-api:latest

        lifecycle:
          preStop:
            exec:
              # Wait 5s for load balancer to stop routing traffic
              command: ["/bin/sh", "-c", "sleep 5"]

        readinessProbe:
          httpGet:
            path: /health/ready
            port: 8000
          periodSeconds: 5
          failureThreshold: 1  # Immediately mark as not ready on first failure

        # ... rest of config
```

---

## Testing

### Test Graceful Shutdown Locally

**Test Script:** `test_graceful_shutdown.py`

```python
"""
Test graceful shutdown behavior.
"""
import httpx
import asyncio
import subprocess
import time


async def make_long_request():
    """Make a request that takes 10 seconds."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.get("http://localhost:8000/api/v1/posts/generate")
            print(f"Request completed: {response.status_code}")
            return response
        except Exception as e:
            print(f"Request failed: {e}")
            return None


async def test_graceful_shutdown():
    """Test graceful shutdown with in-flight requests."""

    print("1. Starting 3 long-running requests...")

    # Start requests in background
    tasks = [make_long_request() for _ in range(3)]
    request_tasks = [asyncio.create_task(task) for task in tasks]

    # Wait 2 seconds for requests to start
    await asyncio.sleep(2)

    print("2. Sending SIGTERM to API container...")
    subprocess.run(["docker", "kill", "--signal=SIGTERM", "serelo-api"])

    print("3. Waiting for requests to complete...")
    results = await asyncio.gather(*request_tasks)

    # Check results
    successful = sum(1 for r in results if r and r.status_code == 200)
    print(f"4. Results: {successful}/3 requests completed successfully")

    # Expected: All 3 requests should complete before shutdown
    assert successful == 3, "Not all requests completed during graceful shutdown"


if __name__ == "__main__":
    asyncio.run(test_graceful_shutdown())
```

**Run Test:**

```powershell
# Terminal 1: Start API
docker-compose up api

# Terminal 2: Run test
python test_graceful_shutdown.py

# Check logs
docker logs serelo-api

# Expected log output:
# WARNING:app.core.shutdown:Received SIGTERM signal, initiating graceful shutdown
# INFO:app.core.shutdown:Waiting for 3 in-flight requests to complete
# INFO:app.core.shutdown:Waiting for 2 requests (elapsed: 5.1s / 30s)
# INFO:app.core.shutdown:All in-flight requests completed
# INFO:app.core.shutdown:Executing 3 cleanup callbacks
# WARNING:app.core.shutdown:GRACEFUL SHUTDOWN COMPLETE
```

### Test Shutdown Timeout

```powershell
# Create endpoint that never completes
# Add to app/api/debug.py:

@router.get("/debug/hang")
async def hang():
    """Endpoint that hangs forever (for testing shutdown timeout)."""
    await asyncio.sleep(9999)
    return {"status": "completed"}

# Test:
# 1. Make request to /debug/hang
curl http://localhost:8000/api/v1/debug/hang

# 2. Send SIGTERM
docker kill --signal=SIGTERM serelo-api

# 3. Check logs
docker logs serelo-api

# Expected: After 30s timeout, shutdown completes with warning
# WARNING:app.core.shutdown:Shutdown timeout reached (30s), 1 requests still in-flight
```

---

## Verification Checklist

- [ ] Shutdown manager implemented
- [ ] Signal handlers registered (SIGTERM, SIGINT)
- [ ] Shutdown middleware tracks in-flight requests
- [ ] Readiness probe returns 503 during shutdown
- [ ] Cleanup callbacks registered
- [ ] Database connection cleanup implemented
- [ ] HTTP client cleanup implemented
- [ ] Background task cleanup implemented
- [ ] Docker stop_grace_period configured (60s)
- [ ] Kubernetes terminationGracePeriodSeconds configured (60s)
- [ ] Kubernetes preStop hook configured (5s sleep)
- [ ] Tested with in-flight requests (all complete)
- [ ] Tested shutdown timeout (force shutdown after 30s)
- [ ] Tested readiness probe fails immediately on shutdown
- [ ] Zero request drops during rolling deployment

---

## Success Criteria

This task is complete when:

1. ✅ SIGTERM signal handler registered
2. ✅ In-flight requests tracked accurately
3. ✅ All in-flight requests complete before shutdown (or timeout after 30s)
4. ✅ Readiness probe returns 503 immediately on shutdown
5. ✅ Cleanup callbacks execute (DB, Redis, HTTP clients closed)
6. ✅ Docker graceful shutdown works (60s grace period)
7. ✅ Kubernetes graceful shutdown works (preStop hook + 60s grace)
8. ✅ Zero request drops during rolling deployment
9. ✅ Shutdown completes in <30s under normal conditions
10. ✅ Logs clearly show shutdown sequence

**Estimated Total Time:** 1 day (1 backend engineer)

---

## Related Gaps

- **GAP-O03:** Health check strategy (readiness probe integration)
- **GAP-O01:** Monitoring (track shutdown duration, dropped requests)
- **GAP-O08:** Chaos engineering (test shutdown during high load)

---

**Status:** 🔴 Not Started
**Assigned To:** [TBD]
**Started:** [DATE]
**Completed:** [DATE]
**Verified By:** [TBD]
