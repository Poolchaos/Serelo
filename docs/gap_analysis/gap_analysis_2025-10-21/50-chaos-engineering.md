# Implementation Plan 50: Chaos Engineering & Resilience Testing

**Target Gap:** GAP-O08
**Priority:** MEDIUM - Operations
**Estimated Effort:** 2 weeks (SRE + QA engineer)
**Owner:** SRE team + QA

## Overview

Test system resilience under failure conditions to identify weaknesses and improve reliability. Simulates real-world outages.

## Objectives

1. Define failure scenarios (database, Redis, OpenAI, network)
2. Implement chaos testing framework
3. Run quarterly "Game Days" (simulated outages)
4. Document failure behavior and recovery procedures
5. Improve graceful degradation
6. Establish resilience metrics

## Current State

**Problems:**
- ❌ System not tested under failure conditions
- ❌ Unknown behavior when dependencies fail
- ❌ No documented recovery procedures
- ❌ Graceful degradation untested

**Potential Failures:**
- MongoDB primary node failure
- Redis broker unavailable (Celery stops)
- OpenAI API timeout/rate limit
- MinIO file corruption
- Network partition between services

## Implementation

### Phase 1: Failure Scenarios Definition (2 days)

**File:** `docs/operations/CHAOS_TESTING_SCENARIOS.md`

```markdown
# Chaos Engineering Scenarios

## Scenario 1: MongoDB Primary Node Failure

**Severity:** CRITICAL
**Expected Behavior:** Automatic failover to secondary (30-60s downtime)
**Test Procedure:**
1. Identify primary node: `rs.status()`
2. Kill primary: `docker kill serelo_mongodb_1`
3. Observe: Secondary promoted to primary within 60s
4. Verify: API requests continue (may fail during election)
5. Recovery: Primary rejoins as secondary automatically

**Success Criteria:**
- Failover completes <60s
- No data loss
- API returns 503 during election only
- Automatic recovery without manual intervention

---

## Scenario 2: Redis Broker Unavailable

**Severity:** HIGH
**Expected Behavior:** Celery workers cannot fetch tasks; sync generation fallback
**Test Procedure:**
1. Stop Redis: `docker stop serelo_redis_1`
2. Attempt post generation
3. Observe: Celery tasks fail, queue in "pending" state
4. Verify: API returns error "Background task system unavailable"
5. Recovery: Restart Redis, tasks resume automatically

**Success Criteria:**
- API returns clear error message
- No hanging requests (timeout <30s)
- Tasks resume after Redis restart
- No task loss (tasks requeued)

---

## Scenario 3: OpenAI API Rate Limit

**Severity:** HIGH
**Expected Behavior:** Retry with exponential backoff, then fail gracefully
**Test Procedure:**
1. Mock OpenAI rate limit response (429 status)
2. Trigger post generation
3. Observe: LLM provider retries 3 times (wait 1s, 2s, 4s)
4. Verify: After 3 retries, returns error "AI service temporarily unavailable"
5. Recovery: User can retry manually

**Success Criteria:**
- Automatic retry with backoff
- Max 3 retries (< 10s total)
- Clear error message to user
- No infinite retry loops

---

## Scenario 4: MinIO File Upload Failure

**Severity:** MEDIUM
**Expected Behavior:** Source upload fails, user notified, no orphan records
**Test Procedure:**
1. Stop MinIO: `docker stop serelo_minio_1`
2. Upload source file
3. Observe: S3 upload fails
4. Verify: API returns error "File storage unavailable"
5. Verify: No Source record created in MongoDB (transaction rollback)
6. Recovery: Restart MinIO, user can retry upload

**Success Criteria:**
- Transaction rollback (no orphan records)
- Clear error message
- File not partially uploaded
- Retry succeeds after MinIO restart

---

## Scenario 5: Network Partition (Backend ↔ MongoDB)

**Severity:** CRITICAL
**Expected Behavior:** API returns 503, health check fails
**Test Procedure:**
1. Block network: `iptables -A INPUT -s mongodb_ip -j DROP`
2. Trigger API request
3. Observe: MongoDB connection timeout (30s)
4. Verify: Health check returns "unhealthy"
5. Recovery: Restore network, connections resume

**Success Criteria:**
- Connection timeout <30s
- Health check reflects unhealthy state
- No silent failures (no 200 OK responses)
- Automatic reconnection after network restore

---

## Scenario 6: High CPU Load (OpenAI Response Parsing)

**Severity:** MEDIUM
**Expected Behavior:** Request queuing, latency increases, no crashes
**Test Procedure:**
1. Generate 50 concurrent posts
2. Observe: CPU usage spikes to 80-90%
3. Verify: Requests queue (max wait time <5min)
4. Verify: No OOM kills or crashes
5. Recovery: Load decreases as tasks complete

**Success Criteria:**
- System remains stable under load
- Requests eventually complete
- No crashes or memory leaks
- Response time degrades gracefully
```

### Phase 2: Chaos Testing Framework (3 days)

**File:** `tests/chaos/chaos_toolkit.py`

```python
import asyncio
import subprocess
import time
from typing import Callable, Dict
import logging
import requests

logger = logging.getLogger(__name__)

class ChaosExperiment:
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
        self.results = []

    async def run(
        self,
        inject_failure: Callable,
        verify_behavior: Callable,
        recover: Callable,
        duration_seconds: int = 60
    ):
        """
        Execute chaos experiment.

        Steps:
        1. Establish baseline (healthy state)
        2. Inject failure
        3. Verify expected behavior
        4. Recover system
        5. Verify recovery
        """
        logger.info(f"🔧 Starting chaos experiment: {self.name}")

        # Step 1: Baseline
        logger.info("📊 Establishing baseline...")
        baseline_healthy = await self._check_health()
        if not baseline_healthy:
            logger.error("❌ System unhealthy before experiment. Aborting.")
            return False

        # Step 2: Inject failure
        logger.info(f"💥 Injecting failure: {self.description}")
        inject_failure()

        # Step 3: Wait and verify behavior
        logger.info(f"⏳ Observing system for {duration_seconds}s...")
        await asyncio.sleep(duration_seconds)

        behavior_correct = await verify_behavior()
        if behavior_correct:
            logger.info("✅ System behaved as expected under failure")
        else:
            logger.error("❌ Unexpected behavior detected")

        # Step 4: Recover
        logger.info("🔄 Recovering system...")
        recover()

        # Step 5: Verify recovery
        await asyncio.sleep(10)  # Grace period
        recovery_healthy = await self._check_health()
        if recovery_healthy:
            logger.info("✅ System recovered successfully")
        else:
            logger.error("❌ System did not recover properly")

        self.results.append({
            'name': self.name,
            'baseline_healthy': baseline_healthy,
            'behavior_correct': behavior_correct,
            'recovery_healthy': recovery_healthy,
            'success': baseline_healthy and behavior_correct and recovery_healthy
        })

        return self.results[-1]['success']

    async def _check_health(self) -> bool:
        """Check system health via health endpoint"""
        try:
            response = requests.get('http://localhost:8000/health', timeout=5)
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False


# Experiment implementations
class MongoDBFailureExperiment(ChaosExperiment):
    def __init__(self):
        super().__init__(
            name="MongoDB Primary Failure",
            description="Kill MongoDB primary node to test failover"
        )

    async def run(self):
        def inject():
            # Kill MongoDB container
            subprocess.run(['docker', 'kill', 'serelo_mongodb_1'], check=True)

        async def verify():
            # Check API returns 503 during election
            try:
                response = requests.get('http://localhost:8000/api/v1/posts')
                # Expect 503 or 500 during election
                return response.status_code in [500, 503]
            except:
                return True  # Connection error expected

        def recover():
            # Restart MongoDB
            subprocess.run(['docker', 'start', 'serelo_mongodb_1'], check=True)

        return await super().run(inject, verify, recover, duration_seconds=90)


class RedisFailureExperiment(ChaosExperiment):
    def __init__(self):
        super().__init__(
            name="Redis Broker Failure",
            description="Stop Redis to test Celery behavior"
        )

    async def run(self):
        def inject():
            subprocess.run(['docker', 'stop', 'serelo_redis_1'], check=True)

        async def verify():
            # Attempt post generation, expect failure
            try:
                response = requests.post(
                    'http://localhost:8000/api/v1/posts/generate',
                    json={'topic': 'Test'},
                    headers={'Authorization': 'Bearer test_token'},
                    timeout=30
                )
                # Expect error response
                return response.status_code >= 500
            except:
                return True

        def recover():
            subprocess.run(['docker', 'start', 'serelo_redis_1'], check=True)

        return await super().run(inject, verify, recover, duration_seconds=60)


class OpenAIRateLimitExperiment(ChaosExperiment):
    def __init__(self):
        super().__init__(
            name="OpenAI Rate Limit",
            description="Simulate OpenAI API rate limit"
        )

    async def run(self):
        # Mock OpenAI rate limit response
        # (Requires mocking library or test environment)
        pass


# Game Day orchestrator
async def run_game_day():
    """
    Run full Game Day with all scenarios.
    Typically run quarterly.
    """
    logger.info("🎮 Starting Chaos Engineering Game Day")

    experiments = [
        MongoDBFailureExperiment(),
        RedisFailureExperiment(),
        # OpenAIRateLimitExperiment(),  # Requires mock
    ]

    results = []
    for experiment in experiments:
        success = await experiment.run()
        results.append({
            'experiment': experiment.name,
            'success': success
        })

        # Wait between experiments
        await asyncio.sleep(60)

    # Summary
    total = len(results)
    passed = sum(1 for r in results if r['success'])

    logger.info(f"\n{'='*60}")
    logger.info(f"🎮 Game Day Complete")
    logger.info(f"{'='*60}")
    logger.info(f"Experiments Run: {total}")
    logger.info(f"Passed: {passed}")
    logger.info(f"Failed: {total - passed}")
    logger.info(f"Success Rate: {(passed/total)*100:.1f}%")
    logger.info(f"{'='*60}\n")

    return results


if __name__ == '__main__':
    asyncio.run(run_game_day())
```

### Phase 3: Resilience Improvements (5 days)

Based on Game Day findings, implement fixes:

**1. MongoDB Connection Retry Logic**

```python
# backend/app/core/database.py
from motor.motor_asyncio import AsyncIOMotorClient
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(5),
    wait=wait_exponential(multiplier=1, min=1, max=10)
)
async def connect_to_mongo():
    """Connect with retry logic"""
    client = AsyncIOMotorClient(settings.MONGODB_URI)
    await client.admin.command('ping')
    return client
```

**2. Redis Connection Fallback**

```python
# backend/app/core/celery_app.py
from celery import Celery
from kombu import Queue

celery_app = Celery('serelo')

# Fallback: If Redis unavailable, log warning and use sync mode
try:
    celery_app.config_from_object({
        'broker_url': settings.REDIS_URL,
        'result_backend': settings.REDIS_URL,
        'broker_connection_retry_on_startup': True,
        'broker_connection_max_retries': 3,
    })
except Exception as e:
    logger.warning(f"Celery broker unavailable: {e}. Using synchronous mode.")
    # Flag to use sync generation
    settings.CELERY_UNAVAILABLE = True
```

**3. OpenAI Retry with Exponential Backoff**

```python
# backend/app/core/llm.py
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from openai import RateLimitError, APITimeoutError

class OpenAIProvider:
    @retry(
        retry=retry_if_exception_type((RateLimitError, APITimeoutError)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10)
    )
    async def generate(self, messages: List[Dict]) -> Dict:
        """Generate with retry logic"""
        return await self.client.chat.completions.create(
            model=self.model,
            messages=messages
        )
```

### Phase 4: Quarterly Game Day Process (Ongoing)

**File:** `docs/operations/GAME_DAY_PROCESS.md`

```markdown
# Quarterly Game Day Process

## Preparation (Week Before)

1. **Schedule Game Day**
   - Date: First Friday of quarter
   - Time: 10 AM - 2 PM
   - Attendees: Engineering team, SRE, Product Manager

2. **Pre-Game Checklist**
   - [ ] All experiments documented
   - [ ] Backup created (database + files)
   - [ ] Monitoring dashboards ready
   - [ ] Slack notifications enabled
   - [ ] Customer notifications prepared (if production)

3. **Communication**
   - Email team: "Game Day scheduled for [date]"
   - If production: Post status page notice

## Execution (Game Day)

1. **Kickoff (10:00 AM)**
   - Review experiments
   - Confirm roles (observer, runner, incident commander)

2. **Run Experiments (10:30 AM - 1:00 PM)**
   - Execute each scenario
   - Document observations
   - Take screenshots/recordings

3. **Debrief (1:00 PM - 2:00 PM)**
   - What worked?
   - What failed?
   - Action items

## Post-Game (Week After)

1. **Document Findings**
   - Update `CHAOS_TESTING_RESULTS.md`
   - File issues for fixes

2. **Implement Fixes**
   - Prioritize by severity
   - Target next sprint

3. **Update Runbooks**
   - Add recovery procedures
   - Update incident response plan
```

## Testing

### Manual Testing

1. **Run single experiment:**
   ```bash
   cd backend
   python tests/chaos/chaos_toolkit.py
   ```

2. **Verify graceful degradation:**
   - Stop MongoDB → API returns 503
   - Stop Redis → Celery tasks queue
   - Mock OpenAI timeout → Retry 3 times

3. **Check recovery:**
   - Restart service
   - Verify health check passes
   - Confirm tasks resume

### Validation Checklist

- [ ] MongoDB failover tested (<60s downtime)
- [ ] Redis failure handled gracefully
- [ ] OpenAI timeout retries work
- [ ] MinIO failure prevents orphan records
- [ ] Network partition detected by health check
- [ ] System recovers automatically after failure
- [ ] Game Day process documented

## Rollout

1. **Phase 1:** Define scenarios (2 days)
2. **Phase 2:** Implement chaos framework (3 days)
3. **Phase 3:** Resilience improvements (5 days)
4. **Phase 4:** Document Game Day process (2 days)
5. **Ongoing:** Quarterly Game Days

## Success Criteria

- ✅ 6 failure scenarios defined and tested
- ✅ Chaos testing framework implemented
- ✅ All experiments pass (expected behavior observed)
- ✅ System recovers automatically from failures
- ✅ Runbooks updated with recovery procedures
- ✅ Quarterly Game Day process established

## Estimated Time

- **Total:** 2 weeks (SRE + QA)
  - Scenario definition: 2 days
  - Chaos framework: 3 days
  - Resilience fixes: 5 days
  - Documentation: 2 days
  - First Game Day: 1 day

## Dependencies

- Docker (for container manipulation)
- tenacity library (Python retries)
- Monitoring dashboards
- Test environment (staging)

## Future Enhancements

1. **Chaos Mesh Integration:** Kubernetes-native chaos engineering
2. **Automated Game Days:** Monthly automated chaos tests in staging
3. **Blast Radius Limiting:** Gradually increase failure scope
4. **Multi-Region Failover:** Test geographic redundancy
5. **Customer Impact Simulation:** Measure user-facing impact of failures
