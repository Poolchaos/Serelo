# Billing System Testing Guide - Post Payment Overhaul

## Changes Summary
- Fixed plan hierarchy (added BUSINESS & ENTERPRISE tiers)
- Removed upgrade blocking
- Added unlimited plan handling (-1 quota)
- Added reactivation endpoint
- Improved downgrade flow

---

## Critical Test Cases

### BC1: Plan Hierarchy Validation
**Purpose:** Verify all 5 tiers are correctly ordered

**Test:**
```python
from app.models.billing import PLAN_HIERARCHY, PlanType

def test_plan_hierarchy():
    assert PLAN_HIERARCHY[PlanType.FREE] == 0
    assert PLAN_HIERARCHY[PlanType.STARTER] == 1
    assert PLAN_HIERARCHY[PlanType.PRO] == 2
    assert PLAN_HIERARCHY[PlanType.BUSINESS] == 3
    assert PLAN_HIERARCHY[PlanType.ENTERPRISE] == 4
```

**Expected:** ✅ All assertions pass

---

### BC2: Upgrade Flow (No Cancellation Required)
**Scenario:** User on STARTER wants to upgrade to PRO

**Steps:**
1. Create user with active STARTER subscription
2. POST `/billing/checkout` with `plan_type=PRO`
3. Verify response allows checkout

**Expected:**
- ✅ Returns `checkout_url`
- ✅ No blocking error
- ✅ No "cancel first" message

---

### BC3: Downgrade Flow (Deferred to Period End)
**Scenario:** User on PRO wants to downgrade to STARTER

**Steps:**
1. Create user with active PRO subscription
2. POST `/billing/checkout` with `plan_type=STARTER`
3. Verify response allows checkout
4. Complete payment via webhook
5. Check subscription record

**Expected:**
- ✅ Checkout allowed
- ✅ `downgrade_to` field set to STARTER
- ✅ Current subscription remains active
- ✅ Downgrade applied at `current_period_end`

---

### BC4: Same-Plan Blocking
**Scenario:** User tries to subscribe to same plan they already have

**Steps:**
1. Create user with active STARTER subscription
2. POST `/billing/checkout` with `plan_type=STARTER`

**Expected:**
- ✅ Returns 400 error
- ✅ Message: "already have an active STARTER subscription"

---

### BC5: Unlimited Quota - Backend Usage Calculation
**Scenario:** Enterprise user with unlimited posts

**Setup:**
```python
subscription = {
    "plan_type": "ENTERPRISE",
    "status": "active",
    "posts_used": 100,
    "posts_limit": -1  # Unlimited
}
```

**Test:**
```
GET /billing/usage
```

**Expected Response:**
```json
{
    "posts_used": 100,
    "posts_limit": -1,
    "posts_remaining": -1,  // NOT 0 or negative number
    "usage_percentage": 0.0  // NOT calculated
}
```

---

### BC6: Unlimited Quota - No Blocking
**Scenario:** Enterprise user should never be blocked from generating

**Test Cases:**
1. **Magic Edit:** POST `/posts/{id}/edit-selection`
2. **Post Generation:** POST `/posts/generate`
3. **Bulk Generation:** POST `/posts/bulk-generate`

**Expected:**
- ✅ All endpoints succeed (200/201)
- ✅ No 429 (quota exceeded) errors
- ✅ `posts_used` increments normally

---

### BC7: Reactivation Flow
**Scenario:** User cancelled subscription but changes mind

**Steps:**
1. Create subscription with `cancel_at_period_end=True`
2. POST `/billing/reactivate-subscription`
3. Check subscription record

**Expected:**
```json
{
    "status": "active",
    "cancel_at_period_end": false,  // Reset to false
    "downgrade_to": null  // Cleared if was set
}
```

---

### BC8: Webhook - Upgrade Cancels Old Subscription
**Scenario:** User upgrades from STARTER to PRO via Paystack

**Steps:**
1. User has active STARTER subscription (sub1)
2. Webhook: `subscription.create` for PRO plan (sub2)
3. Check database

**Expected:**
- ✅ sub1.status = "cancelled"
- ✅ sub1.cancel_at_period_end = true
- ✅ sub2.status = "active"
- ✅ Only one subscription has status="active"

---

### BC9: Webhook - Downgrade Processing at Period End
**Scenario:** User downgraded from PRO to STARTER, period just ended

**Steps:**
1. Subscription with `downgrade_to="STARTER"`
2. `current_period_end` in past
3. Webhook: `subscription.disable` (period ended)
4. Check database

**Expected:**
- ✅ Old PRO subscription: status="expired"
- ✅ New STARTER subscription created automatically
- ✅ `downgrade_to` field cleared

---

### BC10: Frontend - Unlimited Display
**Scenario:** Enterprise user views billing page

**Test:**
1. Login as Enterprise user
2. Navigate to `/billing`
3. Check displayed values

**Expected Display:**
- Monthly Limit: "Unlimited" (not "-1")
- Remaining: "∞" (not "-1")
- Usage text: "100/∞ posts"
- Usage bar: 0% or hidden

---

### BC11: Frontend - No Warnings for Unlimited
**Scenario:** Enterprise user navigates app

**Test:**
1. Login as Enterprise user with 1000 posts used
2. Visit multiple pages

**Expected:**
- ✅ Header shows "1000/∞ posts" (no red banner)
- ✅ No "exceeded limit" warnings
- ✅ No billing redirect on generation pages
- ✅ No warning popups

---

### BC12: Frontend - Button Text Simplification
**Scenario:** User views available plans

**Test:**
1. Visit `/billing` on any plan
2. Check plan card buttons

**Expected:**
- All buttons say: "Select [Plan Name]"
- NOT "Upgrade to [Plan]" or "Downgrade to [Plan]"

---

## Edge Cases

### EC1: User with No Subscription
**Test:** User never subscribed, attempts generation

**Expected:**
- Default to FREE plan limits
- Allow basic generation up to FREE limit

---

### EC2: Subscription in "pending" Status
**Test:** User just initiated payment, webhook not yet received

**Expected:**
- Treat as active subscription
- Allow generation based on plan limits

---

### EC3: Multiple Active Subscriptions (Bug State)
**Test:** Database somehow has 2 active subscriptions

**Expected:**
- System uses higher-tier plan
- OR: System blocks and requires support intervention

---

### EC4: Negative posts_used Value
**Test:** Database corruption, `posts_used=-5`

**Expected:**
- System treats as 0
- No crashes or undefined behavior

---

### EC5: Downgrade During Grace Period
**Test:** User downgraded, tries to upgrade before period ends

**Expected:**
- `downgrade_to` field cleared
- New upgrade processed normally

---

## Regression Tests (Previous Bugs)

### RG1: PRO to ENTERPRISE Treated as Downgrade
**Fixed:** Added BUSINESS and ENTERPRISE to hierarchy

**Test:**
```python
assert PLAN_HIERARCHY[PlanType.PRO] < PLAN_HIERARCHY[PlanType.ENTERPRISE]
```

---

### RG2: Upgrade Blocked Requiring Cancellation
**Fixed:** Removed blocking for upgrades

**Test:**
1. User on STARTER
2. Attempt upgrade to PRO
3. Should succeed without cancelling

---

### RG3: Unlimited Users Blocked from Actions
**Fixed:** Added `-1` checks throughout codebase

**Test:**
1. Enterprise user with `posts_limit=-1`
2. Attempt any generation action
3. Should succeed

---

### RG4: Display Shows -1 Instead of Unlimited
**Fixed:** Conditional rendering in frontend

**Test:**
1. Check `/billing` page
2. Check header usage display
3. All should show "Unlimited" or "∞"

---

## Performance Tests

### PT1: Webhook Processing Speed
**Test:** Send 100 webhooks in rapid succession

**Expected:**
- All processed within 5 seconds
- No race conditions
- No duplicate subscriptions

---

### PT2: Usage Calculation Performance
**Test:** GET `/billing/usage` with user who has 10,000 posts_used

**Expected:**
- Response time < 200ms
- Correct calculation
- No database timeout

---

## Security Tests

### ST1: Cross-User Subscription Access
**Test:** User A tries to access User B's subscription

**Expected:**
- ✅ 403 Forbidden or 404 Not Found
- ✅ No data leakage

---

### ST2: Webhook Signature Verification
**Test:** Send webhook with invalid signature

**Expected:**
- ✅ Webhook rejected
- ✅ No processing occurs

---

## Database Integrity Tests

### DB1: Unique Active Subscription Index
**Test:** Attempt to insert 2 active subscriptions for same user

**Expected:**
- ✅ Second insert fails with unique constraint error
- ✅ Only one active subscription exists

---

### DB2: Subscription Quota Consistency
**Test:** Check all subscriptions in database

**Expected:**
- `posts_used` >= 0
- `posts_limit` >= -1 (no other negative values)
- If `posts_limit=-1`, plan must be ENTERPRISE

---

## Sign-Off Checklist

- [ ] All Critical Test Cases (BC1-BC12) pass
- [ ] All Edge Cases (EC1-EC5) handled correctly
- [ ] All Regression Tests (RG1-RG4) pass
- [ ] Performance tests meet criteria
- [ ] Security tests pass
- [ ] Database integrity maintained
- [ ] Frontend displays correctly in 3+ browsers
- [ ] No console errors in browser
- [ ] No uncaught exceptions in API logs
- [ ] Monitoring shows no anomalies

---

## Test Execution Commands

### Run Backend Tests
```bash
# In Docker container
docker-compose exec api pytest tests/test_billing_*.py -v

# With coverage
docker-compose exec api pytest tests/test_billing_*.py --cov=app.api.v1.billing --cov-report=html
```

### Run Frontend Tests (when implemented)
```bash
cd frontend
npm test -- billing
```

### Manual Testing Checklist
1. Test BC2 (Upgrade): Login, visit /billing, click "Select PRO"
2. Test BC10 (Display): Login as Enterprise, check displays
3. Test BC11 (No Warnings): Login as Enterprise, navigate app
4. Test BC12 (Button Text): Check all plan buttons say "Select"

---

## Known Limitations

1. **Pro-ration not implemented:** Upgrades don't credit unused time
2. **Paystack subscription pages not integrated:** Manual plan selection only
3. **Webhook event deduplication:** No idempotency key checking yet
4. **Test coverage:** ~60% (target 80%+)
