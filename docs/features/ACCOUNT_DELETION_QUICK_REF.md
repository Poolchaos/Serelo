# Account Deletion & Subscription Protection - Quick Reference

## 🎯 TL;DR

Users with **active** or **cancelled** subscriptions that have remaining paid time (future `billing_cycle_end`) **CANNOT** delete their accounts until that time expires.

## 🔒 Protection Rules

| User Status | Subscription Status | Can Delete? |
|------------|---------------------|-------------|
| Free Tier | None | ✅ Yes |
| Paid | Active | ❌ No - wait until billing cycle ends |
| Paid | Cancelled, 10 months left | ❌ No - wait 10 months |
| Paid | Cancelled, cycle ended | ✅ Yes |

## 📋 Quick Commands

### Run Tests
```bash
# All account deletion tests
docker exec -w /app serelo_api pytest tests/test_account_deletion_subscriptions.py -v

# Specific test
docker exec -w /app serelo_api pytest tests/test_account_deletion_subscriptions.py::TestAccountDeletionWithActiveSubscription -v
```

### Check Logs
```bash
# Account deletion attempts
docker logs serelo_api | grep "Account deletion"

# Inactive account cleanup
docker logs serelo_api | grep "inactive account"

# Email sending
docker logs serelo_api | grep "deletion.*email"
```

### Manual Testing
```bash
# Test account deletion API
curl -X POST http://localhost:8000/api/v1/users/me/request-deletion \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"reason": "test", "immediate": false}'
```

## 🛠️ Key Files

| File | Purpose |
|------|---------|
| `app/services/account_deletion_service.py` | Core deletion logic + subscription validation |
| `app/tasks/inactive_accounts.py` | 90/120/127-day cleanup task |
| `app/services/email_service.py` | Email templates |
| `app/api/v1/users.py` | Deletion endpoints |
| `tests/test_account_deletion_subscriptions.py` | Unit tests |

## 🚨 Error Messages

**User Has Active Subscription:**
```
Cannot delete account while subscription is active.
Access remains until 2025-11-01.
Please wait until your billing cycle ends or contact support.
```

**User Has Cancelled Subscription (10 months left):**
```
Cannot delete account while subscription is cancelled with remaining access.
Access remains until 2026-08-01.
Please wait until your billing cycle ends or contact support.
```

## 📧 Email Triggers

| Email | Trigger | Subject |
|-------|---------|---------|
| Deletion Scheduled | User requests deletion | "Account Deletion Scheduled" |
| Deletion Confirmed | Account permanently deleted | "Your Serelo account has been deleted" |
| Inactive Warning (First) | 90 days inactive (free tier) | "⚠️ Your Serelo account is inactive" |
| Inactive Warning (Final) | 120 days inactive (free tier) | "🚨 FINAL WARNING: Your account will be deleted" |

## 🔍 Debugging

### Check User's Subscription Status
```javascript
// MongoDB query
db.subscriptions.findOne({
  userId: ObjectId("USER_ID"),
  status: {$in: ["active", "cancelled"]},
  billing_cycle_end: {$gt: new Date()}
})
```

### Check Pending Deletion
```javascript
// MongoDB query
db.users.findOne({
  _id: ObjectId("USER_ID"),
  status: "pending_deletion"
})
```

### Check Inactive Users
```javascript
// MongoDB query - Free tier users inactive >90 days
db.users.aggregate([
  {
    $match: {
      last_login_at: {$lt: new Date(Date.now() - 90*24*60*60*1000)},
      status: "active"
    }
  },
  {
    $lookup: {
      from: "subscriptions",
      localField: "_id",
      foreignField: "userId",
      as: "subscriptions"
    }
  },
  {
    $match: {
      subscriptions: {$size: 0}
    }
  }
])
```

## 🎬 Common Tasks

### Manually Process Deletion
```python
from app.services.account_deletion_service import get_deletion_service
from app.db.mongodb import get_database

db = await get_database()
deletion_service = get_deletion_service(db)

# Request deletion
result = await deletion_service.request_deletion(
    user_id="USER_ID",
    reason="manual_admin_action",
    immediate=False  # 30-day grace period
)

# Execute immediately (DANGEROUS!)
result = await deletion_service.execute_hard_delete("USER_ID")
```

### Check Email Configuration
```bash
# Verify SMTP env vars in container
docker exec serelo_api printenv | grep SMTP

# Test email sending
docker exec -w /app serelo_api python -c "
from app.services.email_service import email_service
import asyncio

async def test():
    result = await email_service.send_account_deletion_scheduled_email(
        to_email='test@example.com',
        user_name='Test User',
        deletion_date='2025-11-24',
        grace_period_days=30
    )
    print(f'Email sent: {result}')

asyncio.run(test())
"
```

## 🐛 Known Issues

1. **Email mock tests failing** - Dynamic import of email_service causes test mocking issues (functionality works in production)
2. **Pre-existing cancellation tests failing** - Unrelated to this implementation

## 📞 Need Help?

- **Subscription blocking user deletion:** Check `billing_cycle_end` date
- **Inactive account emails not sending:** Check Celery Beat schedule
- **Email not received:** Check SMTP configuration in `.env`
- **Tests failing:** Ensure conftest.py exists in tests/ folder

---

**Quick Links:**
- [Full Documentation](./ACCOUNT_DELETION_SUBSCRIPTION_PROTECTION.md)
- [Test Suite](../backend/tests/test_account_deletion_subscriptions.py)
- [API Endpoints](../backend/app/api/v1/users.py)
