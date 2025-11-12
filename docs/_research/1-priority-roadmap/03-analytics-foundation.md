# 03: Analytics Foundation

**Priority:** P0 - Investor Readiness
**Effort:** 5-7 days
**Business Value:** ⭐⭐⭐⭐⭐
**Phase:** 1 (Month 1)

---

## Purpose

Implement comprehensive product analytics to measure user behavior, validate product-market fit, and provide investor-ready metrics.

---

## Problem Statement

**Current State:**
- No user behavior tracking
- No funnel metrics (signup → first post)
- No retention cohorts
- No activation rate measurement
- Cannot answer: "Are users finding value?"

**Impact:**
- No data-driven roadmap decisions
- Cannot measure PMF
- Not investor-ready (no traction proof)

---

## Expected Outcome

**PostHog Integration:**
- User tracking (signups, logins, actions)
- Funnel analysis (signup → project → source → first post)
- Cohort retention curves
- Feature usage metrics
- A/B testing capability

**Key Metrics Tracked:**
- Activation rate (% users who generate first post)
- Time-to-first-value (signup → first post duration)
- DAU/MAU ratio (engagement stickiness)
- Retention by cohort (Month 1, 3, 6, 12)
- Feature adoption (templates, social publishing, linking)

---

## User Value

**For Team:**
- Data-driven product decisions
- Understand user pain points
- Prioritize high-impact features

**For Investors:**
- Proof of product-market fit
- Growth trends visible
- Unit economics measurable

---

## Dependencies

- PostHog cloud account ($50-100/mo)
- OR self-hosted PostHog (if privacy concerns)

---

## Required Tests

### Integration Tests

```python
def test_analytics_tracks_signup():
    """Verify signup event tracked with properties."""
    user = await auth_service.signup(email="user@example.com", password="...")

    # Verify PostHog event
    events = posthog_client.get_events(user_id=user.id)
    assert any(e.event == "user_signed_up" for e in events)
    assert events[0].properties["signup_source"] == "organic"

def test_analytics_tracks_generation():
    """Verify post generation events tracked."""
    post = await generate_post(user_id, project_id, ...)

    events = posthog_client.get_events(user_id)
    assert any(e.event == "post_generated" for e in events)
    assert events[0].properties["word_count"] == post.word_count
```

---

## Completion Definition

**Done When:**
1. ✅ PostHog integrated (backend + frontend)
2. ✅ Key events tracked (signup, login, generation, publish)
3. ✅ Activation funnel created
4. ✅ Retention cohorts visible
5. ✅ Dashboard accessible to team
6. ✅ Baseline metrics established
7. ✅ Weekly metrics review scheduled

---

## Implementation Plan

### Key Events to Track

**Authentication:**
- `user_signed_up` (source, plan)
- `user_logged_in` (method: email/Google/GitHub)
- `user_upgraded` (from_plan, to_plan, revenue)

**Content Generation:**
- `post_generation_started` (target_length, voice, sources_count)
- `post_generated` (word_count, duration, quality_score)
- `post_generation_failed` (error_type, quota_exceeded)

**Social Publishing:**
- `social_account_connected` (platform)
- `post_published` (platform, scheduled)
- `post_scheduled` (publish_time)

**Engagement:**
- `template_used` (template_id, custom)
- `source_uploaded` (file_type, size)
- `post_edited` (changes_made)

### Backend Integration

```python
# backend/app/services/analytics.py
from posthog import Posthog

posthog = Posthog(
    api_key=settings.POSTHOG_API_KEY,
    host=settings.POSTHOG_HOST,
)

class AnalyticsService:
    def identify(self, user_id: str, properties: dict):
        """Identify user with properties."""
        posthog.identify(user_id, properties)

    def track(self, user_id: str, event: str, properties: dict = None):
        """Track event with properties."""
        posthog.capture(user_id, event, properties or {})

    def track_funnel_step(self, user_id: str, funnel: str, step: str):
        """Track funnel progression."""
        self.track(user_id, f"{funnel}_{step}", {"funnel": funnel, "step": step})
```

---

**Implementation Owner:** Full-Stack Engineer
**Estimated Completion:** Week 2-3 of Month 1
