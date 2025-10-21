# Implementation Plan: Currency Localization

**Gap ID:** GAP-I03
**Priority:** MEDIUM (i18n)
**Category:** Internationalization - Currency
**Estimated Effort:** 1 week
**Dependencies:** Plan 16 (i18n Framework)

---

## Overview

**Problem:** Pricing displayed in ZAR only; no multi-currency support:
- Users outside South Africa see unfamiliar currency
- No automatic currency detection
- Poor conversion to local currency
- Affects conversion rates and user trust

**Risk Level:** MEDIUM
- **Business:** Reduced conversions in international markets
- **UX:** Confusing pricing for non-SA users
- **Competition:** Competitors offer multi-currency

**Current State:**
```typescript
// ❌ Hardcoded ZAR
<span>R99/month</span>
```

**Desired State:**
```typescript
// ✅ Localized currency
<span>$12.99/month</span>  // US user
<span>€11.99/month</span>  // EU user
<span>R99/month</span>     // SA user
```

---

## Supported Currencies

| Currency | Code | Symbol | Countries | Paystack Support |
|----------|------|--------|-----------|------------------|
| South African Rand | ZAR | R | South Africa | ✅ Yes |
| US Dollar | USD | $ | USA, International | ✅ Yes |
| Euro | EUR | € | EU countries | ✅ Yes |
| British Pound | GBP | £ | UK | ✅ Yes |
| Nigerian Naira | NGN | ₦ | Nigeria | ✅ Yes |

---

## Implementation Plan

### Phase 1: Backend Currency Service (2 days)

**Step 1.1: Install Exchange Rate Library**

```powershell
cd backend
pip install forex-python
```

**Step 1.2: Create Currency Service**

Create: `backend/app/services/currency_service.py`

```python
"""
Currency conversion and localization service.
"""
from datetime import datetime, timedelta
from typing import Dict, Optional
from decimal import Decimal
from motor.motor_asyncio import AsyncIOMotorClient
import requests
import logging

logger = logging.getLogger(__name__)


class CurrencyService:
    """
    Handle currency conversion and caching.
    """

    # Base currency (all prices stored in ZAR)
    BASE_CURRENCY = 'ZAR'

    # Supported currencies
    SUPPORTED_CURRENCIES = ['ZAR', 'USD', 'EUR', 'GBP', 'NGN']

    # Currency symbols
    CURRENCY_SYMBOLS = {
        'ZAR': 'R',
        'USD': '$',
        'EUR': '€',
        'GBP': '£',
        'NGN': '₦'
    }

    # Free exchange rate API (no auth required)
    EXCHANGE_API = 'https://api.exchangerate-api.com/v4/latest/{base}'

    def __init__(self, db: AsyncIOMotorClient):
        self.db = db
        self.rates_collection = db.exchange_rates

    async def get_exchange_rate(
        self,
        from_currency: str,
        to_currency: str
    ) -> Decimal:
        """
        Get exchange rate from cache or API.

        Caches rates for 1 hour.
        """
        if from_currency == to_currency:
            return Decimal('1')

        # Check cache
        cache_key = f"{from_currency}_{to_currency}"
        cached = await self.rates_collection.find_one({
            'key': cache_key,
            'expires_at': {'$gt': datetime.utcnow()}
        })

        if cached:
            return Decimal(str(cached['rate']))

        # Fetch from API
        try:
            response = requests.get(
                self.EXCHANGE_API.format(base=from_currency),
                timeout=5
            )
            response.raise_for_status()
            data = response.json()

            rate = Decimal(str(data['rates'][to_currency]))

            # Cache for 1 hour
            await self.rates_collection.update_one(
                {'key': cache_key},
                {
                    '$set': {
                        'rate': float(rate),
                        'expires_at': datetime.utcnow() + timedelta(hours=1),
                        'updated_at': datetime.utcnow()
                    }
                },
                upsert=True
            )

            return rate

        except Exception as e:
            logger.error(f"Failed to fetch exchange rate: {e}")
            # Fallback to cached rate (even if expired)
            if cached:
                return Decimal(str(cached['rate']))
            raise

    async def convert_price(
        self,
        amount: Decimal,
        from_currency: str,
        to_currency: str
    ) -> Decimal:
        """
        Convert price from one currency to another.

        Args:
            amount: Price in from_currency
            from_currency: Source currency code
            to_currency: Target currency code

        Returns:
            Converted price
        """
        rate = await self.get_exchange_rate(from_currency, to_currency)
        converted = amount * rate

        # Round to 2 decimal places
        return converted.quantize(Decimal('0.01'))

    async def get_pricing_for_currency(
        self,
        currency: str
    ) -> Dict[str, Decimal]:
        """
        Get all pricing tiers in specified currency.

        Returns:
            {
                'free': Decimal('0'),
                'pro': Decimal('99.00'),
                'business': Decimal('299.00')
            }
        """
        # Base prices in ZAR
        base_prices = {
            'free': Decimal('0'),
            'pro': Decimal('99'),
            'business': Decimal('299')
        }

        # Convert to target currency
        converted = {}
        for tier, price in base_prices.items():
            converted[tier] = await self.convert_price(
                price,
                self.BASE_CURRENCY,
                currency
            )

        return converted

    def format_price(
        self,
        amount: Decimal,
        currency: str,
        locale: str = 'en'
    ) -> str:
        """
        Format price with currency symbol.

        Args:
            amount: Price amount
            currency: Currency code
            locale: Locale for formatting

        Returns:
            Formatted price string (e.g., "$12.99", "R99,00")
        """
        symbol = self.CURRENCY_SYMBOLS.get(currency, currency)

        # Format based on locale
        if locale.startswith('en'):
            # US/UK: $12.99
            return f"{symbol}{amount:,.2f}"
        elif locale.startswith('de') or locale.startswith('fr'):
            # EU: 12,99 €
            formatted = f"{amount:,.2f}".replace(',', ' ').replace('.', ',')
            return f"{formatted} {symbol}"
        else:
            # Default
            return f"{symbol}{amount:,.2f}"

    async def detect_currency_from_country(
        self,
        country_code: str
    ) -> str:
        """
        Detect currency from country code.

        Args:
            country_code: ISO 3166-1 alpha-2 code (e.g., 'US', 'ZA')

        Returns:
            Currency code
        """
        country_to_currency = {
            'ZA': 'ZAR',  # South Africa
            'US': 'USD',  # United States
            'GB': 'GBP',  # United Kingdom
            'NG': 'NGN',  # Nigeria
            # EU countries
            'DE': 'EUR', 'FR': 'EUR', 'IT': 'EUR', 'ES': 'EUR',
            'NL': 'EUR', 'BE': 'EUR', 'AT': 'EUR', 'PT': 'EUR',
            'IE': 'EUR', 'FI': 'EUR', 'GR': 'EUR'
        }

        return country_to_currency.get(country_code.upper(), 'USD')


# Singleton
currency_service: Optional[CurrencyService] = None

def get_currency_service() -> CurrencyService:
    """Get currency service instance."""
    global currency_service
    if currency_service is None:
        from app.core.database import db
        currency_service = CurrencyService(db)
    return currency_service
```

**Step 1.3: Create Currency API Endpoints**

Create: `backend/app/api/v1/currency/currency.py`

```python
"""
Currency API endpoints.
"""
from fastapi import APIRouter, Query
from typing import Optional
from app.services.currency_service import get_currency_service

router = APIRouter(prefix="/currency", tags=["currency"])


@router.get("/rates")
async def get_exchange_rates(
    base: str = Query('ZAR', description="Base currency")
):
    """
    Get current exchange rates.
    """
    service = get_currency_service()

    rates = {}
    for currency in service.SUPPORTED_CURRENCIES:
        if currency != base:
            rate = await service.get_exchange_rate(base, currency)
            rates[currency] = float(rate)

    return {
        "base": base,
        "rates": rates
    }


@router.get("/pricing")
async def get_pricing(
    currency: str = Query('ZAR', description="Target currency")
):
    """
    Get pricing in specified currency.
    """
    service = get_currency_service()

    if currency not in service.SUPPORTED_CURRENCIES:
        return {"error": f"Unsupported currency: {currency}"}

    pricing = await service.get_pricing_for_currency(currency)

    return {
        "currency": currency,
        "pricing": {
            tier: float(price)
            for tier, price in pricing.items()
        }
    }


@router.get("/detect")
async def detect_currency(
    country: str = Query(..., description="Country code (e.g., 'US', 'ZA')")
):
    """
    Detect currency from country code.
    """
    service = get_currency_service()
    currency = await service.detect_currency_from_country(country)

    return {
        "country": country,
        "currency": currency
    }
```

---

### Phase 2: Frontend Currency Context (2 days)

**Step 2.1: Create Currency Context**

Create: `frontend/src/contexts/CurrencyContext.tsx`

```typescript
/**
 * Currency context for managing user's preferred currency.
 */
import React, { createContext, useContext, useState, useEffect } from 'react';
import { api } from '@/lib/api';

interface CurrencyContextType {
  currency: string;
  setCurrency: (currency: string) => void;
  formatPrice: (amount: number) => string;
  convertedPricing: {
    free: number;
    pro: number;
    business: number;
  };
}

const CurrencyContext = createContext<CurrencyContextType | undefined>(undefined);

export function CurrencyProvider({ children }: { children: React.ReactNode }) {
  const [currency, setCurrency] = useState<string>('ZAR');
  const [pricing, setPricing] = useState({
    free: 0,
    pro: 99,
    business: 299
  });

  // Detect currency on mount
  useEffect(() => {
    detectCurrency();
  }, []);

  // Fetch pricing when currency changes
  useEffect(() => {
    fetchPricing();
  }, [currency]);

  const detectCurrency = async () => {
    try {
      // Try to get country from IP
      const ipResponse = await fetch('https://ipapi.co/json/');
      const ipData = await ipResponse.json();
      const countryCode = ipData.country_code;

      // Detect currency from country
      const response = await api.get(`/currency/detect?country=${countryCode}`);
      const detectedCurrency = response.data.currency;

      // Check if user has saved preference
      const savedCurrency = localStorage.getItem('preferred_currency');
      setCurrency(savedCurrency || detectedCurrency);
    } catch (error) {
      console.error('Currency detection failed:', error);
      setCurrency('USD'); // Default to USD
    }
  };

  const fetchPricing = async () => {
    try {
      const response = await api.get(`/currency/pricing?currency=${currency}`);
      setPricing(response.data.pricing);
    } catch (error) {
      console.error('Failed to fetch pricing:', error);
    }
  };

  const formatPrice = (amount: number): string => {
    const currencySymbols: Record<string, string> = {
      ZAR: 'R',
      USD: '$',
      EUR: '€',
      GBP: '£',
      NGN: '₦'
    };

    const symbol = currencySymbols[currency] || currency;

    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: currency,
      currencyDisplay: 'symbol'
    }).format(amount).replace(currency, symbol);
  };

  const handleSetCurrency = (newCurrency: string) => {
    setCurrency(newCurrency);
    localStorage.setItem('preferred_currency', newCurrency);
  };

  return (
    <CurrencyContext.Provider
      value={{
        currency,
        setCurrency: handleSetCurrency,
        formatPrice,
        convertedPricing: pricing
      }}
    >
      {children}
    </CurrencyContext.Provider>
  );
}

export function useCurrency() {
  const context = useContext(CurrencyContext);
  if (!context) {
    throw new Error('useCurrency must be used within CurrencyProvider');
  }
  return context;
}
```

**Step 2.2: Currency Selector Component**

Create: `frontend/src/components/common/CurrencySelector.tsx`

```typescript
/**
 * Currency selector dropdown.
 */
import React from 'react';
import { useCurrency } from '@/contexts/CurrencyContext';

const CURRENCIES = [
  { code: 'ZAR', name: 'South African Rand', flag: '🇿🇦' },
  { code: 'USD', name: 'US Dollar', flag: '🇺🇸' },
  { code: 'EUR', name: 'Euro', flag: '🇪🇺' },
  { code: 'GBP', name: 'British Pound', flag: '🇬🇧' },
  { code: 'NGN', name: 'Nigerian Naira', flag: '🇳🇬' }
];

export function CurrencySelector() {
  const { currency, setCurrency } = useCurrency();

  return (
    <select
      value={currency}
      onChange={(e) => setCurrency(e.target.value)}
      className="currency-selector"
    >
      {CURRENCIES.map((curr) => (
        <option key={curr.code} value={curr.code}>
          {curr.flag} {curr.code} - {curr.name}
        </option>
      ))}
    </select>
  );
}
```

---

### Phase 3: Update Pricing Pages (1 day)

**Step 3.1: Update Pricing Page**

Update: `frontend/src/pages/Pricing/PricingPage.tsx`

```typescript
import { useCurrency } from '@/contexts/CurrencyContext';
import { CurrencySelector } from '@/components/common/CurrencySelector';

export function PricingPage() {
  const { formatPrice, convertedPricing } = useCurrency();

  return (
    <div className="pricing-page">
      <h1>Simple, Transparent Pricing</h1>

      {/* Currency selector */}
      <div className="currency-selector-container">
        <label>View prices in:</label>
        <CurrencySelector />
      </div>

      {/* Pricing tiers */}
      <div className="pricing-tiers">
        {/* Free Plan */}
        <div className="pricing-card">
          <h3>Free</h3>
          <div className="price">
            {formatPrice(convertedPricing.free)}
            <span className="period">/month</span>
          </div>
          <ul>
            <li>50 posts per month</li>
            <li>3 social accounts</li>
            <li>Basic analytics</li>
          </ul>
          <button>Get Started</button>
        </div>

        {/* Pro Plan */}
        <div className="pricing-card featured">
          <h3>Pro</h3>
          <div className="price">
            {formatPrice(convertedPricing.pro)}
            <span className="period">/month</span>
          </div>
          <ul>
            <li>500 posts per month</li>
            <li>10 social accounts</li>
            <li>Advanced analytics</li>
            <li>Priority support</li>
          </ul>
          <button>Start Free Trial</button>
        </div>

        {/* Business Plan */}
        <div className="pricing-card">
          <h3>Business</h3>
          <div className="price">
            {formatPrice(convertedPricing.business)}
            <span className="period">/month</span>
          </div>
          <ul>
            <li>2000 posts per month</li>
            <li>Unlimited accounts</li>
            <li>Team collaboration</li>
            <li>Dedicated support</li>
          </ul>
          <button>Contact Sales</button>
        </div>
      </div>

      {/* Exchange rate disclaimer */}
      <p className="exchange-disclaimer">
        * Prices shown in your local currency for reference.
        You will be billed in ZAR. Exchange rates updated daily.
      </p>
    </div>
  );
}
```

---

### Phase 4: Payment Integration (1 day)

**Step 4.1: Update Paystack Integration**

Update: `backend/app/services/payment/paystack_service.py`

```python
from app.services.currency_service import get_currency_service

class PaystackService:
    async def create_payment_intent(
        self,
        user_id: str,
        plan: str,
        user_currency: str = 'ZAR'
    ):
        """
        Create payment with currency conversion.
        """
        # Get base price in ZAR
        base_prices = {
            'pro': Decimal('99'),
            'business': Decimal('299')
        }
        base_price = base_prices[plan]

        # Convert to user's currency if needed
        currency_service = get_currency_service()
        if user_currency != 'ZAR':
            converted_price = await currency_service.convert_price(
                base_price,
                'ZAR',
                user_currency
            )
        else:
            converted_price = base_price

        # Create Paystack transaction
        amount_in_kobo = int(converted_price * 100)

        response = requests.post(
            'https://api.paystack.co/transaction/initialize',
            headers={'Authorization': f'Bearer {self.secret_key}'},
            json={
                'email': user_email,
                'amount': amount_in_kobo,
                'currency': user_currency,
                'metadata': {
                    'user_id': user_id,
                    'plan': plan,
                    'base_price_zar': float(base_price)
                }
            }
        )

        return response.json()
```

---

## Testing

```powershell
# Test currency detection
curl http://localhost:8000/api/v1/currency/detect?country=US
# Expected: {"country": "US", "currency": "USD"}

# Test pricing conversion
curl http://localhost:8000/api/v1/currency/pricing?currency=USD
# Expected: {"currency": "USD", "pricing": {"free": 0, "pro": 12.99, "business": 38.99}}

# Test exchange rates
curl http://localhost:8000/api/v1/currency/rates?base=ZAR
# Expected: {"base": "ZAR", "rates": {"USD": 0.054, "EUR": 0.049, ...}}
```

---

## Verification Checklist

- [ ] Currency service implemented
- [ ] Exchange rates cached (1 hour)
- [ ] Currency detection from country code working
- [ ] Frontend currency context created
- [ ] Currency selector component added to pricing page
- [ ] Pricing displays correctly in all currencies
- [ ] Paystack integration supports multi-currency
- [ ] User preference saved to localStorage
- [ ] Exchange rate disclaimer shown

---

## Success Criteria

1. ✅ 5 currencies supported (ZAR, USD, EUR, GBP, NGN)
2. ✅ Automatic currency detection based on location
3. ✅ Manual currency selection available
4. ✅ Real-time exchange rates (cached 1 hour)
5. ✅ Pricing page shows converted prices
6. ✅ Payment processor handles multi-currency
7. ✅ User preference persisted

**Estimated Total Time:** 1 week (1 full-stack engineer)

---

**Status:** 🔴 Not Started
