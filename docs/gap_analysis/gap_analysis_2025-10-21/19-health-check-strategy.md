# Implementation Plan: Health Check Strategy

**Gap ID:** GAP-O03
**Priority:** HIGH (Operational Readiness)
**Category:** Operations & Infrastructure
**Estimated Effort:** 2 days
**Dependencies:** None

---

## Overview

**Problem:** Single basic `/health` endpoint exists but lacks comprehensive dependency checks and doesn't distinguish between liveness (is process alive?) and readiness (can serve traffic?). This prevents proper load balancer integration and container orchestration.

**Risk Level:** HIGH
- **Load Balancer Issues:** Can't properly route traffic to healthy instances
- **Zero-Downtime Deploy Failures:** No readiness check during startup
- **Cascading Failures:** Unhealthy dependencies not detected early
- **Monitoring Gaps:** Can't distinguish between partial and total failures

**Current State:**
```python
@app.get("/health")
async def health_check():
    return {"status": "healthy", "mongodb": True, "redis": False}
```

**Issues:**
- Single endpoint for all purposes
- No actual dependency checks (just hardcoded values)
- No startup check
- Missing MinIO, Celery, OpenAI checks

---

## Kubernetes/Load Balancer Requirements

### Three Types of Health Checks

| Check Type | Purpose | Failure Action | Typical Interval |
|------------|---------|----------------|------------------|
| **Liveness** | Is process alive? | Restart container | 10s |
| **Readiness** | Can serve traffic? | Remove from load balancer | 5s |
| **Startup** | Has initialization completed? | Don't check liveness yet | 10s |

---

## Implementation Plan

### Phase 1: Create Health Check Models (Day 1, 2 hours)

**Step 1.1: Define Health Check Response Models**

Create: `backend/app/schemas/health.py`

```python
"""
Health check response schemas.
"""
from pydantic import BaseModel, Field
from typing import Dict, Optional
from enum import Enum


class HealthStatus(str, Enum):
    """Health status values."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


class DependencyHealth(BaseModel):
    """Health status of a single dependency."""
    status: HealthStatus
    response_time_ms: Optional[float] = None
    message: Optional[str] = None
    details: Optional[Dict[str, any]] = None


class HealthCheckResponse(BaseModel):
    """Complete health check response."""
    status: HealthStatus
    timestamp: str = Field(description="ISO 8601 timestamp")
    version: str = Field(description="API version")
    uptime_seconds: float
    dependencies: Dict[str, DependencyHealth]

    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "timestamp": "2025-10-21T15:45:00Z",
                "version": "1.0.0",
                "uptime_seconds": 3600.5,
                "dependencies": {
                    "mongodb": {
                        "status": "healthy",
                        "response_time_ms": 5.2,
                        "message": "Connected"
                    },
                    "redis": {
                        "status": "healthy",
                        "response_time_ms": 2.1,
                        "message": "Connected"
                    }
                }
            }
        }
```

---

### Phase 2: Implement Dependency Checks (Day 1, 4 hours)

**Step 2.1: Create Health Check Service**

Create: `backend/app/services/health_check_service.py`

```python
"""
Health check service for monitoring dependencies.
"""
import time
import asyncio
from datetime import datetime
from typing import Dict
from motor.motor_asyncio import AsyncIOMotorDatabase
import redis.asyncio as redis
import httpx

from app.schemas.health import HealthStatus, DependencyHealth


class HealthCheckService:
    """Service for checking health of dependencies."""

    def __init__(self):
        self.startup_time = time.time()

    def get_uptime(self) -> float:
        """Get application uptime in seconds."""
        return time.time() - self.startup_time

    async def check_mongodb(self, db: AsyncIOMotorDatabase) -> DependencyHealth:
        """
        Check MongoDB health.

        Tests:
        - Connection alive (ping)
        - Database accessible
        - Response time
        """
        start = time.time()

        try:
            # Ping MongoDB
            await db.command("ping")

            # Check if we can query (test read access)
            await db.list_collection_names()

            response_time = (time.time() - start) * 1000  # Convert to ms

            return DependencyHealth(
                status=HealthStatus.HEALTHY,
                response_time_ms=round(response_time, 2),
                message="Connected and responsive"
            )

        except Exception as e:
            return DependencyHealth(
                status=HealthStatus.UNHEALTHY,
                response_time_ms=None,
                message=f"Connection failed: {str(e)}"
            )

    async def check_redis(self, redis_client: redis.Redis) -> DependencyHealth:
        """
        Check Redis health.

        Tests:
        - Connection alive (ping)
        - Can read/write
        - Response time
        """
        start = time.time()

        try:
            # Ping Redis
            pong = await redis_client.ping()

            if not pong:
                raise Exception("Ping failed")

            # Test read/write
            test_key = "health_check_test"
            await redis_client.set(test_key, "ok", ex=10)
            value = await redis_client.get(test_key)

            if value != "ok":
                raise Exception("Read/write test failed")

            response_time = (time.time() - start) * 1000

            return DependencyHealth(
                status=HealthStatus.HEALTHY,
                response_time_ms=round(response_time, 2),
                message="Connected and responsive"
            )

        except Exception as e:
            return DependencyHealth(
                status=HealthStatus.UNHEALTHY,
                response_time_ms=None,
                message=f"Connection failed: {str(e)}"
            )

    async def check_minio(self, endpoint: str) -> DependencyHealth:
        """
        Check MinIO health.

        Tests:
        - Service reachable
        - Health endpoint responds
        """
        start = time.time()

        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{endpoint}/minio/health/live")

                if response.status_code != 200:
                    raise Exception(f"Health check returned {response.status_code}")

            response_time = (time.time() - start) * 1000

            return DependencyHealth(
                status=HealthStatus.HEALTHY,
                response_time_ms=round(response_time, 2),
                message="Service available"
            )

        except Exception as e:
            return DependencyHealth(
                status=HealthStatus.UNHEALTHY,
                response_time_ms=None,
                message=f"Service unreachable: {str(e)}"
            )

    async def check_celery_workers(self, celery_app) -> DependencyHealth:
        """
        Check Celery workers health.

        Tests:
        - Active workers available
        - Workers responding to inspect
        """
        start = time.time()

        try:
            # Get active workers
            inspect = celery_app.control.inspect()

            # This is blocking, run in thread pool
            active_workers = await asyncio.to_thread(inspect.active)

            if not active_workers:
                return DependencyHealth(
                    status=HealthStatus.DEGRADED,
                    response_time_ms=None,
                    message="No active workers found",
                    details={"worker_count": 0}
                )

            worker_count = len(active_workers)
            response_time = (time.time() - start) * 1000

            return DependencyHealth(
                status=HealthStatus.HEALTHY,
                response_time_ms=round(response_time, 2),
                message=f"{worker_count} worker(s) active",
                details={"worker_count": worker_count}
            )

        except Exception as e:
            return DependencyHealth(
                status=HealthStatus.UNHEALTHY,
                response_time_ms=None,
                message=f"Cannot inspect workers: {str(e)}"
            )

    async def check_openai_api(self, api_key: str) -> DependencyHealth:
        """
        Check OpenAI API health.

        Tests:
        - API reachable
        - API key valid
        - Rate limits not exceeded
        """
        start = time.time()

        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                # List models endpoint (lightweight check)
                response = await client.get(
                    "https://api.openai.com/v1/models",
                    headers={"Authorization": f"Bearer {api_key}"}
                )

                if response.status_code == 429:
                    return DependencyHealth(
                        status=HealthStatus.DEGRADED,
                        response_time_ms=None,
                        message="Rate limit exceeded"
                    )

                if response.status_code != 200:
                    raise Exception(f"API returned {response.status_code}")

            response_time = (time.time() - start) * 1000

            return DependencyHealth(
                status=HealthStatus.HEALTHY,
                response_time_ms=round(response_time, 2),
                message="API accessible"
            )

        except Exception as e:
            return DependencyHealth(
                status=HealthStatus.DEGRADED,
                response_time_ms=None,
                message=f"API check failed: {str(e)}"
            )

    def determine_overall_status(
        self,
        dependencies: Dict[str, DependencyHealth]
    ) -> HealthStatus:
        """
        Determine overall health based on dependency health.

        Rules:
        - If any critical dependency unhealthy → UNHEALTHY
        - If any dependency degraded → DEGRADED
        - Otherwise → HEALTHY
        """
        critical_deps = ["mongodb", "redis"]

        # Check critical dependencies
        for dep_name in critical_deps:
            if dep_name in dependencies:
                if dependencies[dep_name].status == HealthStatus.UNHEALTHY:
                    return HealthStatus.UNHEALTHY

        # Check for any degraded
        for dep in dependencies.values():
            if dep.status == HealthStatus.DEGRADED:
                return HealthStatus.DEGRADED

        # Check for any unhealthy non-critical
        for dep in dependencies.values():
            if dep.status == HealthStatus.UNHEALTHY:
                return HealthStatus.DEGRADED

        return HealthStatus.HEALTHY


# Global instance
health_check_service = HealthCheckService()
```

---

### Phase 3: Create Health Check Endpoints (Day 1, 2 hours)

**Step 3.1: Implement Three Health Check Endpoints**

Update: `backend/app/api/health.py`

```python
"""
Health check endpoints for Kubernetes/load balancer integration.
"""
from fastapi import APIRouter, Depends, Response
from motor.motor_asyncio import AsyncIOMotorDatabase
import redis.asyncio as redis
from datetime import datetime

from app.core.database import get_database
from app.core.cache import get_redis
from app.core.celery_app import celery_app
from app.core.config import settings
from app.schemas.health import HealthCheckResponse, HealthStatus
from app.services.health_check_service import health_check_service

router = APIRouter()


@router.get("/health/live", tags=["Health"])
async def liveness_check():
    """
    Liveness probe: Is the process alive?

    Returns 200 if the application process is running.
    Kubernetes will restart the pod if this fails.

    This should be a lightweight check that only verifies
    the process is responsive, not dependency health.
    """
    return {
        "status": "alive",
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }


@router.get("/health/ready", response_model=HealthCheckResponse, tags=["Health"])
async def readiness_check(
    response: Response,
    db: AsyncIOMotorDatabase = Depends(get_database),
    redis_client: redis.Redis = Depends(get_redis)
):
    """
    Readiness probe: Can the service handle traffic?

    Returns 200 if service is ready to accept requests.
    Returns 503 if dependencies are unhealthy.

    Load balancers will stop routing traffic if this fails.
    """
    # Check all dependencies
    dependencies = {}

    # Critical dependencies (required for core functionality)
    dependencies["mongodb"] = await health_check_service.check_mongodb(db)
    dependencies["redis"] = await health_check_service.check_redis(redis_client)

    # Non-critical dependencies (can operate in degraded mode)
    dependencies["minio"] = await health_check_service.check_minio(
        f"http://{settings.MINIO_HOST}:{settings.MINIO_PORT}"
    )
    dependencies["celery"] = await health_check_service.check_celery_workers(celery_app)
    dependencies["openai"] = await health_check_service.check_openai_api(settings.OPENAI_API_KEY)

    # Determine overall status
    overall_status = health_check_service.determine_overall_status(dependencies)

    # Set HTTP status code based on health
    if overall_status == HealthStatus.UNHEALTHY:
        response.status_code = 503  # Service Unavailable
    elif overall_status == HealthStatus.DEGRADED:
        response.status_code = 200  # OK but degraded (still serve traffic)
    else:
        response.status_code = 200  # OK

    return HealthCheckResponse(
        status=overall_status,
        timestamp=datetime.utcnow().isoformat() + "Z",
        version=settings.VERSION,
        uptime_seconds=health_check_service.get_uptime(),
        dependencies=dependencies
    )


@router.get("/health/startup", tags=["Health"])
async def startup_check(
    response: Response,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    Startup probe: Has initialization completed?

    Returns 200 once the application has fully started.
    Kubernetes won't run liveness/readiness checks until this succeeds.

    Useful for applications with slow startup (loading models, warming caches).
    """
    try:
        # Check if critical services initialized
        await db.command("ping")

        # Check if application routes registered
        # (implicitly checked if this endpoint responds)

        return {
            "status": "started",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "uptime_seconds": health_check_service.get_uptime()
        }

    except Exception as e:
        response.status_code = 503
        return {
            "status": "starting",
            "message": f"Initialization in progress: {str(e)}",
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }


# Legacy endpoint for backward compatibility
@router.get("/health", tags=["Health"])
async def legacy_health_check():
    """
    Legacy health check endpoint.

    Redirects to /health/ready for backward compatibility.
    """
    return {
        "status": "healthy",
        "message": "Use /health/ready for detailed health check",
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }
```

**Step 3.2: Register Health Endpoints**

Update: `backend/app/main.py`

```python
from app.api import health

# Register health endpoints (no auth required)
app.include_router(health.router)
```

---

### Phase 4: Configure Load Balancer / Docker Compose (Day 2, 4 hours)

**Step 4.1: Update Docker Compose Health Checks**

Update: `docker-compose.prod.yml`

```yaml
services:
  api:
    image: serelo-api:latest
    container_name: serelo-api-prod
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health/ready"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s  # Grace period for startup
    depends_on:
      mongodb:
        condition: service_healthy
      redis:
        condition: service_healthy
    # ... rest of config

  mongodb:
    image: mongo:7.0
    container_name: serelo-mongodb-prod
    healthcheck:
      test: ["CMD", "mongosh", "--eval", "db.adminCommand('ping')"]
      interval: 10s
      timeout: 5s
      retries: 3
      start_period: 20s
    # ... rest of config

  redis:
    image: redis:6-alpine
    container_name: serelo-redis-prod
    healthcheck:
      test: ["CMD", "redis-cli", "-a", "${REDIS_PASSWORD}", "ping"]
      interval: 10s
      timeout: 3s
      retries: 3
      start_period: 10s
    # ... rest of config
```

**Step 4.2: Create Kubernetes Health Check Config (if using K8s)**

Create: `kubernetes/api-deployment.yaml`

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: serelo-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: serelo-api
  template:
    metadata:
      labels:
        app: serelo-api
    spec:
      containers:
      - name: api
        image: serelo-api:latest
        ports:
        - containerPort: 8000

        # Startup probe: Wait up to 2 minutes for startup
        startupProbe:
          httpGet:
            path: /health/startup
            port: 8000
          failureThreshold: 12
          periodSeconds: 10

        # Liveness probe: Restart if unhealthy
        livenessProbe:
          httpGet:
            path: /health/live
            port: 8000
          initialDelaySeconds: 0
          periodSeconds: 10
          timeoutSeconds: 3
          failureThreshold: 3

        # Readiness probe: Remove from service if not ready
        readinessProbe:
          httpGet:
            path: /health/ready
            port: 8000
          initialDelaySeconds: 0
          periodSeconds: 5
          timeoutSeconds: 3
          successThreshold: 1
          failureThreshold: 3

        resources:
          requests:
            memory: "512Mi"
            cpu: "500m"
          limits:
            memory: "1Gi"
            cpu: "1000m"
```

---

### Phase 5: Monitoring Integration (Day 2, 4 hours)

**Step 5.1: Add Prometheus Metrics**

Update: `backend/app/core/monitoring.py`

```python
from prometheus_client import Gauge, Histogram

# Health check metrics
health_check_status = Gauge(
    'serelo_health_check_status',
    'Overall health status (1=healthy, 0.5=degraded, 0=unhealthy)',
    ['service']
)

dependency_health = Gauge(
    'serelo_dependency_health',
    'Dependency health status (1=healthy, 0.5=degraded, 0=unhealthy)',
    ['dependency']
)

dependency_response_time = Histogram(
    'serelo_dependency_response_time_seconds',
    'Dependency response time in seconds',
    ['dependency'],
    buckets=[0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1.0]
)
```

**Step 5.2: Update Health Endpoint to Export Metrics**

```python
# In readiness_check endpoint, add:
for dep_name, dep_health in dependencies.items():
    # Update dependency health gauge
    if dep_health.status == HealthStatus.HEALTHY:
        dependency_health.labels(dependency=dep_name).set(1.0)
    elif dep_health.status == HealthStatus.DEGRADED:
        dependency_health.labels(dependency=dep_name).set(0.5)
    else:
        dependency_health.labels(dependency=dep_name).set(0.0)

    # Update response time histogram
    if dep_health.response_time_ms:
        dependency_response_time.labels(dependency=dep_name).observe(
            dep_health.response_time_ms / 1000
        )

# Update overall health gauge
if overall_status == HealthStatus.HEALTHY:
    health_check_status.labels(service='api').set(1.0)
elif overall_status == HealthStatus.DEGRADED:
    health_check_status.labels(service='api').set(0.5)
else:
    health_check_status.labels(service='api').set(0.0)
```

---

## Testing

### Test Health Checks Locally

```powershell
# Test liveness (should always return 200)
Invoke-WebRequest -Uri "http://localhost:8000/health/live"

# Test readiness (should return 200 if dependencies healthy, 503 if not)
Invoke-WebRequest -Uri "http://localhost:8000/health/ready"

# Test startup (should return 200 after initialization)
Invoke-WebRequest -Uri "http://localhost:8000/health/startup"

# Simulate unhealthy dependency (stop MongoDB)
docker stop serelo-mongodb

# Check readiness (should now return 503)
Invoke-WebRequest -Uri "http://localhost:8000/health/ready"
# Expected: 503 Service Unavailable

# Restart MongoDB
docker start serelo-mongodb

# Check readiness (should return 200 after MongoDB recovers)
Invoke-WebRequest -Uri "http://localhost:8000/health/ready"
```

### Test Docker Health Checks

```powershell
# Check container health
docker inspect serelo-api-prod | jq '.[0].State.Health'

# Should show:
# {
#   "Status": "healthy",
#   "FailingStreak": 0,
#   "Log": [...]
# }

# Simulate failure
docker exec serelo-api-prod kill -STOP 1

# Wait 30s, check again
docker inspect serelo-api-prod | jq '.[0].State.Health.Status'
# Should show: "unhealthy"

# Docker Compose will restart automatically
```

---

## Verification Checklist

- [ ] Health check service created
- [ ] Three health endpoints implemented (live, ready, startup)
- [ ] MongoDB health check implemented
- [ ] Redis health check implemented
- [ ] MinIO health check implemented
- [ ] Celery health check implemented
- [ ] OpenAI API health check implemented
- [ ] Overall status determination logic implemented
- [ ] Docker Compose health checks configured
- [ ] Kubernetes health checks configured (if applicable)
- [ ] Prometheus metrics exported
- [ ] Tested liveness check
- [ ] Tested readiness check with healthy dependencies
- [ ] Tested readiness check with unhealthy dependencies
- [ ] Tested Docker automatic restart on unhealthy
- [ ] Documentation updated

---

## Success Criteria

This task is complete when:

1. ✅ Three separate health check endpoints (liveness, readiness, startup)
2. ✅ All critical dependencies checked (MongoDB, Redis)
3. ✅ Non-critical dependencies checked (MinIO, Celery, OpenAI)
4. ✅ Unhealthy dependencies return 503 status
5. ✅ Docker Compose health checks configured
6. ✅ Load balancer integration ready
7. ✅ Prometheus metrics exported
8. ✅ Automatic container restart on unhealthy
9. ✅ Tested with simulated failures
10. ✅ Documentation complete

**Estimated Total Time:** 2 days (1 backend engineer)

---

## Related Gaps

- **GAP-O01:** Monitoring & alerting (health metrics integrated)
- **GAP-O04:** Graceful shutdown (readiness check during shutdown)
- **GAP-O02:** Backup & DR (health checks verify recovery)

---

**Status:** 🔴 Not Started
**Assigned To:** [TBD]
**Started:** [DATE]
**Completed:** [DATE]
**Verified By:** [TBD]
