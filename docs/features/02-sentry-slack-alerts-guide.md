# Sentry Slack Alerts Configuration Guide

This guide walks you through setting up Slack notifications for Sentry error tracking.

## Prerequisites

- Sentry projects created (serelo-api and serelo-frontend)
- Slack workspace with admin access
- Sentry account with project admin permissions

## Step 1: Install Sentry Slack Integration

1. Go to your Sentry organization settings:
   - Navigate to `https://sentry.io/settings/[your-org]/integrations/`

2. Find and install the **Slack** integration:
   - Click on **Slack** in the integrations list
   - Click **Install** (or **Add to Slack** if not installed)
   - Authorize Sentry to access your Slack workspace
   - Select the workspace and click **Allow**

3. Configure workspace settings:
   - Choose which Slack workspace to connect
   - Select default notification channel (e.g., `#engineering-alerts`)
   - Click **Save**

## Step 2: Configure Alert Rules for Backend (serelo-api)

### Critical Error Alerts (5xx Status Codes)

1. Navigate to **Alerts** → **Create Alert** in your serelo-api project

2. Configure the alert:
   - **Alert Name:** "Critical API Errors (5xx)"
   - **When:** An event is captured
   - **If:** ALL of these conditions match:
     - `http.status_code` equals `500, 501, 502, 503, 504`
     - `environment` equals `production` (or `staging` for staging alerts)
   - **Then:** Perform these actions:
     - Send a Slack notification to `#production-alerts`
     - Assign to: `Engineering Team` (optional)
   
3. Advanced settings:
   - **Action interval:** 5 minutes (don't spam Slack)
   - **Alert frequency:** On every event
   - **Resolve threshold:** Auto-resolve after 1 hour of no new events

4. Click **Save Rule**

### High-Impact Errors (>10 Affected Users)

1. Create another alert: **Alerts** → **Create Alert**

2. Configure:
   - **Alert Name:** "High Impact Errors (10+ Users)"
   - **When:** An issue's number of affected users increases by more than
   - **Value:** 10 users
   - **In:** 1 hour
   - **If:** 
     - `environment` equals `production`
   - **Then:**
     - Send a Slack notification to `#production-alerts`
     - Send notification with priority: **Critical**

3. Click **Save Rule**

### New Error Types

1. Create alert: **Alerts** → **Create Alert**

2. Configure:
   - **Alert Name:** "New Error Types Detected"
   - **When:** A new issue is created
   - **If:**
     - `environment` equals `production`
     - `level` equals `error` or `fatal`
   - **Then:**
     - Send a Slack notification to `#engineering-alerts`
     - Include: Stack trace, user context, breadcrumbs

3. Advanced:
   - **Alert frequency:** On every new issue
   - **Auto-resolve:** Never (requires manual review)

4. Click **Save Rule**

### Error Rate Spike

1. Create alert: **Alerts** → **Create Alert**

2. Configure:
   - **Alert Name:** "Error Rate Spike"
   - **When:** An issue's frequency increases by more than
   - **Percentage:** 100% (doubles)
   - **Compared to:** 1 hour ago
   - **In:** 5 minutes
   - **If:**
     - `environment` equals `production`
   - **Then:**
     - Send a Slack notification to `#production-alerts`
     - Assign to: `On-call Engineer`

3. Click **Save Rule**

## Step 3: Configure Alert Rules for Frontend (serelo-frontend)

Repeat similar alerts for the frontend project:

1. **JavaScript Errors in Production**
   - When: An event is captured
   - If: `level` equals `error` and `environment` equals `production`
   - Then: Notify `#frontend-alerts`

2. **User-Facing Errors (>50 users affected)**
   - When: Issue affects more than 50 users in 1 hour
   - Then: Notify `#production-alerts` with high priority

3. **New React Errors**
   - When: A new issue is created
   - If: Contains `React` in stack trace
   - Then: Notify `#frontend-alerts`

## Step 4: Customize Slack Notifications

1. Go to **Settings** → **Integrations** → **Slack** → **Configure**

2. Set notification preferences:
   - **Default channel:** `#engineering-alerts`
   - **Include:** 
     - ✅ Stack trace (first 5 frames)
     - ✅ User context
     - ✅ Breadcrumbs (last 10)
     - ✅ Tags (environment, release, user.plan)
   - **Exclude:**
     - ❌ Full request body (may contain sensitive data)
     - ❌ Cookies/headers (filtered by our before_send)

3. Configure mention rules:
   - **@channel** for critical alerts (5xx, security issues)
   - **@engineering-team** for high-impact errors
   - **@frontend-team** for React/UI errors
   - **Silent** for low-severity warnings

## Step 5: Test Alert Configuration

### Test Backend Alerts

Run the integration test script to trigger test errors:

```bash
docker-compose exec api python test_sentry_integration.py
```

You should receive Slack notifications for the captured errors.

### Test Frontend Alerts

Add a test button in your React app (development only):

```typescript
// In a dev-only component
import { captureException } from '@/services/sentry';

function TestSentryButton() {
  const triggerError = () => {
    try {
      throw new Error('Test frontend error from Slack integration test');
    } catch (error) {
      captureException(error as Error);
    }
  };

  return (
    <button onClick={triggerError}>
      Test Sentry Alert
    </button>
  );
}
```

Click the button and verify Slack notification arrives.

## Step 6: Alert Tuning

Monitor alerts for 48 hours and adjust:

### If Too Many Alerts (Alert Fatigue)

- Increase action interval (e.g., 5 min → 15 min)
- Increase thresholds (e.g., 10 users → 25 users)
- Add more specific conditions (exclude known errors)
- Group similar alerts together

### If Missing Important Errors

- Lower thresholds
- Add more alert rules for specific error types
- Adjust environment filters
- Check Sentry event sampling rate

## Step 7: Create Alert Response Procedures

Document in your team wiki:

### Critical Alert Response (5xx, Security)

1. **Acknowledge** alert in Slack thread within 5 minutes
2. **Investigate** error in Sentry dashboard
3. **Assess impact:** Check affected users, frequency
4. **Mitigate:** 
   - If widespread: Rollback deployment
   - If isolated: Create hotfix
5. **Resolve** issue in Sentry
6. **Post-mortem** for production incidents

### High-Impact Alert Response

1. **Investigate** within 15 minutes
2. **Prioritize** in current sprint
3. **Assign** to relevant team member
4. **Track** resolution progress

### New Error Response

1. **Triage** within 24 hours
2. **Categorize:** Bug, feature request, or expected behavior
3. **Assign** priority (P0-P4)
4. **Schedule** for upcoming sprint

## Alert Channels Recommendation

- `#production-alerts` - Critical production errors only
- `#staging-alerts` - Staging environment errors
- `#engineering-alerts` - All development errors
- `#frontend-alerts` - Frontend-specific errors
- `#backend-alerts` - Backend/API-specific errors
- `#security-alerts` - Security-related errors (authentication, authorization)

## Monitoring Dashboard

Create a Slack workflow or pin this message in `#production-alerts`:

```
📊 **Sentry Health Check**

Check these daily:
• Sentry Dashboard: https://sentry.io/organizations/[your-org]/
• Error rate trends (should be decreasing)
• New issue resolution time (target: <24 hours)
• Critical issue count (target: 0)

🚨 Escalation:
• P0 (Critical): @on-call immediately
• P1 (High): @engineering-team within 1 hour
• P2 (Medium): Tag in sprint planning
```

## Useful Sentry Resources

- **Sentry Slack Integration Docs:** https://docs.sentry.io/product/integrations/notification-incidents/slack/
- **Alert Rules Best Practices:** https://docs.sentry.io/product/alerts/create-alerts/
- **Notification Settings:** https://docs.sentry.io/product/alerts/notifications/

## Troubleshooting

**Alerts not arriving in Slack:**
1. Check Slack integration is installed and authorized
2. Verify alert rules are enabled in Sentry
3. Check channel permissions (Sentry bot must be invited)
4. Review alert action interval (may be rate-limited)

**Too many duplicate alerts:**
1. Increase action interval
2. Enable issue grouping/deduplication
3. Use "On high priority" instead of "On every event"

**Missing context in alerts:**
1. Check Slack notification settings
2. Verify user context is set in application code
3. Enable breadcrumbs in Sentry SDK configuration

---

**Next Steps:**
1. Complete Slack integration setup (30 minutes)
2. Configure all 4 recommended alert rules
3. Test alerts in staging environment
4. Monitor for 48 hours and tune thresholds
5. Document team response procedures
