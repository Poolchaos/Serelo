# Phase 4: Fair Use & Analytics Implementation

## Overview

Phase 4 adds comprehensive fair use monitoring and usage analytics to support unlimited pricing tiers. This ensures transparency for users while preventing abuse of unlimited plans.

## Features Implemented

### 1. Fair Use Monitoring Service (`fair_use_service.py`)

**Purpose**: Monitor usage patterns across plan tiers and detect outliers.

**Key Functions**:
- `get_usage_statistics(plan_type)` - Get median/mean/percentile usage for a tier
- `check_fair_use_status(user_id)` - Check if user is within normal ranges
- `should_throttle(user_id)` - Determine if throttling should be applied
- `detect_usage_spike(user_id)` - Detect unusual spikes in usage
- `get_users_exceeding_threshold(plan_type, threshold)` - Find outlier users

**Fair Use Status Levels**:
- `NORMAL` - Below 1.5x median usage
- `ELEVATED` - 1.5x-2x median (acceptable, monitored)
- `WARNING` - 2x-3x median (warning email sent)
- `RESTRICTED` - Above 3x median (throttled)

**Thresholds**:
```python
ELEVATED_MULTIPLIER = 1.5   # 1.5x median
WARNING_MULTIPLIER = 2.0    # 2x median → warning email
RESTRICTION_MULTIPLIER = 3.0  # 3x median → throttle
DAILY_SPIKE_MULTIPLIER = 5.0  # 5x daily average → spike alert
```

### 2. Usage Analytics API (`analytics.py`)

**Endpoints**:

#### `GET /api/v1/analytics/usage`
Get comprehensive usage analytics for current user/organization.

**Response**:
```json
{
  "current_period": {
    "posts_generated": 45,
    "posts_limit": -1,
    "billing_cycle_start": "2025-12-01T00:00:00Z",
    "billing_cycle_end": "2025-12-31T23:59:59Z",
    "days_remaining": 22,
    "daily_average": 5.0
  },
  "historical": [
    {"date": "2025-12-08", "posts_generated": 8, "words_generated": 12000},
    {"date": "2025-12-07", "posts_generated": 5, "words_generated": 7500}
  ],
  "projections": {
    "projected_posts_end_of_cycle": 150,
    "on_track_for_limit": null
  },
  "fair_use": {
    "status": "elevated",
    "posts_generated": 45,
    "median_for_tier": 30,
    "percentile": 75,
    "multiplier": 1.5,
    "is_throttled": false,
    "message": "Your usage is elevated (1.5x median). This is still acceptable."
  }
}
```

#### `GET /api/v1/analytics/tier-statistics?plan_type=BUSINESS`
Get aggregated statistics for a plan tier.

**Response**:
```json
{
  "plan_type": "BUSINESS",
  "median": 30.0,
  "mean": 35.2,
  "p75": 45.0,
  "p90": 60.0,
  "p95": 75.0,
  "sample_size": 127
}
```

#### `GET /api/v1/analytics/usage-spike-check?hours=24`
Check for unusual usage spikes.

**Response**:
```json
{
  "is_spike": false,
  "message": "No unusual spike detected. 12 posts in 24 hours is within normal ranges.",
  "details": {
    "posts_in_window": 12,
    "hours": 24,
    "daily_average": 5.0,
    "expected_in_window": 5.0,
    "multiplier": 2.4
  }
}
```

### 3. Enhanced Audit Logging (`audit_log_service.py`)

**New Event Types**:
- `CONTENT_GENERATED` - Track every content generation
- `CONTENT_EXPORTED` - Track content exports
- `CONTENT_PUBLISHED` - Track publishing to WordPress/social
- `DATA_EXPORT_REQUESTED` - GDPR data export
- `DATA_DELETION_REQUESTED` - GDPR deletion request
- `DATA_DELETION_COMPLETED` - GDPR deletion completed
- `FAIR_USE_WARNING_SENT` - Fair use warning email
- `FAIR_USE_THROTTLED` - Account throttled
- `FAIR_USE_SPIKE_DETECTED` - Unusual spike detected

**New Functions**:
- `log_content_generation()` - Log content gen with LLM provider, cost, sources
- `log_gdpr_event()` - Log GDPR compliance events
- `log_fair_use_event()` - Log fair use policy events
- `export_user_data()` - Export all user audit data (GDPR)
- `delete_user_data()` - Delete user audit data (GDPR)

**Example Usage**:
```python
# Log content generation
await audit_service.log_content_generation(
    user_id=user_id,
    organization_id=org_id,
    source_documents=["research.pdf", "data.csv"],
    llm_provider="anthropic",
    output_hash="sha256:abc123...",
    token_count=1500,
    cost_usd=0.045,
    post_id=post_id
)

# GDPR data export
user_data = await audit_service.export_user_data(
    user_id=user_id,
    days=90
)

# GDPR data deletion
result = await audit_service.delete_user_data(
    user_id=user_id,
    retain_compliance_events=True  # Keep registration, suspension logs
)
```

### 4. Fair Use Warning Emails (`email_service.py`)

**Two Email Types**:

#### Warning Email (2x-3x median)
- Subject: "Your Serelo Usage is Higher Than Average"
- Tone: Informative, not threatening
- Shows usage statistics and percentile
- Provides link to analytics dashboard
- No immediate action required

#### Throttle Email (>3x median)
- Subject: "Serelo Account Temporarily Restricted - Action Required"
- Tone: Urgent but helpful
- Explains throttling and impact
- Provides support contact link
- Offers custom solutions discussion

**Template Variables**:
- `user_name` - Personalization
- `posts_generated` - User's current usage
- `median_for_tier` - Tier median for comparison
- `multiplier` - Usage multiplier (e.g., 2.5x)
- `plan_type` - User's plan (BUSINESS, AGENCY)
- `percentile` - Usage percentile (0-100)

### 5. Background Monitoring Task (`fair_use_monitoring.py`)

**Purpose**: Automated monitoring and notification system.

**Features**:
- Runs every 6 hours (configurable)
- Checks all unlimited plan users
- Sends warnings for 2x-3x median usage
- Applies throttles for >3x median usage
- Prevents duplicate notifications (24h cooldown)
- Comprehensive error handling and logging
- Detailed audit trail of all actions

**Usage**:
```python
from app.tasks.fair_use_monitoring import fair_use_monitoring_task

# Start the background task
fair_use_monitoring_task.start(interval_hours=6)

# Manual check (for testing)
results = await fair_use_monitoring_task.check_and_notify_users()
# Returns: {"warnings_sent": 5, "throttles_applied": 2, "errors": 0}
```

**Startup Integration** (in `main.py`):
```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await connect_to_mongo()
    fair_use_monitoring_task.start(interval_hours=6)  # Start monitoring
    
    yield
    
    # Shutdown
    await fair_use_monitoring_task.stop()  # Stop monitoring
    await close_mongo_connection()
```

## Database Schema

### Subscription Document (MongoDB)
```javascript
{
  _id: ObjectId,
  user_id: ObjectId,
  organization_id: ObjectId?,  // Optional
  plan_type: "BUSINESS" | "AGENCY",
  status: "active",
  
  // Post-based tracking
  posts_generated: 45,  // Current usage
  posts_limit: -1,      // -1 = unlimited
  
  // Billing cycle
  billing_cycle_start: ISODate("2025-12-01T00:00:00Z"),
  billing_cycle_end: ISODate("2025-12-31T23:59:59Z"),
  
  // Deprecated (keep for migration)
  words_used: 67500,
  words_limit: 0
}
```

### Usage Record Document (MongoDB)
```javascript
{
  _id: ObjectId,
  user_id: ObjectId,
  organization_id: ObjectId?,
  
  // Usage metrics
  posts_count: 1,
  words_count: 1500,
  
  // Metadata
  created_at: ISODate("2025-12-09T10:30:00Z")
}
```

### Audit Log Document (MongoDB)
```javascript
{
  _id: ObjectId,
  event_type: "content_generated" | "fair_use_warning_sent" | ...,
  action: "allow" | "block" | "monitor" | "flag",
  
  user_id: "user_123",
  organization_id: "org_456",
  
  // Request context
  ip_address: "192.168.1.1",
  user_agent: "Mozilla/5.0...",
  
  // Event-specific data
  metadata: {
    llm_provider: "anthropic",
    output_hash: "sha256:abc123...",
    token_count: 1500,
    cost_usd: 0.045,
    posts_generated: 45,
    median_for_tier: 30.0,
    multiplier: 1.5
  },
  
  // Timestamps
  timestamp: ISODate("2025-12-09T10:30:00Z"),
  ttl_expire_at: ISODate("2026-03-09T10:30:00Z")  // 90 day TTL
}
```

## API Integration Examples

### Check Usage Before Generation
```python
from app.services.fair_use_service import fair_use_service

# Before generating content
should_throttle, reason = await fair_use_service.should_throttle(
    user_id=user_id,
    organization_id=org_id
)

if should_throttle:
    raise HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail={
            "code": "FAIR_USE_EXCEEDED",
            "message": reason
        }
    )

# Proceed with generation...
```

### Log Content Generation
```python
from app.services.audit_log_service import get_audit_log_service
import hashlib

audit_service = get_audit_log_service()

# After generating content
output_hash = hashlib.sha256(generated_content.encode()).hexdigest()

await audit_service.log_content_generation(
    user_id=str(user["_id"]),
    organization_id=str(org["_id"]) if org else None,
    source_documents=[doc["filename"] for doc in sources],
    llm_provider=provider_name,  # "openai", "anthropic", "google"
    output_hash=f"sha256:{output_hash}",
    token_count=usage.total_tokens,
    cost_usd=calculate_cost(usage, provider_name),
    post_id=str(post["_id"]),
    metadata={
        "prompt_template": template_name,
        "model": model_name
    }
)
```

### Frontend Integration

**Usage Dashboard Component**:
```typescript
// Fetch usage analytics
const { data: analytics } = await fetch('/api/v1/analytics/usage', {
  headers: { Authorization: `Bearer ${token}` }
});

// Display fair use status
const statusColors = {
  normal: 'green',
  elevated: 'yellow',
  warning: 'orange',
  restricted: 'red'
};

<div className={`status-badge ${statusColors[analytics.fair_use.status]}`}>
  {analytics.fair_use.message}
</div>

// Show usage comparison
<div className="usage-stats">
  <div>Your Usage: {analytics.current_period.posts_generated} posts</div>
  <div>Tier Median: {analytics.fair_use.median_for_tier.toFixed(0)} posts</div>
  <div>Your Percentile: {analytics.fair_use.percentile}th</div>
  <div>Multiplier: {analytics.fair_use.multiplier.toFixed(1)}x</div>
</div>

// Historical chart
<LineChart data={analytics.historical} />
```

## Testing

### Unit Tests (to be created)
```python
# tests/test_fair_use_service.py
async def test_check_fair_use_status_normal():
    """Test user with normal usage (< 1.5x median)"""
    status, details = await fair_use_service.check_fair_use_status(user_id)
    assert status == FairUseStatus.NORMAL
    assert details["multiplier"] < 1.5

async def test_should_throttle_excessive_usage():
    """Test throttling for >3x median usage"""
    should_throttle, reason = await fair_use_service.should_throttle(user_id)
    assert should_throttle == True
    assert "exceeds fair use policy" in reason

async def test_usage_spike_detection():
    """Test detection of unusual usage spikes"""
    is_spike, details = await fair_use_service.detect_usage_spike(user_id, hours=24)
    assert is_spike == True
    assert details["multiplier"] > 5.0
```

### Manual Testing

#### Test Fair Use Monitoring
```bash
# Start backend with monitoring enabled
cd backend
source venv/bin/activate  # or .\venv\Scripts\Activate.ps1 on Windows
python -m pytest tests/test_fair_use_service.py -v

# Or test via API
curl -H "Authorization: Bearer $TOKEN" \
     http://localhost:8000/api/v1/analytics/usage
```

#### Test Email Notifications
```python
# In Python shell or test script
from app.services.email_service import email_service

# Test warning email
await email_service.send_fair_use_warning_email(
    to_email="test@example.com",
    user_name="John Doe",
    posts_generated=60,
    median_for_tier=30.0,
    multiplier=2.0,
    plan_type="BUSINESS",
    percentile=85
)

# Test throttle email
await email_service.send_fair_use_throttle_email(
    to_email="test@example.com",
    user_name="John Doe",
    posts_generated=90,
    median_for_tier=30.0,
    multiplier=3.0,
    plan_type="BUSINESS"
)
```

## Deployment Checklist

### Pre-Deployment
- [ ] Review fair use thresholds (currently 1.5x/2x/3x median)
- [ ] Configure monitoring interval (default: 6 hours)
- [ ] Test email delivery (SMTP configuration)
- [ ] Verify MongoDB indexes created
- [ ] Test GDPR export/deletion functions

### Deployment Steps
1. **Deploy backend updates**:
   ```bash
   git pull origin main
   cd backend
   pip install -r requirements.txt
   # Restart backend service
   ```

2. **Verify monitoring task starts**:
   ```bash
   # Check logs for: "Fair use monitoring task started"
   tail -f logs/app.log | grep "fair use"
   ```

3. **Create MongoDB indexes**:
   ```javascript
   // Run in MongoDB shell
   use serelo
   
   // Usage records by user/org
   db.usage_records.createIndex({ user_id: 1, created_at: -1 })
   db.usage_records.createIndex({ organization_id: 1, created_at: -1 })
   
   // Subscriptions by plan type
   db.subscriptions.createIndex({ plan_type: 1, posts_limit: 1 })
   ```

4. **Monitor first run**:
   ```bash
   # Watch for warnings/throttles
   tail -f logs/app.log | grep "Fair use"
   ```

### Post-Deployment
- [ ] Monitor error rates in Sentry
- [ ] Check email delivery success rates
- [ ] Review first batch of warnings/throttles
- [ ] Gather user feedback on transparency
- [ ] Adjust thresholds if needed

## Configuration

### Environment Variables
```bash
# Email (already configured)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
EMAIL_FROM=noreply@artemisinnovations.co.za

# Fair Use Monitoring
FAIR_USE_MONITORING_ENABLED=true
FAIR_USE_CHECK_INTERVAL_HOURS=6

# Thresholds (optional overrides)
FAIR_USE_ELEVATED_MULTIPLIER=1.5
FAIR_USE_WARNING_MULTIPLIER=2.0
FAIR_USE_RESTRICTION_MULTIPLIER=3.0
```

### Customizing Thresholds

Edit `backend/app/services/fair_use_service.py`:
```python
class FairUseThresholds:
    ELEVATED_MULTIPLIER = 1.5   # Adjust as needed
    WARNING_MULTIPLIER = 2.0    # Adjust as needed
    RESTRICTION_MULTIPLIER = 3.0  # Adjust as needed
```

## Monitoring & Alerts

### Key Metrics to Track
1. **Warnings sent per day** - Track trend
2. **Throttles applied per day** - Should be rare
3. **Email delivery failures** - Monitor SMTP errors
4. **Median usage by tier** - Track over time
5. **User complaints** - False positives?

### Sentry Alerts
```python
# Already integrated in audit logging
logger.warning("Fair use warning sent", extra={
    "user_id": user_id,
    "multiplier": multiplier,
    "plan_type": plan_type
})

logger.error("Fair use throttle applied", extra={
    "user_id": user_id,
    "multiplier": multiplier,
    "plan_type": plan_type
})
```

### Dashboard Queries
```javascript
// MongoDB aggregation for monitoring
db.audit_logs.aggregate([
  {
    $match: {
      event_type: { $in: ["fair_use_warning_sent", "fair_use_throttled"] },
      timestamp: { $gte: ISODate("2025-12-01") }
    }
  },
  {
    $group: {
      _id: { $dateToString: { format: "%Y-%m-%d", date: "$timestamp" } },
      warnings: {
        $sum: { $cond: [{ $eq: ["$event_type", "fair_use_warning_sent"] }, 1, 0] }
      },
      throttles: {
        $sum: { $cond: [{ $eq: ["$event_type", "fair_use_throttled"] }, 1, 0] }
      }
    }
  },
  { $sort: { _id: 1 } }
])
```

## Next Steps (Frontend)

### Phase 4B: Frontend Dashboard
1. **Usage Analytics Page** (`/analytics`)
   - Current period usage with progress bar
   - Historical usage chart (30 days)
   - Fair use status badge
   - Tier comparison stats
   - Projected usage at current pace

2. **Billing Page Updates** (`/billing`)
   - Add "View Usage Analytics" link
   - Show fair use status on subscription card
   - Display usage trends

3. **Navigation Updates**
   - Add Analytics link to sidebar
   - Show fair use badge in header if warned/throttled
   - Toast notification for warnings

4. **Components to Create**
   - `UsageChart.tsx` - Historical usage line chart
   - `FairUseStatusBadge.tsx` - Status indicator
   - `UsageComparisonCard.tsx` - Your usage vs median
   - `ProjectedUsageCard.tsx` - End of cycle projection

## Support & Troubleshooting

### Common Issues

**Q: User complains about throttling but usage seems normal**
A: Check `analytics/usage` endpoint - may be spike detection. Review historical usage for patterns.

**Q: Emails not being sent**
A: Check SMTP configuration, verify email service logs, test with manual email send.

**Q: Monitoring task not running**
A: Check application logs for "Fair use monitoring task started". Verify asyncio event loop is running.

**Q: User wants custom solution**
A: Direct to support, can manually adjust `posts_limit` or create custom plan tier.

### Debug Commands
```python
# Check user's fair use status
from app.services.fair_use_service import fair_use_service
status, details = await fair_use_service.check_fair_use_status("user_id")
print(f"Status: {status}, Details: {details}")

# Get tier statistics
stats = await fair_use_service.get_usage_statistics(PlanType.BUSINESS)
print(f"Median: {stats['median']}, P90: {stats['p90']}")

# Check recent notifications
from app.services.audit_log_service import get_audit_log_service
audit = get_audit_log_service()
events = await audit.collection.find({
    "event_type": "fair_use_warning_sent",
    "timestamp": {"$gte": datetime.utcnow() - timedelta(days=7)}
}).to_list(None)
print(f"Warnings last 7 days: {len(events)}")
```

## Conclusion

Phase 4 provides comprehensive fair use monitoring with:
- ✅ Transparent usage analytics for users
- ✅ Automated monitoring and warnings
- ✅ GDPR-compliant audit logging
- ✅ Email notifications for outliers
- ✅ Throttling for abuse prevention

This ensures unlimited plans remain sustainable while maintaining excellent user experience and transparency.
