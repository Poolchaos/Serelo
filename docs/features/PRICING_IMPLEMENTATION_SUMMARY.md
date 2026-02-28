# Pricing Implementation Summary
**Date:** October 19, 2025
**Status:** Phase 1 Complete - Code Updated, Paystack Configuration Required

---

## ✅ COMPLETED CHANGES

### 1. **Backend Models Updated**

#### `backend/app/schemas/billing.py`
- ✅ Added `PlanType.BUSINESS` enum value
- ✅ Updated `PlanDetails` schema:
  - Changed price description from "Price in ZAR" to "Price in USD"
  - Added `currency` field (default="USD")
- ✅ Updated `CreateCheckoutResponse` schema:
  - Changed amount description to generic "Amount in cents"
  - Added `currency` field

#### `backend/app/models/billing.py`
- ✅ Updated `Subscription` model:
  - Changed amount comment from "Monthly amount in ZAR" to "Monthly amount in USD"
  - Added `currency` field (default="USD")
- ✅ Updated `PaymentTransaction` model:
  - Changed amount comment from "Amount in ZAR" to "Amount in USD"
  - Added `currency` field (default="USD")
- ✅ Updated `PLAN_DEFINITIONS` with new USD pricing:

  | Tier | Old Price | New Price | Old Limit | New Limit | Change |
  |------|-----------|-----------|-----------|-----------|--------|
  | Free | R0 | $0 | 10 posts | 10 posts | No change |
  | Starter | R450 | **$23** | 100 posts | **50 posts** | -50% limit, 60% of $38 median |
  | Pro | R1200 | **$59** | 250 posts | **150 posts** | -40% limit, 60% of $98 median |
  | Business | N/A | **$125** | N/A | **500 posts** | NEW TIER, 60% of $208 median |

### 2. **Backend Services Updated**

#### `backend/app/services/paystack_service.py`
- ✅ Updated `initialize_transaction()` method:
  - Added `currency` parameter (default="USD")
  - Changed comment from "Convert ZAR to kobo" to "Convert to cents"
  - Changed variable from `amount_kobo` to `amount_cents`
  - Currency now dynamic (was hardcoded "ZAR")
- ✅ Updated `create_plan()` method:
  - Added `currency` parameter (default="USD")
  - Changed comment from "Convert ZAR to kobo" to "Convert to cents"
  - Changed variable from `amount_kobo` to `amount_cents`
  - Currency now dynamic

#### `backend/app/api/v1/billing.py`
- ✅ Updated `get_plans()` endpoint:
  - Changed docstring from "ZAR pricing" to "USD pricing"
  - Added `currency` field to PlanDetails response
- ✅ Updated `create_checkout()` endpoint:
  - Extracts currency from plan_info
  - Passes currency to `initialize_transaction()`
  - Stores currency in PaymentTransaction record

### 3. **Test Data Updated**

#### `backend/seed_test_data.py`
- ✅ Updated FREE subscription for test user:
  - Added `currency: "USD"` field
- ✅ Updated PRO subscription for admin user:
  - Changed `posts_limit` from 250 to 150
  - Changed `amount` from "1200.00" to "59.00"
  - Changed `paystack_plan_code` from old code to "PLN_pro_usd_59"
  - Added `currency: "USD"` field

---

## 🔧 REQUIRED: PAYSTACK CONFIGURATION

### **Action Required: Create USD Plans in Paystack Dashboard**

You need to create **3 new subscription plans** in your Paystack dashboard:

#### **Plan 1: Starter ($23/month)**
```
Plan Name: Serelo Starter Plan
Amount: $23.00 USD (or 2300 cents)
Interval: Monthly
Currency: USD
Description: Monthly subscription for 50 posts
```
**After creation, copy the plan code (format: PLN_xxxxx) and update:**
- `backend/app/models/billing.py` line 152 (currently: `"PLN_starter_usd_23"`)

#### **Plan 2: Pro ($59/month)**
```
Plan Name: Serelo Pro Plan
Amount: $59.00 USD (or 5900 cents)
Interval: Monthly
Currency: USD
Description: Monthly subscription for 150 posts
```
**After creation, copy the plan code and update:**
- `backend/app/models/billing.py` line 168 (currently: `"PLN_pro_usd_59"`)

#### **Plan 3: Business ($125/month)**
```
Plan Name: Serelo Business Plan
Amount: $125.00 USD (or 12500 cents)
Interval: Monthly
Currency: USD
Description: Monthly subscription for 500 posts
```
**After creation, copy the plan code and update:**
- `backend/app/models/billing.py` line 185 (currently: `"PLN_business_usd_125"`)

---

### **Paystack Dashboard Access**

1. Login to Paystack: https://dashboard.paystack.com/
2. Navigate to: **Settings > Plans**
3. Click **Create Plan** for each tier
4. Fill in the details above
5. Copy the generated plan codes
6. Update the placeholder codes in `billing.py`

---

### **Important: Currency Support Verification**

⚠️ **CRITICAL:** Verify that your Paystack account supports USD transactions.

- Paystack supports multiple currencies including USD, but this may depend on your account type and location
- If USD is not available, alternatives:
  1. Keep ZAR pricing for South African customers
  2. Consider Stripe as alternative payment gateway (has better USD support globally)
  3. Use Paystack's currency conversion features

**Test Plan:**
1. Create test plans in Paystack (use small amounts like $0.50)
2. Attempt checkout with test card
3. Verify transaction completes in USD
4. If fails, check Paystack docs or contact support

---

## 📝 TODO: FRONTEND UPDATES

The backend is ready, but the **frontend pricing display** needs updates:

### **Files to Update:**

1. **`frontend/src/pages/Pricing.tsx`** (or similar pricing page)
   - Update price display from ZAR to USD
   - Change "R450" → "$23"
   - Change "R1200" → "$59"
   - Add Business tier section ($125)
   - Update post limits (100→50, 250→150, new 500)
   - Add currency symbol/code display

2. **`frontend/src/components/billing/PricingCard.tsx`** (if exists)
   - Update currency formatting
   - Change from ZAR symbol (R) to USD symbol ($)

3. **`frontend/src/api/billing.ts`** (or API service)
   - No changes needed - API response now includes `currency` field
   - Can optionally add currency formatting helpers

4. **`frontend/src/pages/Billing.tsx`** (account/billing page)
   - Update current subscription display
   - Show currency next to amount
   - Update billing history table

### **Example Frontend Code:**

```typescript
// Before (ZAR)
<h3>R{plan.price}/month</h3>

// After (USD)
<h3>${plan.price}/month</h3>

// Or with currency field:
<h3>{plan.currency === 'USD' ? '$' : 'R'}{plan.price}/month</h3>
```

---

## 🧪 TESTING CHECKLIST

### **Phase 1: Backend Validation**
- [ ] Run backend tests: `pytest backend/tests/`
- [ ] Check for import errors: `python -m backend.app.main`
- [ ] Verify seed script: `python backend/seed_test_data.py`
- [ ] Confirm database schema migration (no errors)

### **Phase 2: Paystack Integration**
- [ ] Create USD plans in Paystack dashboard
- [ ] Update plan codes in `billing.py`
- [ ] Test checkout flow with test cards
- [ ] Verify webhook receives USD amounts
- [ ] Check transaction records show correct currency

### **Phase 3: End-to-End Testing**
- [ ] Load pricing page → displays $23/$59/$125
- [ ] Click "Subscribe to Starter" → Paystack checkout loads
- [ ] Enter test card → payment processes in USD
- [ ] Redirect to success page → subscription activates
- [ ] Check account page → shows "Starter - $23/month"
- [ ] Generate posts → quota decrements correctly (50 limit)
- [ ] Reach limit → shows upgrade prompt

### **Phase 4: Migration Testing**
- [ ] Existing FREE users → still see 10 posts limit
- [ ] Existing STARTER users (R450) → grandfather or migrate?
- [ ] Existing PRO users (R1200) → grandfather or migrate?
- [ ] Test downgrade flow (Pro → Starter)
- [ ] Test upgrade flow (Starter → Pro → Business)

---

## 🚨 MIGRATION STRATEGY FOR EXISTING USERS

### **Option A: Grandfather Existing Subscriptions (Recommended)**
Keep existing users on old ZAR pricing for 6 months:

```python
# Migration script (run once)
async def grandfather_existing_subscriptions():
    db = await get_database()

    # Mark existing paid subscriptions as "grandfathered"
    await db.subscriptions.update_many(
        {
            "plan_type": {"$in": ["starter", "pro"]},
            "status": "active",
            "currency": {"$exists": False}  # Old subscriptions
        },
        {
            "$set": {
                "currency": "ZAR",
                "is_grandfathered": True,
                "grandfather_expires": datetime.utcnow() + timedelta(days=180)
            }
        }
    )
```

**Pros:**
- No customer disruption
- Maintains trust
- Gives time to communicate changes

**Cons:**
- Dual currency management complexity
- Revenue inconsistency
- Need reminder emails at 5 months

### **Option B: Immediate Migration with Credit**
Convert all subscriptions to USD, apply credit for difference:

```python
async def migrate_to_usd_with_credit():
    # Calculate prorated credit
    # R450 ≈ $25 at R18:$1 rate
    # New price $23
    # Credit: $2/month × remaining months
    pass
```

**Pros:**
- Clean single-currency system
- Consistent reporting
- Easier to manage

**Cons:**
- Customer communication critical
- Potential churn risk
- Support ticket volume

### **Recommended: Option A** (Grandfather for 6 months)
- Notify existing customers via email
- Allow renewals at old rate through March 2026
- Auto-migrate on next renewal after that
- New signups get USD pricing only

---

## 📊 DEPLOYMENT STEPS

### **Step 1: Backup Current Production Data**
```bash
# SSH into production server
ssh user@<production-server>

# Backup MongoDB
docker exec serelo-mongo mongodump --out=/data/backup/pre-usd-migration

# Copy backup locally
docker cp serelo-mongo:/data/backup/pre-usd-migration ./backup-$(date +%Y%m%d)
```

### **Step 2: Deploy Backend Changes**
```bash
# Already on main branch with committed changes
git pull origin main

# Jenkins will auto-deploy or manually trigger:
# Navigate to Jenkins → serelo-api-prod → Build Now
```

### **Step 3: Update Paystack Plans**
- Create 3 USD plans in Paystack dashboard
- Copy plan codes
- Update `billing.py` with real codes
- Commit and push
- Re-deploy backend

### **Step 4: Run Database Migration**
```bash
# Connect to MongoDB
docker exec -it serelo-mongo mongosh serelo

# Add currency field to existing subscriptions
db.subscriptions.updateMany(
  { currency: { $exists: false } },
  { $set: { currency: "ZAR", is_grandfathered: true } }
)

# Add currency field to existing transactions
db.payment_transactions.updateMany(
  { currency: { $exists: false } },
  { $set: { currency: "ZAR" } }
)
```

### **Step 5: Deploy Frontend Changes**
```bash
# After updating frontend files
cd frontend
npm run build

# Deploy via Jenkins or manual
git add . && git commit -m "feat: update pricing display to USD"
git push origin main
```

### **Step 6: Smoke Test Production**
- [ ] Visit pricing page
- [ ] Verify USD display
- [ ] Test checkout (with test mode if possible)
- [ ] Check existing user subscriptions still work
- [ ] Monitor error logs for 1 hour

---

## 🔍 MONITORING & ROLLBACK

### **What to Monitor (First 48 Hours):**
1. **Error Rates:** API errors related to billing/checkout
2. **Conversion Rates:** Compare to pre-change baseline
3. **Support Tickets:** Currency confusion, payment failures
4. **Paystack Dashboard:** Failed transactions, currency mismatches

### **Rollback Plan (If Issues Arise):**
```bash
# 1. Revert backend code
git revert HEAD~2  # Reverts pricing changes
git push origin main

# 2. Restore MongoDB backup
docker cp backup-20251019 serelo-mongo:/data/restore
docker exec serelo-mongo mongorestore /data/restore

# 3. Re-deploy previous version
# Trigger Jenkins build or manual docker restart

# 4. Notify customers of temporary pricing page issue
```

**Rollback Triggers:**
- Payment success rate drops >20%
- Checkout errors exceed 10% of attempts
- Paystack rejects USD transactions
- Critical bug in quota enforcement

---

## 📈 SUCCESS METRICS

### **Week 1 KPIs:**
- [ ] 0 payment processing errors
- [ ] Conversion rate ≥ baseline (pre-change)
- [ ] <5 support tickets related to pricing
- [ ] All new signups on USD plans

### **Month 1 KPIs:**
- [ ] 90% of new customers on USD pricing
- [ ] Grandfathered ZAR users retained
- [ ] Revenue in USD ≥ previous ZAR equivalent
- [ ] Churn rate ≤ 5%

### **Month 3 KPIs:**
- [ ] All new customers on USD
- [ ] Begin ZAR sunset communications
- [ ] 50%+ of grandfathered users migrated
- [ ] Business tier has ≥5 customers

---

## 🛠️ FEATURE GAPS TO ADDRESS (Phase 2-3)

As noted in `PRICING_RESEARCH_ANALYSIS.md`, these features are needed for competitive parity:

### **Phase 2 (Weeks 3-4):**
1. **Basic SEO Features (Starter Tier)**
   - Hashtag optimization suggestions
   - Character count warnings
   - Best posting time recommendations
   - Engagement prediction scoring

2. **Multi-User Support (Pro Tier)**
   - User invitation system
   - Role-based permissions (Admin/Editor/Viewer)
   - Team activity dashboard
   - Shared brand voices across team

3. **API Access (Pro/Business Tier)**
   - RESTful API endpoints for content generation
   - API key management UI
   - Rate limiting by tier
   - API documentation (Swagger/OpenAPI)

### **Phase 3 (Month 2):**
1. **SSO/SAML Authentication (Business Tier)**
   - OAuth2/OpenID Connect integration
   - SAML 2.0 support
   - Azure AD, Okta, Google Workspace connectors

2. **Advanced Approval Workflows (Business Tier)**
   - Content review process
   - Approval routing
   - Commenting system
   - Version history

3. **Dedicated Support Process**
   - Priority support ticketing system
   - Dedicated CSM assignment for Business tier
   - Onboarding process documentation
   - SLA definition (4hr for Business, 24hr for Pro)

---

## 📞 SUPPORT & DOCUMENTATION

### **Customer Communication Plan:**

#### **Email 1: Announcement (Send Now)**
Subject: Introducing USD Pricing - Save 40% vs Competitors!

- Announce new USD pricing
- Highlight Business tier launch
- Explain grandfathering for existing customers
- FAQ section
- Link to updated pricing page

#### **Email 2: Reminder (Month 5)**
Subject: Your ZAR pricing expires in 30 days

- Remind grandfathered users
- Show USD equivalent (likely cheaper!)
- Offer migration bonus (e.g., 1 month free)
- Easy one-click migration link

#### **In-App Notifications:**
- Banner for grandfathered users: "You're on legacy ZAR pricing. Switch to USD and save!"
- Pricing page badge: "New USD pricing - 40% cheaper than competitors"
- Checkout flow: Clear currency display

### **FAQ Additions:**

**Q: Why did you switch from ZAR to USD?**
A: To better serve our global customer base and offer more competitive pricing. Our new USD pricing is 40% cheaper than major competitors.

**Q: What happens to my existing ZAR subscription?**
A: You're grandfathered at your current rate through [DATE]. After that, you'll automatically migrate to USD pricing (which is likely cheaper!).

**Q: Can I still pay in ZAR?**
A: Currently, we're focusing on USD. However, Paystack handles currency conversion, so your local payment method will work.

**Q: Is the new Business tier available now?**
A: Yes! The Business tier ($125/mo, 500 posts) is live. Contact us for onboarding.

---

## ✅ NEXT STEPS

1. **Immediate (Today):**
   - [x] Update backend code (DONE)
   - [x] Update seed data (DONE)
   - [x] Create this implementation doc (DONE)
   - [ ] Create USD plans in Paystack
   - [ ] Update plan codes in code
   - [ ] Deploy backend to production

2. **This Week:**
   - [ ] Update frontend pricing display
   - [ ] Test end-to-end checkout flow
   - [ ] Run database migration script
   - [ ] Deploy frontend to production
   - [ ] Send announcement email to users

3. **Next Week:**
   - [ ] Monitor metrics daily
   - [ ] Address any support tickets
   - [ ] Gather user feedback
   - [ ] Plan Phase 2 features (SEO, multi-user, API)

4. **Month 1:**
   - [ ] Review KPIs
   - [ ] Start Phase 2 development
   - [ ] Optimize conversion funnel
   - [ ] Acquire first Business tier customers

---

## 📚 RELATED DOCUMENTS

- **Pricing Research:** `docs/PRICING_RESEARCH_ANALYSIS.md` (Full competitor analysis, 11 sources)
- **Original Pricing:** See git history for ZAR pricing (R0/R450/R1200)
- **Paystack Docs:** https://paystack.com/docs/payments/multi-currency/
- **Current Code:** All changes committed to `main` branch

---

**Summary:** Backend code is updated and ready. Next critical step is creating USD plans in Paystack dashboard and updating plan codes. Then deploy, test, and monitor.
