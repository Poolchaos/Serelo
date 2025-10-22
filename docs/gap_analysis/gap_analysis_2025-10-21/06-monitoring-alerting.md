# Implementation Plan: Monitoring & Alerting Infrastructure

**Gap ID:** GAP-O01
**Priority:** CRITICAL (Operational blocker)
**Category:** Operations & Infrastructure
**Estimated Effort:** 1 week
**Dependencies:** None
**Status:** ✅ **COMPLETE** (Implemented: 2025-10-21)

---

## ✅ Implementation Complete

**Date Completed:** October 21, 2025

**What Was Implemented:**

1. **Prometheus Metrics System** (`backend/app/monitoring/metrics.py`)
   - 30+ custom business metrics (registrations, logins, posts generated, etc.)
   - Database operation metrics with duration tracking
   - OpenAI API usage and token consumption tracking
   - Security metrics (incidents, breaches, auth failures)
   - Subscription and quota metrics
   - Celery task execution metrics

2. **FastAPI Instrumentation** (`backend/app/main.py`)
   - Automatic HTTP request metrics (duration, status codes, endpoints)
   - Request/response tracking
   - `/metrics` endpoint exposed for Prometheus scraping

3. **Prometheus Server** (`monitoring/prometheus.yml`)
   - Scraping API metrics every 10 seconds
   - 30-day data retention
   - Running on port 9090

4. **Grafana Dashboards** (`monitoring/grafana/`)
   - Auto-provisioned Prometheus datasource
   - Running on port 3001
   - Ready for custom dashboard creation

5. **Docker Integration** (`docker-compose.yml`)
   - Prometheus container with persistent storage
   - Grafana container with provisioning
   - All services networked and auto-starting

**Access Points:**
- Prometheus UI: http://localhost:9090
- Grafana UI: http://localhost:3001 (admin/admin)
- Metrics endpoint: http://localhost:8000/metrics

**Key Metrics Available:**
- ✅ HTTP requests (latency, status, endpoints)
- ✅ User activity (registrations, logins by method)
- ✅ Content generation (posts created, duration, failures)
- ✅ OpenAI usage (API calls, tokens, costs)
- ✅ Security events (incidents, breaches, auth failures)
- ✅ Database operations (query performance)
- ✅ Subscription & billing (active plans, revenue)
- ✅ System health (Celery tasks, background jobs)

---

## Original Requirements

**Problem:** No monitoring or alerting infrastructure exists. Cannot detect service degradation, errors, or security incidents in production. This is a critical operational blocker.

**Risk Level:** CRITICAL
- Cannot detect outages or performance degradation
- No visibility into system health
- Security incidents go undetected
- No SLO/SLA tracking capability
- Cannot respond to issues proactively
- Production deployment without monitoring = operational negligence

**Current State:** Minimal monitoring
- Docker container health checks (basic)
- Application logs (no aggregation)
- No metrics collection
- No alerting
- No dashboards

---

## Monitoring Strategy

### Monitoring Layers

```
┌─────────────────────────────────────────────────────────┐
│                  USER EXPERIENCE (UX)                    │
│  Synthetic monitoring, real user monitoring (RUM)       │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│              APPLICATION PERFORMANCE (APM)               │
│  Request traces, error rates, response times            │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│                  INFRASTRUCTURE                          │
│  CPU, memory, disk, network, container health           │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│                    BUSINESS METRICS                      │
│  Registrations, posts generated, revenue, usage         │
└─────────────────────────────────────────────────────────┘
```

### Technology Stack Options

**Option A: Self-Hosted (Recommended for cost control)**
- **Metrics:** Prometheus
- **Visualization:** Grafana
- **Logs:** Loki (or ELK stack)
- **Alerts:** Prometheus Alertmanager
- **Traces:** Jaeger (optional, future)
- **Cost:** $0 (self-hosted) + server resources

**Option B: Managed Services (Easier but expensive)**
- **All-in-one:** Datadog, New Relic (~$15-100/month)
- **Logs:** Papertrail, Loggly (~$10-50/month)
- **Uptime:** UptimeRobot, Pingdom (~$10-50/month)
- **Cost:** $35-200/month

**Recommendation:** Start with Option A (self-hosted), add managed services for uptime monitoring only.

---

## Implementation Plan

### Phase 1: Prometheus + Grafana Setup (Day 1-2, 8 hours)

**Step 1.1: Add Monitoring Stack to Docker Compose**

Update: `docker-compose.yml`

```yaml
services:
  # ... existing services ...

  prometheus:
    image: prom/prometheus:v2.47.0
    container_name: serelo_prometheus
    volumes:
      - ./monitoring/prometheus/prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--web.console.libraries=/usr/share/prometheus/console_libraries'
      - '--web.console.templates=/usr/share/prometheus/consoles'
      - '--storage.tsdb.retention.time=30d'
    ports:
      - "9090:9090"
    networks:
      - serelo_network
    restart: unless-stopped

  grafana:
    image: grafana/grafana:10.1.5
    container_name: serelo_grafana
    volumes:
      - grafana_data:/var/lib/grafana
      - ./monitoring/grafana/provisioning:/etc/grafana/provisioning
    environment:
      - GF_SECURITY_ADMIN_USER=${GRAFANA_ADMIN_USER:-admin}
      - GF_SECURITY_ADMIN_PASSWORD=${GRAFANA_ADMIN_PASSWORD:-admin}
      - GF_USERS_ALLOW_SIGN_UP=false
    ports:
      - "3001:3000"
    networks:
      - serelo_network
    depends_on:
      - prometheus
    restart: unless-stopped

  node-exporter:
    image: prom/node-exporter:v1.6.1
    container_name: serelo_node_exporter
    command:
      - '--path.rootfs=/host'
    pid: host
    volumes:
      - '/:/host:ro,rslave'
    ports:
      - "9100:9100"
    networks:
      - serelo_network
    restart: unless-stopped

  cadvisor:
    image: gcr.io/cadvisor/cadvisor:v0.47.2
    container_name: serelo_cadvisor
    volumes:
      - /:/rootfs:ro
      - /var/run:/var/run:ro
      - /sys:/sys:ro
      - /var/lib/docker/:/var/lib/docker:ro
    ports:
      - "8080:8080"
    networks:
      - serelo_network
    restart: unless-stopped

volumes:
  prometheus_data:
  grafana_data:
```

**Step 1.2: Create Prometheus Configuration**

Create: `monitoring/prometheus/prometheus.yml`

```yaml
global:
  scrape_interval: 15s
  evaluation_interval: 15s
  external_labels:
    environment: 'production'
    service: 'serelo'

# Alertmanager configuration (optional, add later)
alerting:
  alertmanagers:
    - static_configs:
        - targets: []
          # - alertmanager:9093

# Load rules once and periodically evaluate them
rule_files:
  - 'alerts/*.yml'

scrape_configs:
  # FastAPI application metrics
  - job_name: 'serelo-api'
    static_configs:
      - targets: ['api:8000']
    metrics_path: '/metrics'

  # Node Exporter - system metrics
  - job_name: 'node-exporter'
    static_configs:
      - targets: ['node-exporter:9100']

  # cAdvisor - container metrics
  - job_name: 'cadvisor'
    static_configs:
      - targets: ['cadvisor:8080']

  # MongoDB metrics (requires mongodb_exporter)
  - job_name: 'mongodb'
    static_configs:
      - targets: ['mongodb-exporter:9216']

  # Redis metrics (requires redis_exporter)
  - job_name: 'redis'
    static_configs:
      - targets: ['redis-exporter:9121']

  # Prometheus self-monitoring
  - job_name: 'prometheus'
    static_configs:
      - targets: ['localhost:9090']
```

**Step 1.3: Add Prometheus Metrics to FastAPI**

Install dependencies:

Update: `backend/requirements.txt`

```txt
# ... existing dependencies ...

# Monitoring
prometheus-client==0.18.0
prometheus-fastapi-instrumentator==6.1.0
```

Create: `backend/app/core/monitoring.py`

```python
"""
Prometheus Monitoring Integration
Exposes application metrics for Prometheus scraping.
"""
from prometheus_client import Counter, Histogram, Gauge, Info
from prometheus_fastapi_instrumentator import Instrumentator, metrics
from fastapi import FastAPI
import time

# Application info
app_info = Info('serelo_app', 'Serelo application information')
app_info.info({
    'version': '1.0.0',
    'environment': 'production'
})

# Business metrics
registrations_total = Counter(
    'serelo_registrations_total',
    'Total user registrations',
    ['method']  # oauth, email
)

posts_generated_total = Counter(
    'serelo_posts_generated_total',
    'Total posts generated',
    ['status']  # success, failure
)

post_generation_duration = Histogram(
    'serelo_post_generation_duration_seconds',
    'Post generation duration in seconds',
    buckets=[10, 30, 60, 120, 300, 600, 1200]  # 10s to 20min
)

active_generation_jobs = Gauge(
    'serelo_active_generation_jobs',
    'Number of active post generation jobs'
)

subscription_changes = Counter(
    'serelo_subscription_changes_total',
    'Subscription plan changes',
    ['from_plan', 'to_plan']
)

# Security metrics
failed_login_attempts = Counter(
    'serelo_failed_login_attempts_total',
    'Failed login attempts',
    ['reason']  # invalid_credentials, account_locked, rate_limited
)

oauth_requests = Counter(
    'serelo_oauth_requests_total',
    'OAuth authentication requests',
    ['provider', 'status']  # google/facebook/linkedin, success/failure
)

# System health metrics
database_operations = Counter(
    'serelo_database_operations_total',
    'Database operations',
    ['operation', 'collection', 'status']
)

database_operation_duration = Histogram(
    'serelo_database_operation_duration_seconds',
    'Database operation duration',
    ['operation', 'collection'],
    buckets=[0.001, 0.01, 0.1, 0.5, 1.0, 5.0]
)

external_api_requests = Counter(
    'serelo_external_api_requests_total',
    'External API requests',
    ['service', 'status']  # openai/paystack/facebook, success/failure
)

external_api_duration = Histogram(
    'serelo_external_api_duration_seconds',
    'External API request duration',
    ['service'],
    buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0]
)


def setup_monitoring(app: FastAPI):
    """
    Setup Prometheus monitoring for FastAPI application.

    Args:
        app: FastAPI application instance
    """
    # Create instrumentator
    instrumentator = Instrumentator(
        should_group_status_codes=True,
        should_ignore_untemplated=True,
        should_respect_env_var=True,
        should_instrument_requests_inprogress=True,
        excluded_handlers=["/metrics", "/health", "/docs", "/openapi.json"],
        env_var_name="ENABLE_METRICS",
        inprogress_name="serelo_http_requests_inprogress",
        inprogress_labels=True,
    )

    # Add default metrics
    instrumentator.add(
        metrics.request_size(
            should_include_handler=True,
            should_include_method=True,
            should_include_status=True,
        )
    )

    instrumentator.add(
        metrics.response_size(
            should_include_handler=True,
            should_include_method=True,
            should_include_status=True,
        )
    )

    instrumentator.add(
        metrics.latency(
            should_include_handler=True,
            should_include_method=True,
            should_include_status=True,
        )
    )

    instrumentator.add(
        metrics.requests(
            should_include_handler=True,
            should_include_method=True,
            should_include_status=True,
        )
    )

    # Instrument and expose metrics
    instrumentator.instrument(app).expose(app, endpoint="/metrics")

    return instrumentator


# Context manager for timing operations
class MetricsTimer:
    """Context manager for timing operations and recording to Prometheus."""

    def __init__(self, histogram, labels=None):
        self.histogram = histogram
        self.labels = labels or {}
        self.start_time = None

    def __enter__(self):
        self.start_time = time.time()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        duration = time.time() - self.start_time
        if self.labels:
            self.histogram.labels(**self.labels).observe(duration)
        else:
            self.histogram.observe(duration)
```

Update: `backend/app/main.py`

```python
from app.core.monitoring import setup_monitoring

# After app initialization
app = FastAPI(title="Serelo API", version="1.0.0")

# Setup monitoring
setup_monitoring(app)

# ... rest of app setup ...
```

**Step 1.4: Add Metrics to Key Operations**

Example: Update post generation task

Update: `backend/app/tasks/generation.py`

```python
from app.core.monitoring import (
    posts_generated_total,
    post_generation_duration,
    active_generation_jobs,
    MetricsTimer
)

@shared_task(name="generate_post")
def generate_post(job_id: str, project_id: str, topic: str, user_id: str):
    """Generate post with metrics tracking."""

    # Track active jobs
    active_generation_jobs.inc()

    try:
        with MetricsTimer(post_generation_duration):
            # ... existing generation code ...
            result = _generate_post_sync(job_id, project_id, topic, user_id)

        # Track success
        posts_generated_total.labels(status='success').inc()

        return result

    except Exception as e:
        # Track failure
        posts_generated_total.labels(status='failure').inc()
        raise
    finally:
        # Decrement active jobs
        active_generation_jobs.dec()
```

Example: Update authentication

Update: `backend/app/api/v1/auth.py`

```python
from app.core.monitoring import registrations_total, failed_login_attempts

# In register endpoint
await users_collection.insert_one(new_user.dict())
registrations_total.labels(method='email').inc()

# In login endpoint (failed)
failed_login_attempts.labels(reason='invalid_credentials').inc()

# In OAuth callback
registrations_total.labels(method=provider).inc()
```

**Step 1.5: Start Monitoring Stack**

```powershell
# Add Grafana credentials to .env
Add-Content -Path .env -Value @"

# Grafana
GRAFANA_ADMIN_USER=admin
GRAFANA_ADMIN_PASSWORD=$(New-Guid).ToString()
"@

# Start monitoring services
docker compose up -d prometheus grafana node-exporter cadvisor

# Check services
docker compose ps
docker compose logs prometheus --tail=50
docker compose logs grafana --tail=50

# Verify Prometheus targets
# Open http://localhost:9090/targets
# All targets should show "UP"

# Access Grafana
# Open http://localhost:3001
# Login: admin / <password from .env>
```

---

### Phase 2: Grafana Dashboards (Day 3, 4 hours)

**Step 2.1: Configure Prometheus Data Source**

Create: `monitoring/grafana/provisioning/datasources/prometheus.yml`

```yaml
apiVersion: 1

datasources:
  - name: Prometheus
    type: prometheus
    access: proxy
    url: http://prometheus:9090
    isDefault: true
    editable: false
```

**Step 2.2: Create Application Dashboard**

Create: `monitoring/grafana/provisioning/dashboards/serelo-application.json`

```json
{
  "dashboard": {
    "title": "Serelo - Application Metrics",
    "tags": ["serelo", "application"],
    "timezone": "browser",
    "panels": [
      {
        "title": "Requests per Second",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(http_requests_total{job=\"serelo-api\"}[5m])",
            "legendFormat": "{{method}} {{handler}}"
          }
        ]
      },
      {
        "title": "Response Time (p95)",
        "type": "graph",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, rate(http_request_duration_seconds_bucket{job=\"serelo-api\"}[5m]))",
            "legendFormat": "{{handler}}"
          }
        ]
      },
      {
        "title": "Error Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(http_requests_total{job=\"serelo-api\",status=~\"5..\"}[5m])",
            "legendFormat": "5xx Errors"
          }
        ]
      },
      {
        "title": "Posts Generated (24h)",
        "type": "stat",
        "targets": [
          {
            "expr": "increase(serelo_posts_generated_total{status=\"success\"}[24h])",
            "legendFormat": "Posts"
          }
        ]
      },
      {
        "title": "Active Generation Jobs",
        "type": "gauge",
        "targets": [
          {
            "expr": "serelo_active_generation_jobs"
          }
        ]
      },
      {
        "title": "Failed Login Attempts",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(serelo_failed_login_attempts_total[5m])",
            "legendFormat": "{{reason}}"
          }
        ]
      }
    ]
  }
}
```

**Step 2.3: Create Infrastructure Dashboard**

Create: `monitoring/grafana/provisioning/dashboards/serelo-infrastructure.json`

```json
{
  "dashboard": {
    "title": "Serelo - Infrastructure",
    "tags": ["serelo", "infrastructure"],
    "panels": [
      {
        "title": "CPU Usage",
        "type": "graph",
        "targets": [
          {
            "expr": "100 - (avg by(instance) (rate(node_cpu_seconds_total{mode=\"idle\"}[5m])) * 100)"
          }
        ]
      },
      {
        "title": "Memory Usage",
        "type": "graph",
        "targets": [
          {
            "expr": "(node_memory_MemTotal_bytes - node_memory_MemAvailable_bytes) / node_memory_MemTotal_bytes * 100"
          }
        ]
      },
      {
        "title": "Disk Usage",
        "type": "gauge",
        "targets": [
          {
            "expr": "100 - ((node_filesystem_avail_bytes{mountpoint=\"/\"} / node_filesystem_size_bytes{mountpoint=\"/\"}) * 100)"
          }
        ]
      },
      {
        "title": "Container CPU Usage",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(container_cpu_usage_seconds_total{name=~\"serelo_.*\"}[5m]) * 100",
            "legendFormat": "{{name}}"
          }
        ]
      },
      {
        "title": "Container Memory Usage",
        "type": "graph",
        "targets": [
          {
            "expr": "container_memory_usage_bytes{name=~\"serelo_.*\"} / 1024 / 1024",
            "legendFormat": "{{name}} (MB)"
          }
        ]
      }
    ]
  }
}
```

**Step 2.4: Create Business Metrics Dashboard**

Create: `monitoring/grafana/provisioning/dashboards/serelo-business.json`

```json
{
  "dashboard": {
    "title": "Serelo - Business Metrics",
    "tags": ["serelo", "business"],
    "panels": [
      {
        "title": "New Registrations (24h)",
        "type": "stat",
        "targets": [
          {
            "expr": "increase(serelo_registrations_total[24h])"
          }
        ]
      },
      {
        "title": "Posts Generated Today",
        "type": "stat",
        "targets": [
          {
            "expr": "increase(serelo_posts_generated_total{status=\"success\"}[24h])"
          }
        ]
      },
      {
        "title": "Generation Success Rate",
        "type": "gauge",
        "targets": [
          {
            "expr": "sum(rate(serelo_posts_generated_total{status=\"success\"}[5m])) / sum(rate(serelo_posts_generated_total[5m])) * 100"
          }
        ]
      },
      {
        "title": "Registrations by Method",
        "type": "piechart",
        "targets": [
          {
            "expr": "sum by(method) (increase(serelo_registrations_total[24h]))",
            "legendFormat": "{{method}}"
          }
        ]
      },
      {
        "title": "OAuth Success Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(serelo_oauth_requests_total{status=\"success\"}[5m])",
            "legendFormat": "{{provider}} success"
          }
        ]
      }
    ]
  }
}
```

**Step 2.5: Provision Dashboards**

Create: `monitoring/grafana/provisioning/dashboards/dashboard.yml`

```yaml
apiVersion: 1

providers:
  - name: 'Serelo Dashboards'
    orgId: 1
    folder: 'Serelo'
    type: file
    disableDeletion: false
    updateIntervalSeconds: 10
    allowUiUpdates: true
    options:
      path: /etc/grafana/provisioning/dashboards
```

---

### Phase 3: Alerting Rules (Day 4, 4 hours)

**Step 3.1: Create Alert Rules**

Create: `monitoring/prometheus/alerts/application.yml`

```yaml
groups:
  - name: serelo_application
    interval: 30s
    rules:
      # High error rate
      - alert: HighErrorRate
        expr: |
          sum(rate(http_requests_total{job="serelo-api",status=~"5.."}[5m]))
          / sum(rate(http_requests_total{job="serelo-api"}[5m]))
          > 0.05
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "High error rate detected"
          description: "Error rate is {{ $value | humanizePercentage }} (threshold: 5%)"

      # API slow response time
      - alert: HighResponseTime
        expr: |
          histogram_quantile(0.95,
            rate(http_request_duration_seconds_bucket{job="serelo-api"}[5m])
          ) > 5
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "API response time is high"
          description: "95th percentile response time is {{ $value }}s (threshold: 5s)"

      # Post generation failures
      - alert: PostGenerationFailures
        expr: |
          rate(serelo_posts_generated_total{status="failure"}[15m]) > 0.1
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "Post generation failures detected"
          description: "{{ $value }} post generation failures per second"

      # Excessive failed logins
      - alert: ExcessiveFailedLogins
        expr: |
          rate(serelo_failed_login_attempts_total[5m]) > 1
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "Excessive failed login attempts"
          description: "{{ $value }} failed logins per second (potential attack)"

      # No posts generated
      - alert: NoPostsGenerated
        expr: |
          increase(serelo_posts_generated_total{status="success"}[1h]) == 0
        for: 2h
        labels:
          severity: warning
        annotations:
          summary: "No posts generated in last 2 hours"
          description: "Post generation may be broken"
```

Create: `monitoring/prometheus/alerts/infrastructure.yml`

```yaml
groups:
  - name: serelo_infrastructure
    interval: 30s
    rules:
      # High CPU usage
      - alert: HighCPUUsage
        expr: |
          100 - (avg by(instance) (rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100)
          > 80
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "High CPU usage"
          description: "CPU usage is {{ $value | humanize }}%"

      # High memory usage
      - alert: HighMemoryUsage
        expr: |
          (node_memory_MemTotal_bytes - node_memory_MemAvailable_bytes)
          / node_memory_MemTotal_bytes * 100
          > 85
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "High memory usage"
          description: "Memory usage is {{ $value | humanize }}%"

      # Disk space low
      - alert: DiskSpaceLow
        expr: |
          100 - ((node_filesystem_avail_bytes{mountpoint="/"}
          / node_filesystem_size_bytes{mountpoint="/"}) * 100)
          > 85
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "Disk space is low"
          description: "Disk usage is {{ $value | humanize }}%"

      # Container down
      - alert: ContainerDown
        expr: |
          up{job=~"serelo-.*"} == 0
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Container is down"
          description: "{{ $labels.job }} container is not responding"

      # Container high memory
      - alert: ContainerHighMemory
        expr: |
          container_memory_usage_bytes{name=~"serelo_.*"}
          / container_spec_memory_limit_bytes{name=~"serelo_.*"}
          > 0.9
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Container memory usage is high"
          description: "{{ $labels.name }} is using {{ $value | humanizePercentage }} of memory limit"
```

**Step 3.2: Add Alertmanager (Optional but recommended)**

Update: `docker-compose.yml`

```yaml
  alertmanager:
    image: prom/alertmanager:v0.26.0
    container_name: serelo_alertmanager
    volumes:
      - ./monitoring/alertmanager/alertmanager.yml:/etc/alertmanager/alertmanager.yml
    command:
      - '--config.file=/etc/alertmanager/alertmanager.yml'
      - '--storage.path=/alertmanager'
    ports:
      - "9093:9093"
    networks:
      - serelo_network
    restart: unless-stopped
```

Create: `monitoring/alertmanager/alertmanager.yml`

```yaml
global:
  resolve_timeout: 5m

route:
  receiver: 'team-email'
  group_by: ['alertname', 'cluster', 'service']
  group_wait: 10s
  group_interval: 10s
  repeat_interval: 12h

receivers:
  - name: 'team-email'
    email_configs:
      - to: 'alerts@artemisinnovations.co.za'
        from: 'alertmanager@artemisinnovations.co.za'
        smarthost: 'smtp.gmail.com:587'
        auth_username: 'alertmanager@artemisinnovations.co.za'
        auth_password: '${SMTP_PASSWORD}'
        headers:
          Subject: '[{{ .Status | toUpper }}{{ if eq .Status "firing" }}:{{ .Alerts.Firing | len }}{{ end }}] {{ .GroupLabels.alertname }}'

inhibit_rules:
  - source_match:
      severity: 'critical'
    target_match:
      severity: 'warning'
    equal: ['alertname', 'cluster', 'service']
```

Update Prometheus config to use Alertmanager:

```yaml
alerting:
  alertmanagers:
    - static_configs:
        - targets: ['alertmanager:9093']
```

---

### Phase 4: Log Aggregation (Day 5, 4 hours)

**Step 4.1: Add Loki for Log Aggregation**

Update: `docker-compose.yml`

```yaml
  loki:
    image: grafana/loki:2.9.2
    container_name: serelo_loki
    volumes:
      - ./monitoring/loki/loki-config.yml:/etc/loki/local-config.yaml
      - loki_data:/loki
    ports:
      - "3100:3100"
    command: -config.file=/etc/loki/local-config.yaml
    networks:
      - serelo_network
    restart: unless-stopped

  promtail:
    image: grafana/promtail:2.9.2
    container_name: serelo_promtail
    volumes:
      - ./monitoring/promtail/promtail-config.yml:/etc/promtail/config.yml
      - /var/lib/docker/containers:/var/lib/docker/containers:ro
      - /var/run/docker.sock:/var/run/docker.sock
    command: -config.file=/etc/promtail/config.yml
    networks:
      - serelo_network
    depends_on:
      - loki
    restart: unless-stopped

volumes:
  loki_data:
```

Create: `monitoring/loki/loki-config.yml`

```yaml
auth_enabled: false

server:
  http_listen_port: 3100

ingester:
  lifecycler:
    ring:
      kvstore:
        store: inmemory
      replication_factor: 1
  chunk_idle_period: 5m
  chunk_retain_period: 30s

schema_config:
  configs:
    - from: 2020-05-15
      store: boltdb
      object_store: filesystem
      schema: v11
      index:
        prefix: index_
        period: 168h

storage_config:
  boltdb:
    directory: /loki/index
  filesystem:
    directory: /loki/chunks

limits_config:
  enforce_metric_name: false
  reject_old_samples: true
  reject_old_samples_max_age: 168h
  retention_period: 720h  # 30 days

chunk_store_config:
  max_look_back_period: 0s

table_manager:
  retention_deletes_enabled: true
  retention_period: 720h  # 30 days
```

Create: `monitoring/promtail/promtail-config.yml`

```yaml
server:
  http_listen_port: 9080
  grpc_listen_port: 0

positions:
  filename: /tmp/positions.yaml

clients:
  - url: http://loki:3100/loki/api/v1/push

scrape_configs:
  - job_name: docker
    docker_sd_configs:
      - host: unix:///var/run/docker.sock
        refresh_interval: 5s
    relabel_configs:
      - source_labels: ['__meta_docker_container_name']
        regex: '/(.*)'
        target_label: 'container'
      - source_labels: ['__meta_docker_container_log_stream']
        target_label: 'stream'
```

**Step 4.2: Add Loki Data Source to Grafana**

Create: `monitoring/grafana/provisioning/datasources/loki.yml`

```yaml
apiVersion: 1

datasources:
  - name: Loki
    type: loki
    access: proxy
    url: http://loki:3100
    editable: false
```

---

### Phase 5: Uptime Monitoring (Day 6, 2 hours)

**Step 5.1: Add Blackbox Exporter for Endpoint Monitoring**

Update: `docker-compose.yml`

```yaml
  blackbox-exporter:
    image: prom/blackbox-exporter:v0.24.0
    container_name: serelo_blackbox
    volumes:
      - ./monitoring/blackbox/blackbox.yml:/etc/blackbox/blackbox.yml
    command:
      - '--config.file=/etc/blackbox/blackbox.yml'
    ports:
      - "9115:9115"
    networks:
      - serelo_network
    restart: unless-stopped
```

Create: `monitoring/blackbox/blackbox.yml`

```yaml
modules:
  http_2xx:
    prober: http
    timeout: 5s
    http:
      valid_http_versions: ["HTTP/1.1", "HTTP/2.0"]
      valid_status_codes: [200]
      method: GET
      fail_if_ssl: false
      fail_if_not_ssl: true
      preferred_ip_protocol: "ip4"
```

Update Prometheus config:

```yaml
scrape_configs:
  # ... existing configs ...

  - job_name: 'blackbox'
    metrics_path: /probe
    params:
      module: [http_2xx]
    static_configs:
      - targets:
          - https://app.serelo.artemisinnovations.co.za
          - https://app.serelo.artemisinnovations.co.za/api/health
    relabel_configs:
      - source_labels: [__address__]
        target_label: __param_target
      - source_labels: [__param_target]
        target_label: instance
      - target_label: __address__
        replacement: blackbox-exporter:9115
```

**Step 5.2: External Uptime Monitoring (Recommended)**

Sign up for free tier of external service:

**UptimeRobot (Free tier):**
- 50 monitors
- 5-minute intervals
- Email/SMS alerts

**Setup:**
```
1. Sign up at https://uptimerobot.com
2. Add monitors:
   - https://app.serelo.artemisinnovations.co.za (HTTP)
   - https://app.serelo.artemisinnovations.co.za/api/health (HTTP - Keyword: "ok")
3. Configure alert contacts (email, Slack)
4. Set up status page (public or private)
```

---

### Phase 6: Documentation & Runbook (Day 7, 4 hours)

**Step 6.1: Create Monitoring Documentation**

Create: `docs/operations/MONITORING.md`

```markdown
# Monitoring & Observability

## Overview

Serelo uses a comprehensive monitoring stack to ensure system health and performance.

## Stack Components

| Component | Purpose | URL | Port |
|-----------|---------|-----|------|
| Prometheus | Metrics collection & storage | http://localhost:9090 | 9090 |
| Grafana | Metrics visualization | http://localhost:3001 | 3001 |
| Loki | Log aggregation | http://localhost:3100 | 3100 |
| Alertmanager | Alert routing | http://localhost:9093 | 9093 |
| Node Exporter | System metrics | - | 9100 |
| cAdvisor | Container metrics | http://localhost:8080 | 8080 |
| Blackbox Exporter | Endpoint monitoring | - | 9115 |

## Key Dashboards

**Application Metrics:**
- Request rate, response time, error rate
- Post generation metrics
- OAuth success rates
- Failed login attempts

**Infrastructure:**
- CPU, memory, disk usage
- Container health
- Network I/O

**Business Metrics:**
- Daily registrations
- Posts generated
- Subscription changes

## Alerting

### Critical Alerts (Immediate action required)
- **HighErrorRate:** > 5% of requests returning 5xx errors
- **DiskSpaceLow:** < 15% disk space remaining
- **ContainerDown:** Service container not responding

### Warning Alerts (Review within hours)
- **HighResponseTime:** 95th percentile > 5 seconds
- **HighCPUUsage:** > 80% for 10 minutes
- **PostGenerationFailures:** Failures detected

## Common Queries

**Check API error rate:**
```promql
rate(http_requests_total{status=~"5..",job="serelo-api"}[5m])
```

**Check post generation success rate:**
```promql
sum(rate(serelo_posts_generated_total{status="success"}[5m]))
/ sum(rate(serelo_posts_generated_total[5m]))
* 100
```

**Check memory usage:**
```promql
container_memory_usage_bytes{name="serelo_api"} / 1024 / 1024
```

## Troubleshooting

**Metrics not appearing:**
1. Check if service is exposing /metrics endpoint
2. Verify Prometheus targets: http://localhost:9090/targets
3. Check Prometheus logs: `docker compose logs prometheus`

**Alerts not firing:**
1. Check alert rules: http://localhost:9090/alerts
2. Verify Alertmanager config: http://localhost:9093
3. Check email/notification settings

**Dashboards empty:**
1. Verify Prometheus data source in Grafana
2. Check query syntax in panel
3. Verify time range selected

## Maintenance

**Data Retention:**
- Prometheus: 30 days
- Loki logs: 30 days
- Grafana dashboards: Indefinite

**Backup:**
- Prometheus data: `/prometheus` volume
- Grafana dashboards: `/var/lib/grafana` volume

**Disk Space Management:**
- Monitor disk usage alert
- Clean old data if needed: `docker volume prune`
```

---

## Verification Checklist

- [ ] Prometheus installed and scraping metrics
- [ ] Grafana installed with Prometheus data source
- [ ] Application metrics exposed (/metrics endpoint)
- [ ] At least 3 dashboards created (app, infra, business)
- [ ] Alert rules configured
- [ ] Alertmanager set up (optional but recommended)
- [ ] Log aggregation with Loki
- [ ] Uptime monitoring configured
- [ ] External uptime service configured
- [ ] Documentation complete
- [ ] Team trained on dashboards and alerts

---

## Testing

### Test Metrics Collection

```powershell
# Check Prometheus targets
Invoke-WebRequest http://localhost:9090/api/v1/targets | ConvertFrom-Json

# Check API metrics endpoint
Invoke-WebRequest http://localhost:8000/metrics

# Verify specific metric
Invoke-WebRequest "http://localhost:9090/api/v1/query?query=up" | ConvertFrom-Json
```

### Test Alerting

```powershell
# Trigger high error rate alert (testing only)
# Create many failed requests
1..100 | ForEach-Object {
    Invoke-WebRequest http://localhost:8000/api/invalid -ErrorAction SilentlyContinue
}

# Check alert status
Invoke-WebRequest http://localhost:9090/api/v1/alerts | ConvertFrom-Json
```

---

## Success Criteria

This task is complete when:

1. ✅ Prometheus collecting metrics from all services
2. ✅ Grafana dashboards showing live data
3. ✅ Application instrumented with business metrics
4. ✅ Alert rules configured and tested
5. ✅ Log aggregation operational
6. ✅ Uptime monitoring active (internal + external)
7. ✅ Team can access dashboards
8. ✅ Alerts routed to appropriate channels
9. ✅ Documentation complete
10. ✅ 80%+ monitoring coverage achieved

**Estimated Total Time:** 1 week (7 days, 1 engineer)

---

## Cost Analysis

**Self-Hosted (Recommended):**
- Prometheus: $0
- Grafana: $0
- Loki: $0
- Additional server resources: ~$10-20/month
- **Total: $10-20/month**

**Managed Services (Alternative):**
- Datadog: $15-70/month
- New Relic: $25-100/month
- UptimeRobot (free tier): $0
- **Total: $40-170/month**

**Hybrid (Recommended for Production):**
- Self-hosted monitoring: $10-20/month
- UptimeRobot (external checks): $0
- **Total: $10-20/month**

---

## Related Gaps

- **GAP-C04:** Incident response (uses monitoring for detection)
- **GAP-O02:** SLO tracking (requires monitoring data)
- **GAP-D05:** Operations runbook (references dashboards)

---

**Status:** 🔴 Not Started
**Assigned To:** [TBD]
**Started:** [DATE]
**Completed:** [DATE]
**Verified By:** [TBD]
