# Account Deletion & Subscription Protection - Implementation Guide

## Overview
This document describes the subscription-aware account deletion and inactive account cleanup system implemented to protect users with remaining paid time from accidental data loss.

## Critical Protection Rules

### Account Deletion Protection

**When account deletion is BLOCKED:**
1. User has an **active** subscription
2. User has a **cancelled** subscription with `billing_cycle_end` in the future (remaining paid time)

**When account deletion is ALLOWED:**
1. User is on **free tier** (no subscription)
2. User's subscription `billing_cycle_end` has **passed**

### Example Scenarios

#### Scenario 1: Yearly Plan Cancelled Early ✅ PROTECTED
```
User subscribes to Business Yearly plan: Jan 1, 2025
User cancels subscription: Feb 1, 2025 (1 month in)
Billing cycle ends: Dec 31, 2025 (11 months remaining)

Result: Account deletion BLOCKED until Jan 1, 2026
Error: "Cannot delete account while subscription is cancelled with remaining access.
        Access remains until 2025-12-31."
```

#### Scenario 2: Monthly Plan Active ✅ PROTECTED
```
User subscribes to Pro Monthly plan: Oct 1, 2025
User attempts deletion: Oct 15, 2025
Billing cycle ends: Nov 1, 2025 (16 days remaining)

Result: Account deletion BLOCKED until Nov 1, 2025
Error: "Cannot delete account while subscription is active.
        Access remains until 2025-11-01."
```

#### Scenario 3: Free Tier User ✅ ALLOWED
```
User on Free plan
No subscription

Result: Account deletion ALLOWED
Response: 30-day grace period, deletion scheduled for [date]
```

## Implementation Details

### 1. Account Deletion Service
**File:** `backend/app/services/account_deletion_service.py`

**Method:** `request_deletion(user_id, reason=None, immediate=False)`

**Validation Logic:**
```python
# Check for active or cancelled subscriptions with remaining paid time
subscription = await self.db.subscriptions.find_one({
    "userId": user_oid,
    "status": {"$in": ["active", "cancelled"]},
    "$or": [
        {"status": "active"},
        {
            "status": "cancelled",
            "billing_cycle_end": {"$gt": now}
        }
    ]
})

if subscription:
    raise ValueError("Cannot delete account - user has remaining paid time")
```

**Email Notifications:**
- `send_account_deletion_scheduled_email()` - Sent when deletion requested
- `send_account_deletion_confirmed_email()` - Sent when permanently deleted

### 2. Inactive Account Cleanup
**File:** `backend/app/tasks/inactive_accounts.py`

**Task:** `cleanup_inactive_accounts()`

**Schedule:** Monthly (1st day at 4 AM UTC)

**Thresholds (Free Tier Only):**
- **90 days inactive**: First warning email
- **120 days inactive**: Final warning email (deletion in 7 days)
- **127 days inactive**: Account scheduled for deletion (30-day grace period)

**Protection:**
```python
# Skip users with active OR cancelled subscriptions with future billing_cycle_end
subscription = db.subscriptions.find_one({
    "userId": user["_id"],
    "$or": [
        {"status": {"$in": ["active", "past_due"]}},
        {
            "status": "cancelled",
            "billing_cycle_end": {"$gt": now}
        }
    ]
})

if subscription:
    # Skip this user - they have remaining paid time
    continue
```

### 3. API Endpoints
**File:** `backend/app/api/v1/users.py`

#### POST /api/v1/users/me/request-deletion
Request account deletion with optional grace period.

**Request Body:**
```json
{
  "reason": "optional reason for deletion",
  "immediate": false
}
```

**Response (Success):**
```json
{
  "status": "pending",
  "scheduled_at": "2025-11-24T10:30:00Z",
  "grace_period_days": 30,
  "message": "Account deletion scheduled for 2025-11-24"
}
```

**Response (Blocked - Has Subscription):**
```json
{
  "detail": "Cannot delete account while subscription is active. Access remains until 2025-11-01. Please wait until your billing cycle ends or contact support."
}
```
Status Code: 404

#### POST /api/v1/users/me/cancel-deletion
Cancel pending account deletion (restore to active status).

**Response:**
```json
{
  "status": "cancelled",
  "message": "Account deletion cancelled successfully"
}
```

#### GET /api/v1/users/me/deletion-status
Get current account deletion status.

**Response:**
```json
{
  "status": "pending_deletion",
  "deletion_requested_at": "2025-10-25T10:30:00Z",
  "deletion_scheduled_at": "2025-11-24T10:30:00Z",
  "grace_period_remaining_days": 28,
  "message": "Account is scheduled for deletion. You can cancel this request."
}
```

## Email Templates

### 1. Account Deletion Scheduled
**Subject:** "Account Deletion Scheduled - You have time to change your mind"

**Sent:** When user requests deletion

**Content:**
- Deletion date
- Grace period (30 days)
- "Cancel Deletion" button
- What will be deleted
- Warning that action cannot be undone

### 2. Account Deletion Confirmed
**Subject:** "Your Serelo account has been deleted"

**Sent:** After permanent deletion

**Content:**
- Confirmation of deletion
- What was deleted
- Optional feedback link
- Welcome back message

### 3. Inactive Account Warning (First)
**Subject:** "⚠️ Your Serelo account is inactive"

**Sent:** At 90 days inactive

**Content:**
- Days inactive
- Deletion date if no action taken
- Login button

### 4. Inactive Account Warning (Final)
**Subject:** "🚨 FINAL WARNING: Your Serelo account will be deleted"

**Sent:** At 120 days inactive

**Content:**
- Days inactive
- URGENT deletion warning
- Login button
- Deadline emphasized

## Database Schema

### Users Collection
```javascript
{
  "_id": ObjectId,
  "status": "active" | "pending_deletion",
  "deletion_requested_at": DateTime,
  "deletion_scheduled_at": DateTime,
  "deletion_reason": String,
  "last_login_at": DateTime
}
```

### Subscriptions Collection
```javascript
{
  "_id": ObjectId,
  "userId": ObjectId,
  "status": "active" | "cancelled" | "expired",
  "billing_cycle_end": DateTime,
  "cancelled_at": DateTime,
  "cancel_at_period_end": Boolean
}
```

## Testing

### Unit Tests
**File:** `backend/tests/test_account_deletion_subscriptions.py`

**Coverage:**
- ✅ Active subscription blocks deletion
- ✅ Cancelled yearly plan (11 months remaining) blocks deletion
- ✅ Cancelled monthly plan (20 days remaining) blocks deletion
- ✅ Free tier allows deletion
- ✅ Deletion allowed after billing cycle ends
- ✅ Email notifications sent

**Run tests:**
```bash
docker exec -w /app serelo_api pytest tests/test_account_deletion_subscriptions.py -v
```

### Manual Testing

**Test Case 1: Protected Deletion**
1. Create user with active subscription
2. Attempt: POST /api/v1/users/me/request-deletion
3. Expected: 404 error with message explaining protection

**Test Case 2: Allowed Deletion**
1. Create free tier user
2. Attempt: POST /api/v1/users/me/request-deletion
3. Expected: 200 success with scheduled date

**Test Case 3: Grace Period Cancellation**
1. Request deletion (from Test Case 2)
2. Attempt: POST /api/v1/users/me/cancel-deletion
3. Expected: 200 success, status back to "active"

## Celery Task Configuration

### Schedule Inactive Account Cleanup
**File:** `backend/app/tasks/celery_config.py` (or wherever Celery Beat is configured)

```python
from celery.schedules import crontab

beat_schedule = {
    'cleanup-inactive-accounts': {
        'task': 'cleanup_inactive_accounts',
        'schedule': crontab(day_of_month='1', hour=4, minute=0),  # 1st of month, 4 AM UTC
    },
}
```

## Monitoring & Alerts

### Key Metrics to Monitor
1. **Deletion Requests Blocked**: Count of users protected by subscription check
2. **Inactive Account Warnings Sent**: Daily count
3. **Accounts Scheduled for Deletion**: Current count
4. **Accounts Permanently Deleted**: Daily count

### Logs to Watch
```
"Account deletion requested for user: [REDACTED]"
"Cannot delete account [REDACTED] - has active subscription until [DATE]"
"Sent deletion scheduled email to [REDACTED]"
"Scheduled deletion for user [REDACTED] - inactive for [N] days"
```

## Production Deployment Checklist

- [x] Code changes deployed
- [x] SMTP environment variables configured
- [x] Email templates tested
- [x] Unit tests passing
- [x] Database indexes verified
- [ ] Celery Beat schedule configured
- [ ] Monitoring alerts set up
- [ ] Customer support team notified
- [ ] Documentation updated
- [ ] Legal team review (GDPR compliance)

## Support & Troubleshooting

### Common Issues

**Issue:** User reports "Cannot delete account" error
**Solution:** Check subscription status and billing_cycle_end date. Explain remaining paid time.

**Issue:** Inactive account emails not sending
**Solution:** Verify Celery Beat schedule, check SMTP configuration

**Issue:** User wants immediate deletion despite subscription
**Solution:** Manual intervention required - contact legal/compliance team

## Contact

For questions or issues, contact:
- **Engineering:** Backend team
- **Legal/Compliance:** For GDPR-related questions
- **Support:** For user-facing issues

---

**Last Updated:** October 25, 2025
**Version:** 1.0
**Author:** Development Team
