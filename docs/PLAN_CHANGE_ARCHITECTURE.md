# Plan Change Architecture Documentation

## Overview

This document describes the complete architecture for handling plan upgrades and downgrades in Serelo, including payment timing, subscription transitions, and scheduled task execution.

## Core Principles

1. **Upgrades are immediate** - User pays now, gets access immediately
2. **Downgrades are deferred** - No immediate payment, takes effect at billing cycle end
3. **Same-plan resubscribe is blocked** - Prevents duplicate charges
4. **One active subscription** - System enforces single active subscription per user

---

## Plan Hierarchy

```
FREE (0) → STARTER (1) → PRO (2) → BUSINESS (3) → ENTERPRISE (4)
```

Defined in `backend/app/models/billing.py`:
```python
PLAN_HIERARCHY = {
    PlanType.FREE: 0,
    PlanType.STARTER: 1,
    PlanType.PRO: 2,
    PlanType.BUSINESS: 3,
    PlanType.ENTERPRISE: 4,
}
```

---

## Upgrade Flow (Immediate Payment)

### Trigger
User clicks "Select Plan" for a HIGHER tier (e.g., STARTER → PRO)

### Backend: `/api/v1/billing/checkout`
**File**: `backend/app/api/v1/billing.py` (lines 282-420)

```python
# 1. Detect upgrade
current_tier = PLAN_HIERARCHY.get(current_plan, 0)
requested_tier = PLAN_HIERARCHY.get(requested_plan, 0)
is_upgrade = requested_tier > current_tier

# 2. Create Paystack checkout session
if is_upgrade:
    transaction_data = await paystack_service.initialize_transaction(
        email=user_email,
        amount=new_plan_price,
        plan_type=new_plan,
        callback_url=f"{FRONTEND_URL}/billing/success"
    )

    return {
        "checkout_url": transaction_data["authorization_url"],
        "reference": transaction_data["reference"]
    }
```

### Payment Flow
1. User redirected to Paystack
2. User completes payment
3. Paystack redirects to `/billing/success?reference=xxx`
4. Frontend calls `/api/v1/billing/verify-payment/{reference}`

### Backend: `/api/v1/billing/verify-payment/{reference}`
**File**: `backend/app/api/v1/billing.py` (lines 423-590)

```python
# 1. Verify payment with Paystack
paystack_data = await paystack_service.verify_transaction(reference)

# 2. Cancel old active subscriptions
await subscriptions_collection.update_many(
    {"user_id": user_id, "status": "active"},
    {"$set": {
        "status": "cancelled",
        "cancelled_at": now,
        "cancellation_reason": "Upgraded to new plan"
    }}
)

# 3. Create new subscription (immediate activation)
new_subscription = Subscription(
    user_id=user_id,
    plan_type=new_plan,
    status="active",
    billing_cycle_start=now,
    billing_cycle_end=now + timedelta(days=30),
    posts_limit=new_plan_limit,
    posts_used=0  # Or carry over from old plan
)
await subscriptions_collection.insert_one(new_subscription.dict())
```

### Frontend: `BillingPage.tsx`
**File**: `frontend/src/pages/BillingPage.tsx` (lines 135-185)

```typescript
const handleUpgrade = async (planId: string) => {
  const response = await fetch('/api/v1/billing/checkout', {
    method: 'POST',
    body: JSON.stringify({ plan_type: planId }),
  });

  const data = await response.json();

  // Redirect to Paystack for payment
  if (data.checkout_url) {
    window.location.href = data.checkout_url;
  }
};
```

---

## Downgrade Flow (Deferred, No Payment)

### Trigger
User clicks "Select Plan" for a LOWER tier (e.g., BUSINESS → PRO)

### Backend: `/api/v1/billing/checkout`
**File**: `backend/app/api/v1/billing.py` (lines 328-353)

```python
# 1. Detect downgrade
current_tier = PLAN_HIERARCHY.get(current_plan, 0)
requested_tier = PLAN_HIERARCHY.get(requested_plan, 0)
is_downgrade = requested_tier < current_tier

# 2. Mark subscription for downgrade (NO payment)
if is_downgrade:
    await subscriptions_collection.update_one(
        {"_id": subscription.id},
        {"$set": {
            "downgrade_to": requested_plan,
            "updated_at": now
        }}
    )

    # Return immediately - no Paystack redirect
    return {
        "message": f"Downgrade to {new_plan_name} scheduled",
        "downgrade_scheduled": True,
        "effective_date": subscription.billing_cycle_end,
        "current_plan": current_plan,
        "downgrade_to": requested_plan
    }
```

### Frontend: `BillingPage.tsx`
**File**: `frontend/src/pages/BillingPage.tsx` (lines 162-178)

```typescript
const data = await response.json();

// Handle downgrade (no payment)
if (data.downgrade_scheduled) {
  toast.success(data.message || 'Downgrade scheduled successfully');
  await refetch();  // Refresh subscription data
  await loadPlans();
  setTimeout(() => window.location.reload(), 1000);
}
// Handle upgrade (payment required)
else if (data.checkout_url) {
  window.location.href = data.checkout_url;
}
```

### UI Display
**File**: `frontend/src/pages/BillingPage.tsx` (lines 472-495)

Shows amber alert banner:
```
⚠️ Plan Change Scheduled
Your plan will change from BUSINESS to PRO on December 4, 2025.
Your current plan benefits will remain active until then.
```

---

## Downgrade Execution (Scheduled Task)

### When
Daily cron job or manual execution: `python -m app.tasks.subscription_tasks`

### Process
**File**: `backend/app/services/cancellation_enforcement_service.py` (lines 419-585)

```python
async def process_scheduled_downgrades():
    """
    Runs daily to process downgrades where billing_cycle_end has passed
    """
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    tomorrow = today + timedelta(days=1)

    # 1. Find subscriptions ready for downgrade
    pending_downgrades = db.subscriptions.find({
        "status": "active",
        "downgrade_to": {"$exists": True, "$ne": None},
        "billing_cycle_end": {"$lt": tomorrow}
    })

    async for subscription in pending_downgrades:
        # 2. Cancel old subscription
        await db.subscriptions.update_one(
            {"_id": subscription["_id"]},
            {"$set": {
                "status": "cancelled",
                "cancelled_at": now,
                "cancellation_reason": f"Downgraded to {new_plan}"
            }}
        )

        # 3. Create new subscription with downgraded plan
        new_subscription = Subscription(
            user_id=subscription["user_id"],
            plan_type=subscription["downgrade_to"],  # The target plan
            status="active",
            posts_used=0,  # Reset for new billing cycle
            posts_limit=new_plan_limit,
            billing_cycle_start=now,
            billing_cycle_end=now + timedelta(days=30),
            next_billing_date=now + timedelta(days=30)
        )
        await db.subscriptions.insert_one(new_subscription.dict())

        # 4. Send confirmation email
        await email_service.send_downgrade_confirmation_email(...)

        # 5. Cancel excess scheduled posts
        await cancel_future_scheduled_posts(user_id, new_plan_limit)

        # 6. Disconnect excess social accounts
        await disconnect_excess_accounts(user_id, new_plan_max_accounts)

        # 7. Reset quota to new plan limits
        await reset_quota_to_plan(user_id, new_plan)
```

### Cron Schedule
```bash
# Run daily at midnight
0 0 * * * cd /app && python -m app.tasks.subscription_tasks
```

---

## Edge Cases

### 1. Upgrade During Downgrade Period
**Scenario**: User has PRO with `downgrade_to: starter`, then upgrades to BUSINESS

**Behavior**:
- Upgrade takes precedence (immediate payment)
- `downgrade_to` field is cleared when payment verified
- Old PRO subscription cancelled
- New BUSINESS subscription activated immediately

### 2. Cancel During Downgrade Period
**Scenario**: User has PRO with `downgrade_to: starter`, then cancels

**Behavior**:
- Sets `cancel_at_period_end: true`
- `downgrade_to` field is cleared
- User keeps PRO access until billing_cycle_end
- Then downgraded to FREE (not STARTER)

### 3. Multiple Rapid Plan Changes
**Scenario**: User rapidly changes plans: STARTER → PRO → BUSINESS → PRO

**Behavior**:
- Each change is independent
- Upgrades: Each payment creates new subscription
- Downgrades: Each request overwrites `downgrade_to` field
- Only the LAST downgrade request takes effect

### 4. Same Plan Resubscription
**Scenario**: User has active PRO, tries to select PRO again

**Behavior**:
- Blocked with 400 error
- Message: "You already have an active PRO subscription"
- Prevents duplicate charges

---

## Database Schema

### Subscription Document
```json
{
  "_id": ObjectId("..."),
  "user_id": ObjectId("..."),
  "plan_type": "business",
  "status": "active",
  "downgrade_to": "pro",  // Only set when downgrade scheduled
  "cancel_at_period_end": false,
  "billing_cycle_start": "2025-11-04T07:00:00",
  "billing_cycle_end": "2025-12-04T07:00:00",
  "next_billing_date": "2025-12-04T07:00:00",
  "posts_used": 25,
  "posts_limit": 500,
  "amount": 1999.00,
  "cancelled_at": null,
  "cancellation_reason": null,
  "paystack_customer_code": "CUS_xxx",
  "paystack_subscription_code": "SUB_xxx",
  "created_at": "2025-11-04T07:00:00",
  "updated_at": "2025-11-04T07:00:00"
}
```

### Key Fields
- `status`: `"active"` or `"cancelled"`
- `downgrade_to`: `null` or `"starter"/"pro"/"business"` (only set when downgrade scheduled)
- `cancel_at_period_end`: `true` when user cancels subscription
- `billing_cycle_end`: Date when subscription expires or downgrade takes effect

---

## Testing

### Test Coverage
**File**: `backend/tests/test_plan_change_flows.py`

Tests:
1. ✅ Upgrade flow - immediate payment required
2. ✅ Downgrade flow - no payment, scheduled for period end
3. ✅ Same-plan resubscribe - blocked with 400 error
4. ✅ Downgrade execution - scheduled task processes correctly
5. ✅ Upgrade during downgrade period - upgrade takes precedence

### Manual Testing
```bash
# 1. Register test user
# 2. Upgrade to BUSINESS (should redirect to Paystack)
# 3. Downgrade to PRO (should NOT redirect, show success message)
# 4. Set billing_cycle_end to yesterday:
docker-compose exec api python app/set_billing_cycle_yesterday.py test@example.com

# 5. Run scheduled task:
docker-compose exec api python -m app.tasks.subscription_tasks

# 6. Verify subscriptions:
docker-compose exec api python app/check_all_subs.py test@example.com
```

---

## Key Files

### Backend
- `backend/app/api/v1/billing.py` - Checkout, payment verification endpoints
- `backend/app/services/cancellation_enforcement_service.py` - Downgrade execution logic
- `backend/app/tasks/subscription_tasks.py` - Scheduled task runner
- `backend/app/models/billing.py` - Plan definitions, hierarchy

### Frontend
- `frontend/src/pages/BillingPage.tsx` - Plan selection, checkout, downgrade UI
- `frontend/src/hooks/useUserPlan.ts` - Subscription data fetching

### Database
- Collection: `subscriptions` - Active and cancelled subscriptions
- Collection: `transactions` - Payment transaction records

---

## Deployment Checklist

- [ ] Configure cron job for `subscription_tasks.py` (daily at midnight)
- [ ] Set up Paystack webhook for production
- [ ] Configure email service for downgrade notifications
- [ ] Test upgrade flow end-to-end in staging
- [ ] Test downgrade flow end-to-end in staging
- [ ] Monitor scheduled task logs daily
- [ ] Set up alerts for task failures

---

## Monitoring

### Metrics to Track
1. **Upgrade success rate** - Payment completion percentage
2. **Downgrade rate** - How many users downgrade vs cancel
3. **Task execution** - Daily scheduled task success/failure
4. **Payment failures** - Paystack verification failures
5. **Edge case frequency** - Upgrade during downgrade, rapid changes

### Logs to Monitor
```bash
# Scheduled task execution
grep "Subscription downgrade processing completed" /var/log/serelo/tasks.log

# Upgrade success
grep "Payment verified and subscription activated" /var/log/serelo/api.log

# Downgrade scheduled
grep "Downgrade to .* scheduled" /var/log/serelo/api.log
```

---

## Future Enhancements

1. **Prorated refunds** - When downgrading, calculate unused time and refund
2. **Immediate downgrade option** - Allow users to downgrade immediately with refund
3. **Trial periods** - Free trial for new paid plan signups
4. **Annual billing** - Discount for annual subscriptions
5. **Add-ons** - Extra posts, extra accounts as one-time purchases
6. **Grace period** - 3-day grace after billing_cycle_end before enforcement

---

## Contact

For questions or issues with plan change flows:
- Tech Lead: Phillip Juan (phillip-juan@artemisinnovations.co.za)
- Documentation: `/docs/PLAN_CHANGE_ARCHITECTURE.md`
- Tests: `/backend/tests/test_plan_change_flows.py`
