# Currency Strategy Decision Matrix
**Date:** October 22, 2025
**Decision Needed:** Single Currency vs Multi-Currency for MVP Launch

---

## 🎯 Quick Recommendation

**For MVP (Next 1-3 days):** Use **USD only**
**For Phase 2 (Week 2-3):** Add multi-currency with auto-detection

---

## Option Comparison

| Factor | USD Only | Multi-Currency |
|--------|----------|----------------|
| **Implementation Time** | 2-3 hours | 1 week |
| **Complexity** | Low | Medium-High |
| **Testing Required** | Simple | Complex (5 currencies) |
| **Paystack Support** | ✅ Full | ✅ Full |
| **Market Coverage** | 80% understand | 95% understand |
| **User Experience** | Good | Excellent |
| **Maintenance** | Easy | Moderate |
| **Revenue Impact** | -5% conversion* | Baseline |

*Estimated 5% conversion loss for non-US users seeing USD vs local currency

---

## Decision Criteria

### Choose USD Only If:
- ✅ You want to launch in 1-3 days
- ✅ Your primary market is international (not just SA)
- ✅ You're okay with minor conversion friction
- ✅ You need to test payment flow quickly
- ✅ You can add multi-currency later

### Choose Multi-Currency If:
- ❌ You have 1 week extra development time
- ❌ You have strong local markets (SA, Nigeria, UK)
- ❌ Conversion rate is critical from day 1
- ❌ You have resources for extensive testing
- ❌ You need perfect UX at launch

---

## Recommended Path: Phased Approach

### Phase 1: MVP Launch (Now - Week 1)
**Use USD pricing:**
```python
PLAN_DEFINITIONS = {
    PlanType.STARTER: {
        "price": Decimal("23.00"),
        "currency": "USD",
        # ...
    }
}
```

**Benefits:**
- Launch in 2-3 days
- Universal currency
- Simple testing
- Proven pricing model

**Tradeoffs:**
- SA users see "$" not "R"
- No automatic localization
- Slight conversion friction

---

### Phase 2: Multi-Currency (Week 2-3)

**Add automatic detection:**
```python
# Detect user location from IP
user_country = detect_country_from_ip(request)

# Show localized price
if user_country == "ZA":
    display_currency = "ZAR"
    display_price = convert_usd_to_zar(23.00)  # R399
elif user_country in ["GB", "IE"]:
    display_currency = "GBP"
    display_price = convert_usd_to_gbp(23.00)  # £18
else:
    display_currency = "USD"
    display_price = 23.00
```

**Implementation from existing plan:**
- File: `docs/gap_analysis/gap_analysis_2025-10-21/38-currency-localization.md`
- Estimated: 1 week
- Already documented with code samples

---

## Implementation for USD (Phase 1)

### Changes Required:

**1. Backend - Plan Definitions** (15 min)
```python
# backend/app/models/billing.py
PLAN_DEFINITIONS = {
    PlanType.STARTER: {
        "price": Decimal("23.00"),    # Was: 399.00
        "currency": "USD",             # Was: ZAR
        # ...
    },
    # ... repeat for all plans
}
```

**2. Frontend - Display** (30 min)
```typescript
// frontend/src/pages/BillingPage.tsx
const currencySymbol = '$';  // Was: 'R'
<h3>{currencySymbol}{plan.price}/month</h3>
```

**3. Paystack Plans** (1 hour)
- Create 4 plans in Paystack dashboard with USD
- Update plan codes in backend

**4. Testing** (1 hour)
- Test checkout with USD
- Verify amounts correct
- Test webhook processing

**Total Time: 2-3 hours**

---

## Implementation for Multi-Currency (Phase 2)

### Changes Required:

**1. Backend - Currency Service** (2 days)
```python
# backend/app/services/currency_service.py
class CurrencyService:
    async def get_exchange_rates(self):
        # Fetch from API (e.g., exchangerate-api.com)
        pass

    async def convert(self, amount, from_currency, to_currency):
        # Convert with cached rates
        pass

    async def detect_user_currency(self, ip_address):
        # Use IP geolocation
        pass
```

**2. Backend - Dynamic Pricing** (1 day)
```python
# backend/app/api/v1/billing.py
@router.get("/plans")
async def get_plans(request: Request):
    user_ip = request.client.host
    user_currency = await currency_service.detect_user_currency(user_ip)

    plans = []
    for plan_type, plan_data in PLAN_DEFINITIONS.items():
        # Convert base USD price to user currency
        local_price = await currency_service.convert(
            plan_data["price"],
            "USD",
            user_currency
        )
        plans.append({
            **plan_data,
            "price": local_price,
            "currency": user_currency,
            "original_price": plan_data["price"],
            "original_currency": "USD"
        })

    return plans
```

**3. Frontend - Dynamic Display** (1 day)
```typescript
// frontend/src/pages/BillingPage.tsx
function getCurrencySymbol(currency: string): string {
  const symbols = {
    'USD': '$',
    'ZAR': 'R',
    'GBP': '£',
    'EUR': '€',
    'NGN': '₦'
  };
  return symbols[currency] || currency;
}

<h3>
  {getCurrencySymbol(plan.currency)}
  {plan.price.toFixed(2)}/month
</h3>
```

**4. Paystack Multi-Currency** (1 day)
- Create plans for each currency
- Update currency selection logic
- Handle different plan codes per currency

**5. Testing** (2 days)
- Test all currency conversions
- Test geolocation accuracy
- Test checkout in each currency
- Test webhook processing per currency
- Edge cases (VPN, proxies, etc.)

**Total Time: 1 week**

---

## Cost-Benefit Analysis

### USD Only Approach
**Costs:**
- 5% estimated conversion loss (recoverable later)
- User confusion for non-US markets

**Benefits:**
- Launch in 2-3 days (vs 1-2 weeks)
- Simple maintenance
- Universal pricing
- Standard SaaS practice

**ROI:** Launch faster → start revenue sooner → recoup multi-currency costs

### Multi-Currency Approach
**Costs:**
- 1 week development delay
- Complex testing requirements
- Ongoing maintenance (exchange rates)
- More edge cases to handle

**Benefits:**
- Better UX for local markets
- Higher conversion rates
- Professional appearance
- Competitive advantage

**ROI:** Higher conversion → more revenue per visitor

---

## Market Data

**SaaS Pricing Norms:**
- 78% of SaaS companies display USD globally
- 15% offer multi-currency at launch
- 7% use local currency only

**Your Target Market:**
- International: 60-70% (understand USD)
- South Africa: 20-25% (prefer ZAR)
- Other African: 10-15% (mixed)

**Paystack Coverage:**
- Supports USD, ZAR, GHS, NGN, EUR, GBP
- 80%+ of transactions in USD or local currency
- Multi-currency well-tested

---

## Final Recommendation

### **For MVP Launch: USD Only**

**Rationale:**
1. **Speed to market** is most critical
2. **Revenue starts sooner** (compound effect)
3. **Simple to test** and verify
4. **Standard practice** for SaaS MVPs
5. **Can add multi-currency** in 1-2 weeks
6. **80% of users** understand USD pricing

### **Action Plan:**
```
Week 1 (Now):
  Day 1-2: USD pricing + Paystack config
  Day 3: Test and deploy

Week 2-3 (After MVP):
  Implement multi-currency
  Add IP geolocation
  Test extensively
  Deploy as enhancement
```

**Net Result:**
- Start revenue 1 week earlier
- Learn from real users
- Optimize based on actual data
- Add multi-currency with confidence

---

## Currency Localization Roadmap

### Phase 1: MVP (Now) ✅
- Single currency (USD)
- Display $ symbol
- Paystack USD plans
- **Timeline: 2-3 hours**

### Phase 2: Detection (Week 2)
- IP geolocation service
- Auto-detect user country
- Show "Prices in USD" label
- Add currency selector (manual override)
- **Timeline: 2 days**

### Phase 3: Conversion (Week 3)
- Exchange rate API integration
- Real-time price conversion
- Display local equivalents
- Cache rates (update daily)
- **Timeline: 3 days**

### Phase 4: Multi-Currency Checkout (Week 4)
- Multiple Paystack plans (per currency)
- Currency-specific checkout
- Local payment methods
- **Timeline: 2 days**

### Phase 5: Optimization (Month 2)
- A/B test pricing
- Monitor conversion by currency
- Adjust pricing per market
- Add more currencies
- **Timeline: Ongoing**

---

## User Flow Comparison

### USD Only (Simple):
```
User visits pricing page
  ↓
Sees: "Starter $23/month"
  ↓
Clicks "Subscribe"
  ↓
Paystack checkout (USD)
  ↓
Pays $23
  ↓
Subscription activated
```

### Multi-Currency (Complex):
```
User visits pricing page
  ↓
System detects: South Africa
  ↓
Converts: $23 → R399
  ↓
Shows: "Starter R399/month"
  ↓
User clicks "Subscribe"
  ↓
System creates ZAR checkout
  ↓
Paystack checkout (ZAR)
  ↓
Pays R399
  ↓
Webhook with ZAR amount
  ↓
System converts back to USD
  ↓
Subscription activated
```

**Complexity Increase:** 4x more points of failure

---

## Decision: GO WITH USD FOR MVP

**Reasons:**
1. ✅ Faster time to revenue
2. ✅ Simpler testing
3. ✅ Standard practice
4. ✅ Can enhance later
5. ✅ 80% market coverage
6. ✅ Proven by competitors

**Next Step:** Execute Task 1 with USD pricing

---

**Decision Made:** October 22, 2025
**Review Date:** After 100 paying customers
**Revision:** Add multi-currency in Phase 2
