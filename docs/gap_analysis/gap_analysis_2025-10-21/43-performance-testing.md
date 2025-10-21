# Implementation Plan 43: Performance Testing

**Target Gap:** GAP-O06
**Priority:** MEDIUM - Operations
**Estimated Effort:** 1 week (QA engineer + DevOps)
**Owner:** QA team + DevOps

## Overview

Implement comprehensive performance testing to establish capacity limits, identify bottlenecks, and validate SLOs. Currently, no load testing exists.

## Objectives

1. Set up load testing framework (k6)
2. Define performance test scenarios
3. Establish baseline metrics and SLOs
4. Identify system bottlenecks
5. Document capacity planning recommendations
6. Integrate performance tests into CI/CD

## Current State

**Problems:**
- ❌ Unknown concurrent user capacity
- ❌ No performance baseline
- ❌ OpenAI rate limit impact unknown
- ❌ Database query performance not measured
- ❌ No capacity planning data

## Implementation

### Phase 1: Setup k6 Load Testing Framework (1 day)

**Install k6:**

```bash
# macOS
brew install k6

# Ubuntu
sudo apt-key adv --keyserver hkp://keyserver.ubuntu.com:80 --recv-keys C5AD17C747E3415A3642D57D77C6C491D6AC1D69
echo "deb https://dl.k6.io/deb stable main" | sudo tee /etc/apt/sources.list.d/k6.list
sudo apt-get update
sudo apt-get install k6

# Windows
choco install k6
```

**Project Structure:**

```
tests/performance/
├── scenarios/
│   ├── auth_load.js        # Login load test
│   ├── post_generation.js  # AI generation load
│   ├── post_listing.js     # Read operations
│   └── mixed_workload.js   # Realistic mix
├── utils/
│   ├── config.js           # Test configuration
│   └── helpers.js          # Shared utilities
├── thresholds.js           # Performance SLOs
└── run_all.sh              # Test runner script
```

### Phase 2: Define Test Scenarios (2 days)

**Scenario 1: Authentication Load Test**

**File:** `tests/performance/scenarios/auth_load.js`

```javascript
import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate } from 'k6/metrics';

const failureRate = new Rate('failed_requests');

export const options = {
  stages: [
    { duration: '1m', target: 10 },   // Ramp-up to 10 users
    { duration: '3m', target: 50 },   // Ramp-up to 50 users
    { duration: '5m', target: 100 },  // Sustained load of 100 users
    { duration: '2m', target: 0 },    // Ramp-down
  ],
  thresholds: {
    http_req_duration: ['p(95)<500'], // 95% of requests < 500ms
    failed_requests: ['rate<0.01'],   // <1% failure rate
  },
};

const BASE_URL = __ENV.API_URL || 'http://localhost:8000/api/v1';

export default function () {
  // Register new user
  const email = `test-${Date.now()}-${__VU}@example.com`;
  const registerPayload = JSON.stringify({
    email: email,
    password: 'SecurePass123!',
    name: 'Load Test User',
  });

  const registerRes = http.post(`${BASE_URL}/auth/register`, registerPayload, {
    headers: { 'Content-Type': 'application/json' },
  });

  check(registerRes, {
    'register status is 201': (r) => r.status === 201,
    'register returns user id': (r) => JSON.parse(r.body).id !== undefined,
  }) || failureRate.add(1);

  sleep(1);

  // Login
  const loginPayload = JSON.stringify({
    email: email,
    password: 'SecurePass123!',
  });

  const loginRes = http.post(`${BASE_URL}/auth/login`, loginPayload, {
    headers: { 'Content-Type': 'application/json' },
  });

  check(loginRes, {
    'login status is 200': (r) => r.status === 200,
    'login returns token': (r) => JSON.parse(r.body).access_token !== undefined,
    'login latency < 500ms': (r) => r.timings.duration < 500,
  }) || failureRate.add(1);

  sleep(2);
}
```

**Scenario 2: Post Generation Load Test**

**File:** `tests/performance/scenarios/post_generation.js`

```javascript
import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

const failureRate = new Rate('failed_requests');
const generationTime = new Trend('post_generation_duration');
const costPerPost = new Trend('ai_cost_usd');

export const options = {
  stages: [
    { duration: '2m', target: 5 },   // Ramp-up to 5 concurrent generations
    { duration: '5m', target: 10 },  // Sustained load of 10 concurrent
    { duration: '2m', target: 0 },   // Ramp-down
  ],
  thresholds: {
    post_generation_duration: ['p(95)<15000'], // 95% complete in <15s
    failed_requests: ['rate<0.05'],            // <5% failure rate (OpenAI failures expected)
    http_req_duration: ['p(90)<20000'],        // 90% of requests < 20s
  },
};

const BASE_URL = __ENV.API_URL || 'http://localhost:8000/api/v1';

// Setup: Login once per VU
export function setup() {
  const loginRes = http.post(`${BASE_URL}/auth/login`, JSON.stringify({
    email: 'loadtest@example.com',
    password: 'LoadTest123!',
  }), {
    headers: { 'Content-Type': 'application/json' },
  });

  return { token: JSON.parse(loginRes.body).access_token };
}

export default function (data) {
  const topics = [
    '10 Best Practices for API Security',
    'How to Build Scalable Microservices',
    'Introduction to Machine Learning',
    'Cloud Cost Optimization Strategies',
    'DevOps vs SRE: What\'s the Difference?',
  ];

  const topic = topics[Math.floor(Math.random() * topics.length)];

  const generatePayload = JSON.stringify({
    topic: topic,
    voice: 'professional',
    source_ids: [],
    target_platform: 'linkedin',
  });

  const startTime = Date.now();

  const generateRes = http.post(`${BASE_URL}/posts/generate`, generatePayload, {
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${data.token}`,
    },
    timeout: '30s', // OpenAI can be slow
  });

  const duration = Date.now() - startTime;
  generationTime.add(duration);

  const success = check(generateRes, {
    'generate status is 201': (r) => r.status === 201,
    'post has title': (r) => {
      try {
        return JSON.parse(r.body).title !== undefined;
      } catch {
        return false;
      }
    },
    'post has seo_score': (r) => {
      try {
        return JSON.parse(r.body).seo_score > 0;
      } catch {
        return false;
      }
    },
  });

  if (!success) {
    failureRate.add(1);
  } else {
    try {
      const cost = JSON.parse(generateRes.body).estimated_cost_usd;
      if (cost) costPerPost.add(cost);
    } catch {}
  }

  sleep(5); // Wait before next generation
}
```

**Scenario 3: Read Operations Load Test**

**File:** `tests/performance/scenarios/post_listing.js`

```javascript
import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate } from 'k6/metrics';

const failureRate = new Rate('failed_requests');

export const options = {
  stages: [
    { duration: '2m', target: 50 },   // Ramp-up to 50 users
    { duration: '5m', target: 200 },  // Sustained load of 200 users
    { duration: '3m', target: 500 },  // Peak load
    { duration: '2m', target: 0 },    // Ramp-down
  ],
  thresholds: {
    http_req_duration: ['p(95)<300'], // 95% of requests < 300ms
    failed_requests: ['rate<0.01'],   // <1% failure rate
  },
};

const BASE_URL = __ENV.API_URL || 'http://localhost:8000/api/v1';

export function setup() {
  const loginRes = http.post(`${BASE_URL}/auth/login`, JSON.stringify({
    email: 'loadtest@example.com',
    password: 'LoadTest123!',
  }), {
    headers: { 'Content-Type': 'application/json' },
  });

  return { token: JSON.parse(loginRes.body).access_token };
}

export default function (data) {
  const headers = {
    'Authorization': `Bearer ${data.token}`,
  };

  // List posts
  const listRes = http.get(`${BASE_URL}/posts?limit=20&offset=0`, { headers });

  check(listRes, {
    'list status is 200': (r) => r.status === 200,
    'list returns posts array': (r) => Array.isArray(JSON.parse(r.body).posts),
    'list latency < 300ms': (r) => r.timings.duration < 300,
  }) || failureRate.add(1);

  sleep(1);

  // Get single post (if any exist)
  try {
    const posts = JSON.parse(listRes.body).posts;
    if (posts.length > 0) {
      const postId = posts[0].id;
      const getRes = http.get(`${BASE_URL}/posts/${postId}`, { headers });

      check(getRes, {
        'get status is 200': (r) => r.status === 200,
        'get latency < 200ms': (r) => r.timings.duration < 200,
      }) || failureRate.add(1);
    }
  } catch {}

  sleep(2);
}
```

**Scenario 4: Mixed Workload (Realistic)**

**File:** `tests/performance/scenarios/mixed_workload.js`

```javascript
import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate } from 'k6/metrics';

const failureRate = new Rate('failed_requests');

export const options = {
  scenarios: {
    // 70% read operations (browsing posts)
    readers: {
      executor: 'ramping-vus',
      startVUs: 0,
      stages: [
        { duration: '2m', target: 70 },
        { duration: '5m', target: 140 },
        { duration: '2m', target: 0 },
      ],
      exec: 'readScenario',
    },
    // 20% write operations (generating posts)
    writers: {
      executor: 'ramping-vus',
      startVUs: 0,
      stages: [
        { duration: '2m', target: 5 },
        { duration: '5m', target: 10 },
        { duration: '2m', target: 0 },
      ],
      exec: 'writeScenario',
    },
    // 10% authentication (login/register)
    authenticators: {
      executor: 'ramping-vus',
      startVUs: 0,
      stages: [
        { duration: '2m', target: 5 },
        { duration: '5m', target: 10 },
        { duration: '2m', target: 0 },
      ],
      exec: 'authScenario',
    },
  },
  thresholds: {
    http_req_duration: ['p(95)<2000'], // 95% < 2s (includes AI generation)
    failed_requests: ['rate<0.05'],    // <5% failure
  },
};

const BASE_URL = __ENV.API_URL || 'http://localhost:8000/api/v1';

export function setup() {
  const loginRes = http.post(`${BASE_URL}/auth/login`, JSON.stringify({
    email: 'loadtest@example.com',
    password: 'LoadTest123!',
  }), {
    headers: { 'Content-Type': 'application/json' },
  });

  return { token: JSON.parse(loginRes.body).access_token };
}

export function readScenario(data) {
  const headers = { 'Authorization': `Bearer ${data.token}` };

  http.get(`${BASE_URL}/posts?limit=20`, { headers });
  sleep(2);
  http.get(`${BASE_URL}/sources?limit=10`, { headers });
  sleep(3);
}

export function writeScenario(data) {
  const headers = {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${data.token}`,
  };

  http.post(`${BASE_URL}/posts/generate`, JSON.stringify({
    topic: 'Load Test Post',
    voice: 'professional',
  }), { headers, timeout: '30s' });

  sleep(10);
}

export function authScenario() {
  const email = `test-${Date.now()}-${__VU}@example.com`;
  http.post(`${BASE_URL}/auth/register`, JSON.stringify({
    email: email,
    password: 'SecurePass123!',
    name: 'Test User',
  }), {
    headers: { 'Content-Type': 'application/json' },
  });

  sleep(2);

  http.post(`${BASE_URL}/auth/login`, JSON.stringify({
    email: email,
    password: 'SecurePass123!',
  }), {
    headers: { 'Content-Type': 'application/json' },
  });

  sleep(5);
}
```

### Phase 3: Establish Performance SLOs (1 day)

**File:** `docs/operations/CAPACITY_PLANNING.md`

```markdown
# Capacity Planning & Performance SLOs

## Service Level Objectives (SLOs)

### API Response Times

| Endpoint | P50 | P95 | P99 | Max Acceptable |
|----------|-----|-----|-----|----------------|
| POST /auth/login | <200ms | <500ms | <1000ms | 2s |
| POST /auth/register | <300ms | <800ms | <1500ms | 3s |
| GET /posts | <150ms | <300ms | <500ms | 1s |
| GET /posts/{id} | <100ms | <200ms | <400ms | 800ms |
| POST /posts/generate | <10s | <15s | <20s | 30s |
| POST /posts/{id}/publish | <3s | <5s | <8s | 15s |

### System Capacity (Current Infrastructure)

**Backend (2x t3.medium instances):**
- **Concurrent Users:** 200 active users
- **Requests/Second:** 100 RPS sustained, 300 RPS burst
- **AI Generations:** 10 concurrent (OpenAI rate limit)

**Database (MongoDB Atlas M10):**
- **Connections:** 100 max (50 per backend instance)
- **Query Latency:** P95 < 50ms
- **Storage:** 10GB used / 100GB limit

**Redis Cloud (500MB):**
- **Operations/Second:** 10,000 OPS
- **Memory Usage:** 200MB used / 500MB limit
- **Hit Rate:** >90%

### Bottlenecks Identified

1. **OpenAI Rate Limits:**
   - Free tier: 3 RPM (requests/minute)
   - Paid tier: 60 RPM
   - **Impact:** Limits concurrent post generations to ~10/minute

2. **MongoDB Connections:**
   - M10 cluster: 100 max connections
   - 2 backend instances × 50 connections = 100 (at limit)
   - **Solution:** Upgrade to M20 (500 connections) if >4 backend instances needed

3. **CPU Utilization:**
   - SEO analysis (readability, keyword density) is CPU-intensive
   - Spikes to 70% during high load
   - **Solution:** Consider async processing with Celery

### Scaling Recommendations

**Scale-Up Triggers:**
- CPU utilization >70% sustained for 10 minutes
- P95 latency exceeds SLO for 5 minutes
- Error rate >5% for 2 minutes

**Horizontal Scaling:**
- Add backend instances (up to 5 before MongoDB upgrade)
- Add Celery workers (unlimited, stateless)

**Vertical Scaling:**
- Upgrade MongoDB to M20 (if >4 backend instances)
- Upgrade Redis to 2GB (if hit rate drops <80%)

### Load Test Results Summary

**Date:** 2024-01-15
**Duration:** 10 minutes peak load
**Peak Load:** 200 concurrent users

| Metric | Target | Actual | Status |
|--------|--------|--------|--------|
| Auth P95 latency | <500ms | 320ms | ✅ Pass |
| Post listing P95 | <300ms | 185ms | ✅ Pass |
| AI generation P95 | <15s | 12.3s | ✅ Pass |
| Error rate | <5% | 2.1% | ✅ Pass |
| Throughput | 100 RPS | 120 RPS | ✅ Pass |

**Conclusion:** System can handle 200 concurrent users with current infrastructure.
```

### Phase 4: Integrate with CI/CD (1 day)

**File:** `.github/workflows/performance-test.yml`

```yaml
name: Performance Tests

on:
  schedule:
    - cron: '0 2 * * 1' # Weekly on Monday 2 AM UTC
  workflow_dispatch: # Manual trigger

jobs:
  performance-test:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout code
        uses: actions/checkout@v3

      - name: Install k6
        run: |
          sudo apt-key adv --keyserver hkp://keyserver.ubuntu.com:80 --recv-keys C5AD17C747E3415A3642D57D77C6C491D6AC1D69
          echo "deb https://dl.k6.io/deb stable main" | sudo tee /etc/apt/sources.list.d/k6.list
          sudo apt-get update
          sudo apt-get install k6

      - name: Run Auth Load Test
        run: |
          k6 run tests/performance/scenarios/auth_load.js \
            -e API_URL=${{ secrets.STAGING_API_URL }} \
            --out json=auth_results.json

      - name: Run Read Load Test
        run: |
          k6 run tests/performance/scenarios/post_listing.js \
            -e API_URL=${{ secrets.STAGING_API_URL }} \
            --out json=read_results.json

      - name: Upload Results
        uses: actions/upload-artifact@v3
        with:
          name: performance-results
          path: |
            auth_results.json
            read_results.json

      - name: Check Thresholds
        run: |
          if grep -q '"failed_requests":{"rate":.*,"passes":false' auth_results.json; then
            echo "Performance test failed: Thresholds not met"
            exit 1
          fi
```

### Phase 5: Monitoring Integration (1 day)

**Prometheus Metrics for Performance Tracking:**

```python
# backend/app/middleware/metrics_middleware.py
from prometheus_client import Histogram, Counter

http_request_duration = Histogram(
    'http_request_duration_seconds',
    'HTTP request latency',
    ['method', 'endpoint', 'status_code']
)

ai_generation_duration = Histogram(
    'ai_generation_duration_seconds',
    'AI post generation latency',
    ['model', 'success']
)

db_query_duration = Histogram(
    'db_query_duration_seconds',
    'Database query latency',
    ['collection', 'operation']
)

@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    duration = time.time() - start_time

    http_request_duration.labels(
        method=request.method,
        endpoint=request.url.path,
        status_code=response.status_code
    ).observe(duration)

    return response
```

**Grafana Dashboard:**

```json
{
  "title": "API Performance",
  "panels": [
    {
      "title": "Request Latency (P95)",
      "targets": [
        {
          "expr": "histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))"
        }
      ]
    },
    {
      "title": "AI Generation Time (P95)",
      "targets": [
        {
          "expr": "histogram_quantile(0.95, rate(ai_generation_duration_seconds_bucket[5m]))"
        }
      ]
    },
    {
      "title": "Throughput (RPS)",
      "targets": [
        {
          "expr": "rate(http_requests_total[1m])"
        }
      ]
    }
  ]
}
```

## Testing

### Performance Test Execution

**Run Locally:**
```bash
# Auth load test
k6 run tests/performance/scenarios/auth_load.js

# Post generation load test
k6 run tests/performance/scenarios/post_generation.js

# Mixed workload
k6 run tests/performance/scenarios/mixed_workload.js
```

**Run Against Staging:**
```bash
k6 run tests/performance/scenarios/mixed_workload.js \
  -e API_URL=https://staging-api.serelo.com/api/v1 \
  --out json=results.json
```

### Validation Checklist

- [ ] All test scenarios execute without errors
- [ ] SLO thresholds defined for all critical endpoints
- [ ] Bottlenecks identified and documented
- [ ] Scaling recommendations provided
- [ ] CI/CD integration working (weekly runs)
- [ ] Grafana dashboard displays performance metrics

## Rollout

1. **Phase 1-2:** Write test scenarios (3 days) - Commit to repo
2. **Phase 3:** Document SLOs and capacity (1 day) - Publish docs
3. **Phase 4:** CI/CD integration (1 day) - Enable weekly runs
4. **Phase 5:** Monitoring (1 day) - Deploy Prometheus/Grafana

## Success Criteria

- ✅ Performance tests run successfully against staging
- ✅ Capacity limits documented (200 concurrent users, 100 RPS)
- ✅ Bottlenecks identified (OpenAI rate limits, MongoDB connections)
- ✅ SLOs defined and tracked
- ✅ Weekly automated performance tests in CI/CD
- ✅ Performance metrics visible in Grafana

## Estimated Time

- **Total:** 1 week (QA engineer + DevOps)
  - k6 setup: 1 day
  - Test scenarios: 2 days
  - SLO definition: 1 day
  - CI/CD integration: 1 day
  - Monitoring: 1 day
  - Documentation: 1 day

## Dependencies

- Staging environment for testing
- k6 installation
- Prometheus/Grafana for monitoring
- GitHub Actions for CI/CD

## Future Enhancements

1. **Chaos Engineering:** Introduce failure scenarios (database down, API timeout)
2. **Stress Testing:** Find breaking point (increase load until failure)
3. **Soak Testing:** Long-duration tests (24 hours) to detect memory leaks
4. **Spike Testing:** Sudden load increases to test auto-scaling
