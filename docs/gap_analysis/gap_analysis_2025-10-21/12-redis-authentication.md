# Implementation Plan: Redis Authentication

**Gap ID:** GAP-S03
**Priority:** HIGH (Security)
**Category:** Security & Privacy
**Estimated Effort:** 1 day
**Dependencies:** None

---

## Overview

**Problem:** Redis is running without authentication in both development and production environments (`docker-compose.yml` and `docker-compose.prod.yml` have no `requirepass` configured). This creates a critical security vulnerability if the Redis port is exposed or accessible from untrusted networks.

**Risk Level:** HIGH
- **Task Injection:** Malicious actors can inject Celery tasks without authentication
- **Session Hijacking:** Access to session data stored in Redis
- **Data Breach:** Access to cached sensitive data (user info, API responses)
- **Cache Poisoning:** Modify cached data to serve incorrect information
- **DoS:** Flush entire Redis database with `FLUSHALL` command

**Attack Scenarios:**
1. **Internal Network Access:** If attacker gains access to internal network, Redis is fully accessible
2. **Container Escape:** If Docker container is compromised, Redis accessible via internal network
3. **Misconfigured Firewall:** If Redis port accidentally exposed to internet
4. **Development Environment Leak:** Dev credentials pushed to production without auth

---

## Current State Analysis

### docker-compose.yml (Development)

```yaml
redis:
  image: redis:6-alpine
  container_name: serelo-redis
  ports:
    - "6379:6379"  # ⚠️ Exposed without authentication
  volumes:
    - redis_data:/data
  networks:
    - serelo-network
```

**Issues:**
- No password authentication
- Port exposed to host (development convenience creates risk)
- No Redis configuration file

### docker-compose.prod.yml (Production)

```yaml
redis:
  image: redis:6-alpine
  container_name: serelo-redis-prod
  ports:
    - "6379:6379"  # ⚠️ CRITICAL: Exposed without authentication
  volumes:
    - redis_data:/data
  networks:
    - serelo-network
  restart: always
```

**Issues:**
- No password authentication in PRODUCTION
- Port potentially accessible if firewall misconfigured
- No TLS/SSL encryption for Redis connections

---

## Implementation Plan

### Phase 1: Add Redis Authentication Configuration (2 hours)

**Step 1.1: Create Redis Configuration File**

Create: `backend/redis.conf`

```conf
# Serelo Redis Configuration
# Security-focused configuration for production use

# SECURITY
# ========

# Require password for all connections
# Password will be set via environment variable in docker-compose
requirepass ${REDIS_PASSWORD}

# Disable dangerous commands in production
rename-command FLUSHDB ""
rename-command FLUSHALL ""
rename-command KEYS ""
rename-command CONFIG ""
rename-command SHUTDOWN ""
rename-command BGREWRITEAOF ""
rename-command BGSAVE ""
rename-command DEBUG ""

# Network Security
bind 0.0.0.0
protected-mode yes
port 6379

# Connection Limits
maxclients 10000
timeout 300

# PERSISTENCE
# ===========

# RDB Snapshots (for backup)
save 900 1      # After 900 sec (15 min) if at least 1 key changed
save 300 10     # After 300 sec (5 min) if at least 10 keys changed
save 60 10000   # After 60 sec if at least 10000 keys changed

dbfilename dump.rdb
dir /data

# AOF (Append Only File) - Disabled for performance
# Enable in production if data durability is critical
appendonly no

# PERFORMANCE
# ===========

# Memory Management
maxmemory 2gb
maxmemory-policy allkeys-lru  # Evict least recently used keys

# Logging
loglevel notice
logfile /var/log/redis/redis-server.log

# Slow Log (track slow queries)
slowlog-log-slower-than 10000  # Log queries slower than 10ms
slowlog-max-len 128
```

**Step 1.2: Update docker-compose.yml (Development)**

Update: `docker-compose.yml`

```yaml
redis:
  image: redis:6-alpine
  container_name: serelo-redis
  ports:
    - "6379:6379"  # Keep exposed for local development tools (RedisInsight, etc.)
  volumes:
    - redis_data:/data
    - ./backend/redis.conf:/usr/local/etc/redis/redis.conf:ro
  command: redis-server /usr/local/etc/redis/redis.conf --requirepass ${REDIS_PASSWORD}
  environment:
    - REDIS_PASSWORD=${REDIS_PASSWORD}
  networks:
    - serelo-network
  healthcheck:
    test: ["CMD", "redis-cli", "--raw", "incr", "ping"]
    interval: 10s
    timeout: 3s
    retries: 3
```

**Step 1.3: Update docker-compose.prod.yml (Production)**

Update: `docker-compose.prod.yml`

```yaml
redis:
  image: redis:6-alpine
  container_name: serelo-redis-prod
  ports:
    - "127.0.0.1:6379:6379"  # ✅ FIXED: Bind to localhost only
  volumes:
    - redis_data:/data
    - ./backend/redis.conf:/usr/local/etc/redis/redis.conf:ro
    - redis_logs:/var/log/redis  # Add log volume
  command: redis-server /usr/local/etc/redis/redis.conf --requirepass ${REDIS_PASSWORD}
  environment:
    - REDIS_PASSWORD=${REDIS_PASSWORD}
  networks:
    - serelo-network
  restart: always
  healthcheck:
    test: ["CMD", "redis-cli", "-a", "${REDIS_PASSWORD}", "ping"]
    interval: 30s
    timeout: 10s
    retries: 3
    start_period: 40s
  logging:
    driver: "json-file"
    options:
      max-size: "10m"
      max-file: "3"

volumes:
  redis_data:
  redis_logs:  # Add log volume
```

**Key Security Improvements:**
1. ✅ Password authentication required
2. ✅ Dangerous commands disabled (FLUSHALL, CONFIG, etc.)
3. ✅ Port bound to localhost only in production
4. ✅ Health checks with authentication
5. ✅ Log rotation configured

---

### Phase 2: Update Application Configuration (3 hours)

**Step 2.1: Add Redis Password to Environment Variables**

Update: `backend/.env.example`

```env
# Redis Configuration
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_PASSWORD=your-strong-redis-password-here-min-32-chars
REDIS_DB=0

# Celery Backend (uses Redis DB 1)
CELERY_BROKER_URL=redis://:${REDIS_PASSWORD}@redis:6379/0
CELERY_RESULT_BACKEND=redis://:${REDIS_PASSWORD}@redis:6379/1
```

**Step 2.2: Generate Strong Redis Password**

Add to: `backend/scripts/generate_redis_password.py`

```python
"""
Generate strong Redis password for production.
Run once during deployment setup.
"""
import secrets
import string


def generate_redis_password(length: int = 64) -> str:
    """
    Generate a cryptographically strong Redis password.

    Args:
        length: Password length (default 64 characters)

    Returns:
        Strong random password
    """
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*()-_=+[]{}|;:,.<>?"
    password = ''.join(secrets.choice(alphabet) for _ in range(length))
    return password


if __name__ == "__main__":
    password = generate_redis_password()
    print("Generated Redis Password:")
    print(password)
    print("\nAdd to .env file:")
    print(f"REDIS_PASSWORD={password}")

    # Also print URL-encoded version for Celery
    from urllib.parse import quote_plus
    encoded_password = quote_plus(password)
    print(f"\nFor Celery URLs (URL-encoded):")
    print(f"CELERY_BROKER_URL=redis://:{encoded_password}@redis:6379/0")
```

Run:
```powershell
cd backend
python scripts/generate_redis_password.py
```

**Step 2.3: Update Settings to Use Redis Password**

Update: `backend/app/core/config.py`

```python
from pydantic_settings import BaseSettings
from urllib.parse import quote_plus


class Settings(BaseSettings):
    """Application settings."""

    # Redis Configuration
    REDIS_HOST: str = "redis"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str  # Required field (no default)
    REDIS_DB: int = 0

    @property
    def redis_url(self) -> str:
        """Build Redis URL with authentication."""
        # URL-encode password to handle special characters
        encoded_password = quote_plus(self.REDIS_PASSWORD)
        return f"redis://:{encoded_password}@{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    @property
    def celery_broker_url(self) -> str:
        """Build Celery broker URL with authentication."""
        encoded_password = quote_plus(self.REDIS_PASSWORD)
        return f"redis://:{encoded_password}@{self.REDIS_HOST}:{self.REDIS_PORT}/0"

    @property
    def celery_result_backend(self) -> str:
        """Build Celery result backend URL with authentication."""
        encoded_password = quote_plus(self.REDIS_PASSWORD)
        return f"redis://:{encoded_password}@{self.REDIS_HOST}:{self.REDIS_PORT}/1"

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
```

**Step 2.4: Update Redis Client Initialization**

Update: `backend/app/core/cache.py`

```python
"""Redis cache client with authentication."""
import redis.asyncio as redis
from app.core.config import settings


# Create authenticated Redis client
redis_client = redis.from_url(
    settings.redis_url,
    encoding="utf-8",
    decode_responses=True,
    socket_connect_timeout=5,
    socket_keepalive=True,
    health_check_interval=30
)


async def get_redis() -> redis.Redis:
    """Dependency for Redis client."""
    return redis_client


async def test_redis_connection():
    """Test Redis connection with authentication."""
    try:
        await redis_client.ping()
        print("✅ Redis connection successful (authenticated)")
        return True
    except redis.AuthenticationError:
        print("❌ Redis authentication failed - check REDIS_PASSWORD")
        return False
    except redis.ConnectionError as e:
        print(f"❌ Redis connection failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Redis error: {e}")
        return False
```

**Step 2.5: Update Celery Configuration**

Update: `backend/app/core/celery_app.py`

```python
from celery import Celery
from app.core.config import settings

# Create Celery app with authenticated Redis
celery_app = Celery(
    "serelo",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend
)

# Configure Celery
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,

    # Broker settings
    broker_connection_retry_on_startup=True,
    broker_connection_retry=True,
    broker_connection_max_retries=10,

    # Result backend settings
    result_backend_transport_options={
        'master_name': 'mymaster',
        'retry_on_timeout': True,
        'socket_keepalive': True,
        'socket_keepalive_options': {
            'TCP_KEEPIDLE': 60,
            'TCP_KEEPINTVL': 10,
            'TCP_KEEPCNT': 3
        }
    }
)

# Import tasks
celery_app.autodiscover_tasks(['app.tasks'])
```

---

### Phase 3: Update Deployment & Documentation (3 hours)

**Step 3.1: Add Redis Password to Jenkins Credentials**

Create Jenkins credential:
- **ID:** `serelo-redis-password-prod`
- **Type:** Secret text
- **Value:** [Generated 64-char password]
- **Description:** Redis authentication password for production

**Step 3.2: Update Jenkinsfile to Inject Redis Password**

Update: `Jenkinsfile.api.prod`

```groovy
pipeline {
    agent any

    environment {
        REDIS_PASSWORD = credentials('serelo-redis-password-prod')
        // ... other credentials
    }

    stages {
        stage('Deploy to Production') {
            steps {
                script {
                    // Export Redis password for docker-compose
                    sh '''
                        export REDIS_PASSWORD="${REDIS_PASSWORD}"
                        docker-compose -f docker-compose.prod.yml up -d redis
                        docker-compose -f docker-compose.prod.yml up -d api
                        docker-compose -f docker-compose.prod.yml up -d celery_worker
                    '''
                }
            }
        }

        stage('Health Check') {
            steps {
                script {
                    // Test Redis connection with auth
                    sh '''
                        docker exec serelo-api-prod python -c "
                        import asyncio
                        from app.core.cache import test_redis_connection
                        asyncio.run(test_redis_connection())
                        "
                    '''
                }
            }
        }
    }
}
```

**Step 3.3: Create Deployment Checklist**

Create: `docs/deployment/REDIS_AUTH_DEPLOYMENT.md`

```markdown
# Redis Authentication Deployment Checklist

## Pre-Deployment

- [ ] Generate strong Redis password (64 characters)
- [ ] Add password to Jenkins credentials (`serelo-redis-password-prod`)
- [ ] Update production `.env` file with `REDIS_PASSWORD`
- [ ] Test Redis connection locally with authentication
- [ ] Verify Celery tasks work with authenticated Redis
- [ ] Review `redis.conf` security settings

## Deployment Steps

### Step 1: Backup Current Redis Data

```bash
# Connect to production server
ssh user@production-server

# Backup Redis data
docker exec serelo-redis-prod redis-cli BGSAVE
docker cp serelo-redis-prod:/data/dump.rdb /backup/redis-$(date +%Y%m%d).rdb
```

### Step 2: Deploy New Configuration

```bash
# Deploy updated docker-compose.prod.yml
docker-compose -f docker-compose.prod.yml pull redis
docker-compose -f docker-compose.prod.yml up -d redis

# Verify Redis is running with authentication
docker exec serelo-redis-prod redis-cli -a "${REDIS_PASSWORD}" ping
# Expected output: PONG
```

### Step 3: Test Application Connectivity

```bash
# Test API connection to Redis
docker exec serelo-api-prod python -c "
from app.core.cache import test_redis_connection
import asyncio
asyncio.run(test_redis_connection())
"

# Expected output: ✅ Redis connection successful (authenticated)
```

### Step 4: Test Celery

```bash
# Restart Celery worker with new Redis auth
docker-compose -f docker-compose.prod.yml restart celery_worker

# Check Celery logs
docker logs serelo-celery-worker-prod --tail 50

# Should see: "Connected to redis://:**@redis:6379/0"
```

### Step 5: Verify Health Checks

```bash
# Check Redis health check
docker inspect serelo-redis-prod | grep -A 10 Health

# Should show: "Status": "healthy"
```

## Post-Deployment Verification

- [ ] API can connect to Redis with authentication
- [ ] Celery tasks are executing successfully
- [ ] Session management working (test login)
- [ ] Cache reads/writes working
- [ ] Rate limiting working (uses Redis)
- [ ] Health checks passing
- [ ] No authentication errors in logs

## Rollback Procedure

If issues occur:

```bash
# Revert to previous docker-compose configuration
git checkout HEAD~1 docker-compose.prod.yml

# Restart Redis without authentication
docker-compose -f docker-compose.prod.yml up -d redis

# Restart application containers
docker-compose -f docker-compose.prod.yml restart api celery_worker
```

## Monitoring

After deployment, monitor:
- Redis connection errors in application logs
- Celery task failures
- Session storage issues (users logged out unexpectedly)
- Rate limiting failures

**Alert if:**
- Redis authentication errors > 5 in 5 minutes
- Celery connection failures > 3 in 10 minutes
```

---

## Testing

### Test 1: Verify Redis Requires Authentication

```powershell
# Try to connect without password (should fail)
docker exec serelo-redis redis-cli ping
# Expected: (error) NOAUTH Authentication required

# Connect with password (should succeed)
docker exec serelo-redis redis-cli -a "your-password" ping
# Expected: PONG
```

### Test 2: Verify Dangerous Commands Disabled

```powershell
# Try to use FLUSHALL (should fail)
docker exec serelo-redis redis-cli -a "your-password" FLUSHALL
# Expected: (error) ERR unknown command 'FLUSHALL'
```

### Test 3: Test Application Connectivity

```powershell
# Run Redis connection test
docker exec serelo-api python -c "
import asyncio
from app.core.cache import test_redis_connection
result = asyncio.run(test_redis_connection())
exit(0 if result else 1)
"

# Check exit code
if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Redis authentication working"
} else {
    Write-Host "❌ Redis authentication failed"
}
```

### Test 4: Test Celery with Authenticated Redis

```powershell
# Send test task to Celery
docker exec serelo-api python -c "
from app.tasks.test_task import test_task
result = test_task.delay()
print(f'Task ID: {result.id}')
"

# Check task result
docker exec serelo-api python -c "
from app.core.celery_app import celery_app
result = celery_app.AsyncResult('TASK_ID_FROM_ABOVE')
print(f'Status: {result.status}')
print(f'Result: {result.result}')
"
```

---

## Verification Checklist

- [ ] Redis password generated and stored securely
- [ ] `redis.conf` created with security settings
- [ ] `docker-compose.yml` updated with authentication
- [ ] `docker-compose.prod.yml` updated with authentication
- [ ] Production Redis port bound to localhost only
- [ ] Dangerous commands disabled in `redis.conf`
- [ ] Application code updated to use authenticated Redis
- [ ] Celery configured with authenticated Redis URL
- [ ] Jenkins credentials added for Redis password
- [ ] Deployment documentation created
- [ ] Health checks updated to include authentication
- [ ] Tested: Connection without password fails
- [ ] Tested: Connection with password succeeds
- [ ] Tested: Dangerous commands disabled
- [ ] Tested: Application can read/write Redis
- [ ] Tested: Celery tasks execute successfully

---

## Success Criteria

This task is complete when:

1. ✅ Redis requires password for all connections
2. ✅ Dangerous commands (FLUSHALL, CONFIG, etc.) disabled
3. ✅ Production Redis port not exposed to external networks
4. ✅ Application successfully connects with authentication
5. ✅ Celery successfully connects with authentication
6. ✅ Health checks pass with authentication
7. ✅ Deployment documentation complete
8. ✅ Tested in development environment
9. ✅ Deployed to production successfully
10. ✅ No authentication errors in logs after 24 hours

**Estimated Total Time:** 1 day (1 DevOps engineer + 1 backend engineer)

---

## Related Gaps

- **GAP-S06:** Security headers (rate limiting uses Redis)
- **GAP-S04:** Rate limiting (stores counters in Redis)
- **GAP-O01:** Monitoring (monitor Redis auth failures)
- **GAP-O02:** Backup (ensure Redis dumps are backed up)

---

**Status:** 🔴 Not Started
**Assigned To:** [TBD]
**Started:** [DATE]
**Completed:** [DATE]
**Verified By:** [TBD]
