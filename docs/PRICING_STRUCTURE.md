# Serelo Pricing Structure

## Overview
Multi-currency pricing with localized rates. Prices are **NOT** simple conversions - they're market-specific.

## Pricing Philosophy
1. **Market-specific pricing**: Different currencies have different price points based on purchasing power and market conditions
2. **Rounded numbers**: Prices should be psychologically appealing (e.g., $19, $49, $99, not $19.23, $49.67)
3. **Currency parity**: Not all currencies have 1:1 conversion - adjust for local markets

## Supported Currencies

### USD (United States Dollar) - Primary Currency
**Target Market**: USA, international default

| Plan | Monthly Price | Annual Price | Post Limit | Users |
|------|---------------|--------------|------------|-------|
| Free | $0 | $0 | 10 | 1 |
| Starter | $19 | $190 (save $38) | 50 | 1 |
| Pro | $49 | $490 (save $98) | 150 | 1 |
| Business | $99 | $990 (save $198) | 500 | 5 |
| Enterprise | $199 | $1,990 (save $398) | Unlimited | Unlimited |

### ZAR (South African Rand)
**Target Market**: South Africa
**Exchange Rate Reference**: ~R18-19 per $1 USD (as of 2025)
**Pricing Strategy**: Slightly favorable to local market

| Plan | Monthly Price | Annual Price | Post Limit | Users |
|------|---------------|--------------|------------|-------|
| Free | R0 | R0 | 10 | 1 |
| Starter | R399 | R3,990 (save R798) | 50 | 1 |
| Pro | R999 | R9,990 (save R1,998) | 150 | 1 |
| Business | R1,999 | R19,990 (save R3,998) | 500 | 5 |
| Enterprise | R3,999 | R39,990 (save R7,998) | Unlimited | Unlimited |

### EUR (Euro) - Future
**Target Market**: European Union

| Plan | Monthly Price | Annual Price | Post Limit | Users |
|------|---------------|--------------|------------|-------|
| Free | €0 | €0 | 10 | 1 |
| Starter | €17 | €170 (save €34) | 50 | 1 |
| Pro | €44 | €440 (save €88) | 150 | 1 |
| Business | €89 | €890 (save €178) | 500 | 5 |
| Enterprise | €179 | €1,790 (save €358) | Unlimited | Unlimited |

### GBP (British Pound) - Future
**Target Market**: United Kingdom

| Plan | Monthly Price | Annual Price | Post Limit | Users |
|------|---------------|--------------|------------|-------|
| Free | £0 | £0 | 10 | 1 |
| Starter | £15 | £150 (save £30) | 50 | 1 |
| Pro | £39 | £390 (save £78) | 150 | 1 |
| Business | £79 | £790 (save £158) | 500 | 5 |
| Enterprise | £159 | £1,590 (save £318) | Unlimited | Unlimited |

## Implementation Notes

### Database Schema
Each plan should have multiple price records, one per currency:

```sql
CREATE TABLE subscription_plans (
    id UUID PRIMARY KEY,
    plan_type VARCHAR(50) NOT NULL, -- 'free', 'starter', 'pro', 'business', 'enterprise'
    name VARCHAR(100) NOT NULL,
    post_limit INTEGER NOT NULL, -- -1 for unlimited
    max_users INTEGER NOT NULL, -- -1 for unlimited
    features JSONB NOT NULL,
    is_popular BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE plan_prices (
    id UUID PRIMARY KEY,
    plan_id UUID REFERENCES subscription_plans(id),
    currency VARCHAR(3) NOT NULL, -- 'USD', 'ZAR', 'EUR', 'GBP'
    monthly_price DECIMAL(10,2) NOT NULL,
    annual_price DECIMAL(10,2), -- NULL if not offered
    interval VARCHAR(20) NOT NULL DEFAULT 'month', -- 'month' or 'year'
    stripe_price_id VARCHAR(255), -- For Stripe integration
    paystack_price_id VARCHAR(255), -- For Paystack (ZAR)
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(plan_id, currency, interval)
);
```

### Currency Detection Strategy
1. **User Profile**: If user has currency preference saved, use that
2. **IP Geolocation**: Detect country from IP, map to currency
3. **Browser Locale**: Fallback to browser's locale settings
4. **Default**: USD as final fallback

### Frontend Display
```typescript
interface PlanPrice {
  plan_type: string;
  name: string;
  currency: string;
  monthly_price: string;
  annual_price?: string;
  post_limit: number;
  max_users: number;
  features: string[];
  is_popular: boolean;
}
```

### Payment Gateway Mapping
- **USD, EUR, GBP**: Stripe
- **ZAR**: Paystack
- **Multi-currency**: User selects payment method based on their currency

## Migration Steps

1. **Create new pricing tables** (see schema above)
2. **Seed initial pricing data** for USD and ZAR
3. **Update API endpoints** to accept currency parameter
4. **Update frontend** to display currency-specific pricing
5. **Update checkout flow** to route to correct payment gateway
6. **Test** with different currency scenarios

## Paystack Product IDs (ZAR)
These need to be created in Paystack dashboard:

```
Free: (no payment required)
Starter Monthly: PLN_[generated_by_paystack]
Starter Annual: PLN_[generated_by_paystack]
Pro Monthly: PLN_[generated_by_paystack]
Pro Annual: PLN_[generated_by_paystack]
Business Monthly: PLN_[generated_by_paystack]
Business Annual: PLN_[generated_by_paystack]
Enterprise: (contact sales)
```

## Stripe Price IDs (USD)
These need to be created in Stripe dashboard:

```
Free: (no payment required)
Starter Monthly: price_[generated_by_stripe]
Starter Annual: price_[generated_by_stripe]
Pro Monthly: price_[generated_by_stripe]
Pro Annual: price_[generated_by_stripe]
Business Monthly: price_[generated_by_stripe]
Business Annual: price_[generated_by_stripe]
Enterprise: (contact sales)
```

## Validation Rules
1. Prices must be positive numbers
2. Annual prices should offer 15-20% discount
3. Currency codes must be ISO 4217 standard (3 letters)
4. Post limits: -1 for unlimited, positive integers otherwise
5. User limits: -1 for unlimited, positive integers otherwise

## Display Formatting
```typescript
const formatPrice = (amount: string, currency: string): string => {
  const num = parseFloat(amount);

  switch(currency) {
    case 'USD':
      return `$${num.toFixed(2)}`;
    case 'ZAR':
      return `R ${num.toFixed(2)}`;
    case 'EUR':
      return `€${num.toFixed(2)}`;
    case 'GBP':
      return `£${num.toFixed(2)}`;
    default:
      return `${currency} ${num.toFixed(2)}`;
  }
};
```

## Next Steps
1. **Decision**: Do we implement multi-currency now or later?
2. **If now**: Create database migration and seed scripts
3. **If later**: Fix current USD prices to be proper amounts (not converted ZAR)
4. **Either way**: Update frontend to handle currency properly
