# 02: Error Tracking & Observability

**Priority:** P0 - Foundation
**Effort:** 3-5 days
**Business Value:** ⭐⭐⭐⭐⭐
**Phase:** 1 (Month 1)

---

## Purpose

Implement comprehensive error tracking and observability to enable proactive issue detection, faster debugging, and production stability monitoring.

---

## Problem Statement

**Current State:**
- Email-only support (reactive, slow)
- No error aggregation (each error isolated in logs)
- No production visibility (must SSH to server to debug)
- No alerting (users report errors before team knows)
- No error trends (can't measure reliability improvements)

**Impact:**
- Slow incident response (hours to days)
- User frustration (unreported bugs persist)
- No investor confidence (can't prove stability)

---

## Expected Outcome

**Sentry Integration:**
- Real-time error tracking with stack traces
- Error grouping and deduplication
- User context (email, plan, session ID)
- Performance monitoring (slow API calls)
- Alerting (Slack/email on critical errors)

**Monitoring Dashboard:**
- Error rate trends
- Affected users count
- Response time metrics (p50, p95, p99)
- Celery task success/failure rates

---

## User Value

**For Team:**
- Proactive issue detection (know before users complain)
- Faster debugging (full context, stack traces)
- Trend analysis (is reliability improving?)

**For Users:**
- Issues fixed faster
- Fewer repeat bugs
- More stable product

---

## Dependencies

- Sentry account ($26/mo Professional tier)
- Prometheus + Grafana (optional, $10-20/mo hosting)
- Slack webhook for alerts

---

## Required Tests

### Integration Tests

```python
def test_sentry_captures_exceptions():
    """Verify Sentry SDK captures unhandled exceptions."""
    with pytest.raises(ValueError):
        raise ValueError("Test exception")

    # Verify Sentry event captured
    events = sentry_client.get_events()
    assert len(events) == 1
    assert events[0].message == "Test exception"

def test_sentry_includes_user_context():
    """Verify user context attached to error events."""
    user = create_test_user(email="user@example.com")

    with authenticated_request(user):
        with pytest.raises(Exception):
            raise Exception("User context test")

    events = sentry_client.get_events()
    assert events[0].user.email == "user@example.com"
```

---

## Completion Definition

**Done When:**
1. ✅ Sentry SDK integrated (backend + frontend)
2. ✅ Error tracking operational in production
3. ✅ User context attached to all errors
4. ✅ Slack alerts configured (critical errors)
5. ✅ Performance monitoring enabled
6. ✅ Dashboard accessible to team
7. ✅ Error rate baseline established
8. ✅ Documentation: error response procedures

---

## Implementation Plan

### Backend Integration

```python
# backend/app/main.py
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.celery import CeleryIntegration

sentry_sdk.init(
    dsn=settings.SENTRY_DSN,
    environment=settings.ENVIRONMENT,  # production, staging, development
    traces_sample_rate=0.1,  # 10% transaction sampling
    profiles_sample_rate=0.1,  # 10% profiling
    integrations=[
        FastApiIntegration(),
        CeleryIntegration(),
    ],
    before_send=filter_sensitive_data,  # Redact passwords, tokens
)

# Attach user context to all requests
@app.middleware("http")
async def add_sentry_context(request: Request, call_next):
    if user := request.state.user:
        sentry_sdk.set_user({
            "id": str(user.id),
            "email": user.email,
            "plan": user.subscription.plan_type,
        })

    response = await call_next(request)
    return response
```

### Frontend Integration

```typescript
// frontend/src/main.tsx
import * as Sentry from "@sentry/react";

Sentry.init({
  dsn: import.meta.env.VITE_SENTRY_DSN,
  environment: import.meta.env.MODE,
  tracesSampleRate: 0.1,
  replaysSessionSampleRate: 0.1,
  replaysOnErrorSampleRate: 1.0,
  integrations: [
    new Sentry.BrowserTracing(),
    new Sentry.Replay(),
  ],
});
```

---

**Implementation Owner:** DevOps Engineer
**Estimated Completion:** Week 2 of Month 1
