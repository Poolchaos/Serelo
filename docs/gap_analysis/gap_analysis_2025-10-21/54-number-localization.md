# Implementation Plan 54: Number & Measurement Localization

**Target Gap:** GAP-I07
**Priority:** LOW - Internationalization
**Estimated Effort:** 1 day (Frontend Engineer)
**Owner:** Frontend team

## Overview

Format numbers, dates, currencies, and measurements according to user's locale (1,000.00 vs 1.000,00; 5 miles vs 8 km).

## Objectives

1. Detect user's locale (browser settings)
2. Format numbers with locale-specific separators
3. Format dates with locale conventions
4. Convert currencies (display in user's preferred currency)
5. Support measurement conversions (imperial/metric)

## Current State

**Problems:**
- ❌ Numbers hardcoded with US format (1,000.00)
- ❌ Dates always in US format (MM/DD/YYYY)
- ❌ Currencies always shown in USD
- ❌ Measurements assume imperial (miles, pounds)

**Existing Setup:**
- ✅ `react-i18next` configured
- ⚠️ No number/date formatting utilities
- ⚠️ No currency conversion

## Implementation

### Phase 1: Locale Detection & Storage (2 hours)

**File:** `frontend/src/hooks/useLocale.ts`

```typescript
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';

export interface LocaleSettings {
  language: string; // 'en', 'de', 'fr', 'es', 'pt', 'ar', 'zh'
  region: string; // 'US', 'GB', 'DE', 'FR', 'BR', etc.
  currency: string; // 'USD', 'EUR', 'GBP', 'BRL', 'ZAR'
  measurementSystem: 'metric' | 'imperial';
  dateFormat: 'MM/DD/YYYY' | 'DD/MM/YYYY' | 'YYYY-MM-DD';
  timeFormat: '12h' | '24h';
}

const LOCALE_DEFAULTS: Record<string, Partial<LocaleSettings>> = {
  'en-US': { language: 'en', region: 'US', currency: 'USD', measurementSystem: 'imperial', dateFormat: 'MM/DD/YYYY', timeFormat: '12h' },
  'en-GB': { language: 'en', region: 'GB', currency: 'GBP', measurementSystem: 'metric', dateFormat: 'DD/MM/YYYY', timeFormat: '24h' },
  'de-DE': { language: 'de', region: 'DE', currency: 'EUR', measurementSystem: 'metric', dateFormat: 'DD.MM.YYYY', timeFormat: '24h' },
  'fr-FR': { language: 'fr', region: 'FR', currency: 'EUR', measurementSystem: 'metric', dateFormat: 'DD/MM/YYYY', timeFormat: '24h' },
  'es-ES': { language: 'es', region: 'ES', currency: 'EUR', measurementSystem: 'metric', dateFormat: 'DD/MM/YYYY', timeFormat: '24h' },
  'pt-BR': { language: 'pt', region: 'BR', currency: 'BRL', measurementSystem: 'metric', dateFormat: 'DD/MM/YYYY', timeFormat: '24h' },
  'zh-CN': { language: 'zh', region: 'CN', currency: 'CNY', measurementSystem: 'metric', dateFormat: 'YYYY-MM-DD', timeFormat: '24h' },
};

export function useLocale(): LocaleSettings {
  const { i18n } = useTranslation();
  const [locale, setLocale] = useState<LocaleSettings>(() => {
    const stored = localStorage.getItem('userLocaleSettings');
    if (stored) return JSON.parse(stored);

    // Detect from browser
    const browserLocale = navigator.language; // e.g., 'en-US', 'de-DE'
    const defaults = LOCALE_DEFAULTS[browserLocale] || LOCALE_DEFAULTS['en-US'];

    return {
      language: i18n.language || defaults.language || 'en',
      region: defaults.region || 'US',
      currency: defaults.currency || 'USD',
      measurementSystem: defaults.measurementSystem || 'metric',
      dateFormat: defaults.dateFormat || 'MM/DD/YYYY',
      timeFormat: defaults.timeFormat || '24h',
    };
  });

  useEffect(() => {
    localStorage.setItem('userLocaleSettings', JSON.stringify(locale));
  }, [locale]);

  return locale;
}

export function updateLocale(updates: Partial<LocaleSettings>) {
  const current = JSON.parse(localStorage.getItem('userLocaleSettings') || '{}');
  const updated = { ...current, ...updates };
  localStorage.setItem('userLocaleSettings', JSON.stringify(updated));
  window.location.reload(); // Force reload to apply changes
}
```

### Phase 2: Number Formatting (2 hours)

**File:** `frontend/src/utils/formatNumber.ts`

```typescript
import { LocaleSettings } from '@/hooks/useLocale';

/**
 * Format number according to locale.
 * Examples:
 *   en-US: 1,234.56
 *   de-DE: 1.234,56
 *   fr-FR: 1 234,56
 */
export function formatNumber(
  value: number,
  locale: LocaleSettings,
  options?: Intl.NumberFormatOptions
): string {
  const localeString = `${locale.language}-${locale.region}`;

  return new Intl.NumberFormat(localeString, {
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
    ...options,
  }).format(value);
}

/**
 * Format currency with symbol.
 * Examples:
 *   USD: $1,234.56
 *   EUR: 1.234,56 €
 *   GBP: £1,234.56
 */
export function formatCurrency(
  value: number,
  locale: LocaleSettings,
  currency?: string
): string {
  const localeString = `${locale.language}-${locale.region}`;
  const currencyCode = currency || locale.currency;

  return new Intl.NumberFormat(localeString, {
    style: 'currency',
    currency: currencyCode,
  }).format(value);
}

/**
 * Format percentage.
 * Examples:
 *   en-US: 45.5%
 *   de-DE: 45,5 %
 */
export function formatPercent(value: number, locale: LocaleSettings): string {
  const localeString = `${locale.language}-${locale.region}`;

  return new Intl.NumberFormat(localeString, {
    style: 'percent',
    minimumFractionDigits: 1,
    maximumFractionDigits: 1,
  }).format(value / 100);
}

/**
 * Format compact numbers (1.2K, 1.2M).
 */
export function formatCompactNumber(value: number, locale: LocaleSettings): string {
  const localeString = `${locale.language}-${locale.region}`;

  return new Intl.NumberFormat(localeString, {
    notation: 'compact',
    compactDisplay: 'short',
  }).format(value);
}
```

**Usage:**

```tsx
import { useLocale } from '@/hooks/useLocale';
import { formatNumber, formatCurrency } from '@/utils/formatNumber';

function StatsCard() {
  const locale = useLocale();

  return (
    <div>
      <p>Posts: {formatNumber(1234, locale)}</p>
      <p>Revenue: {formatCurrency(5678.90, locale)}</p>
    </div>
  );
}
```

### Phase 3: Date/Time Formatting (2 hours)

**File:** `frontend/src/utils/formatDate.ts`

```typescript
import { LocaleSettings } from '@/hooks/useLocale';
import { format, formatDistance, formatRelative } from 'date-fns';
import { enUS, de, fr, es, ptBR, zhCN } from 'date-fns/locale';

const DATE_FNS_LOCALES: Record<string, Locale> = {
  en: enUS,
  de: de,
  fr: fr,
  es: es,
  pt: ptBR,
  zh: zhCN,
};

/**
 * Format date according to locale.
 * Examples:
 *   en-US: 01/15/2025
 *   de-DE: 15.01.2025
 *   zh-CN: 2025-01-15
 */
export function formatDate(date: Date | string, locale: LocaleSettings): string {
  const dateObj = typeof date === 'string' ? new Date(date) : date;
  const dateFnsLocale = DATE_FNS_LOCALES[locale.language] || enUS;

  // Map locale.dateFormat to date-fns format string
  const formatMap: Record<string, string> = {
    'MM/DD/YYYY': 'MM/dd/yyyy',
    'DD/MM/YYYY': 'dd/MM/yyyy',
    'DD.MM.YYYY': 'dd.MM.yyyy',
    'YYYY-MM-DD': 'yyyy-MM-dd',
  };

  const formatString = formatMap[locale.dateFormat] || 'MM/dd/yyyy';

  return format(dateObj, formatString, { locale: dateFnsLocale });
}

/**
 * Format time according to locale.
 * Examples:
 *   12h: 2:30 PM
 *   24h: 14:30
 */
export function formatTime(date: Date | string, locale: LocaleSettings): string {
  const dateObj = typeof date === 'string' ? new Date(date) : date;
  const dateFnsLocale = DATE_FNS_LOCALES[locale.language] || enUS;

  const formatString = locale.timeFormat === '12h' ? 'h:mm a' : 'HH:mm';

  return format(dateObj, formatString, { locale: dateFnsLocale });
}

/**
 * Format date and time combined.
 */
export function formatDateTime(date: Date | string, locale: LocaleSettings): string {
  return `${formatDate(date, locale)} ${formatTime(date, locale)}`;
}

/**
 * Relative time (e.g., "2 hours ago").
 */
export function formatRelativeTime(date: Date | string, locale: LocaleSettings): string {
  const dateObj = typeof date === 'string' ? new Date(date) : date;
  const dateFnsLocale = DATE_FNS_LOCALES[locale.language] || enUS;

  return formatDistance(dateObj, new Date(), {
    addSuffix: true,
    locale: dateFnsLocale,
  });
}
```

**Usage:**

```tsx
import { formatDate, formatRelativeTime } from '@/utils/formatDate';

function PostCard({ post }: PostCardProps) {
  const locale = useLocale();

  return (
    <div>
      <p>Created: {formatDate(post.createdAt, locale)}</p>
      <p>{formatRelativeTime(post.createdAt, locale)}</p>
    </div>
  );
}
```

### Phase 4: Measurement Conversion (2 hours)

**File:** `frontend/src/utils/convertMeasurement.ts`

```typescript
import { LocaleSettings } from '@/hooks/useLocale';

type MeasurementType = 'distance' | 'weight' | 'temperature' | 'volume';

const CONVERSIONS = {
  distance: {
    milesToKm: (miles: number) => miles * 1.60934,
    kmToMiles: (km: number) => km / 1.60934,
    feetToMeters: (feet: number) => feet * 0.3048,
    metersToFeet: (meters: number) => meters / 0.3048,
  },
  weight: {
    poundsToKg: (pounds: number) => pounds * 0.453592,
    kgToPounds: (kg: number) => kg / 0.453592,
    ouncesToGrams: (ounces: number) => ounces * 28.3495,
    gramsToOunces: (grams: number) => grams / 28.3495,
  },
  temperature: {
    fahrenheitToCelsius: (f: number) => ((f - 32) * 5) / 9,
    celsiusToFahrenheit: (c: number) => (c * 9) / 5 + 32,
  },
  volume: {
    gallonsToLiters: (gallons: number) => gallons * 3.78541,
    litersToGallons: (liters: number) => liters / 3.78541,
  },
};

/**
 * Convert measurement to user's preferred system.
 */
export function convertMeasurement(
  value: number,
  type: MeasurementType,
  fromUnit: string,
  locale: LocaleSettings
): { value: number; unit: string } {
  const system = locale.measurementSystem;

  // Distance
  if (type === 'distance') {
    if (fromUnit === 'mi' && system === 'metric') {
      return { value: CONVERSIONS.distance.milesToKm(value), unit: 'km' };
    }
    if (fromUnit === 'km' && system === 'imperial') {
      return { value: CONVERSIONS.distance.kmToMiles(value), unit: 'mi' };
    }
  }

  // Weight
  if (type === 'weight') {
    if (fromUnit === 'lb' && system === 'metric') {
      return { value: CONVERSIONS.weight.poundsToKg(value), unit: 'kg' };
    }
    if (fromUnit === 'kg' && system === 'imperial') {
      return { value: CONVERSIONS.weight.kgToPounds(value), unit: 'lb' };
    }
  }

  // Temperature
  if (type === 'temperature') {
    if (fromUnit === 'F' && system === 'metric') {
      return { value: CONVERSIONS.temperature.fahrenheitToCelsius(value), unit: '°C' };
    }
    if (fromUnit === 'C' && system === 'imperial') {
      return { value: CONVERSIONS.temperature.celsiusToFahrenheit(value), unit: '°F' };
    }
  }

  // No conversion needed
  return { value, unit: fromUnit };
}

/**
 * Format measurement with unit.
 */
export function formatMeasurement(
  value: number,
  type: MeasurementType,
  fromUnit: string,
  locale: LocaleSettings
): string {
  const converted = convertMeasurement(value, type, fromUnit, locale);
  const formattedValue = formatNumber(converted.value, locale, {
    maximumFractionDigits: 1,
  });

  return `${formattedValue} ${converted.unit}`;
}
```

**Usage:**

```tsx
import { formatMeasurement } from '@/utils/convertMeasurement';

function RecipeCard({ recipe }: RecipeCardProps) {
  const locale = useLocale();

  return (
    <div>
      <p>Distance: {formatMeasurement(5, 'distance', 'mi', locale)}</p>
      {/* US user sees: "5 mi" */}
      {/* EU user sees: "8.0 km" */}

      <p>Weight: {formatMeasurement(10, 'weight', 'lb', locale)}</p>
      {/* US user sees: "10 lb" */}
      {/* EU user sees: "4.5 kg" */}
    </div>
  );
}
```

### Phase 5: Currency Conversion (2 hours)

**File:** `frontend/src/utils/convertCurrency.ts`

```typescript
import { LocaleSettings } from '@/hooks/useLocale';

// Exchange rates (update daily via API)
const EXCHANGE_RATES: Record<string, number> = {
  USD: 1.0,
  EUR: 0.92,
  GBP: 0.79,
  ZAR: 18.5,
  BRL: 5.1,
  NGN: 1500.0,
  CNY: 7.2,
};

/**
 * Convert currency amount.
 */
export function convertCurrency(
  amount: number,
  fromCurrency: string,
  toCurrency: string
): number {
  if (fromCurrency === toCurrency) return amount;

  const fromRate = EXCHANGE_RATES[fromCurrency] || 1.0;
  const toRate = EXCHANGE_RATES[toCurrency] || 1.0;

  // Convert to USD first, then to target currency
  const usdAmount = amount / fromRate;
  return usdAmount * toRate;
}

/**
 * Format price in user's preferred currency.
 */
export function formatPrice(
  amount: number,
  fromCurrency: string,
  locale: LocaleSettings
): string {
  const converted = convertCurrency(amount, fromCurrency, locale.currency);
  return formatCurrency(converted, locale);
}

/**
 * Fetch latest exchange rates from API.
 */
export async function updateExchangeRates(): Promise<void> {
  try {
    const response = await fetch(
      `https://api.exchangerate-api.com/v4/latest/USD`
    );
    const data = await response.json();

    for (const [currency, rate] of Object.entries(data.rates)) {
      if (currency in EXCHANGE_RATES) {
        EXCHANGE_RATES[currency] = rate as number;
      }
    }

    localStorage.setItem('exchangeRates', JSON.stringify(EXCHANGE_RATES));
    localStorage.setItem('exchangeRatesUpdated', new Date().toISOString());
  } catch (error) {
    console.error('Failed to update exchange rates:', error);
  }
}

// Update rates on app load (if older than 24 hours)
const lastUpdate = localStorage.getItem('exchangeRatesUpdated');
if (!lastUpdate || Date.now() - new Date(lastUpdate).getTime() > 86400000) {
  updateExchangeRates();
}
```

**Usage:**

```tsx
import { formatPrice } from '@/utils/convertCurrency';

function PricingTable() {
  const locale = useLocale();

  return (
    <div>
      <h3>Pro Plan</h3>
      <p>{formatPrice(29, 'USD', locale)} / month</p>
      {/* US user sees: "$29.00 / month" */}
      {/* EU user sees: "26,68 € / month" */}
      {/* ZA user sees: "R 536,50 / month" */}
    </div>
  );
}
```

## Testing

### Manual Testing

1. **Change browser language:**
   - Chrome: Settings > Languages > Add German
   - Reload app
   - Verify numbers use German format (1.234,56)

2. **Test number formatting:**
   ```tsx
   formatNumber(1234.56, locale) // US: 1,234.56 | DE: 1.234,56
   formatCurrency(99.99, locale) // US: $99.99 | EU: 99,99 €
   formatPercent(45.5, locale)   // US: 45.5% | DE: 45,5 %
   ```

3. **Test date formatting:**
   ```tsx
   formatDate(new Date('2025-01-15'), locale)
   // US: 01/15/2025
   // UK: 15/01/2025
   // DE: 15.01.2025
   // CN: 2025-01-15
   ```

4. **Test measurement conversion:**
   ```tsx
   // User sets preference to metric
   formatMeasurement(5, 'distance', 'mi', locale) // "8.0 km"
   formatMeasurement(10, 'weight', 'lb', locale)  // "4.5 kg"
   ```

5. **Test currency conversion:**
   ```tsx
   // User in Germany (EUR)
   formatPrice(29, 'USD', locale) // "26,68 €"
   ```

### Validation Checklist

- [ ] Numbers formatted with correct separators per locale
- [ ] Dates displayed in user's preferred format
- [ ] Currencies converted and formatted correctly
- [ ] Measurements converted (imperial ↔ metric)
- [ ] Exchange rates update daily
- [ ] User can override locale settings
- [ ] RTL languages (Arabic) display numbers correctly

## Rollout

1. **Phase 1:** Locale detection (2 hours)
2. **Phase 2:** Number formatting (2 hours)
3. **Phase 3:** Date/time formatting (2 hours)
4. **Phase 4:** Measurement conversion (2 hours)
5. **Phase 5:** Currency conversion (2 hours)

## Success Criteria

- ✅ Numbers formatted per user's locale
- ✅ Dates displayed in correct format
- ✅ Currencies auto-converted
- ✅ Measurements converted (imperial/metric)
- ✅ User can manually override settings

## Estimated Time

- **Total:** 1 day (Frontend Engineer)
  - Locale detection: 2 hours
  - Number formatting: 2 hours
  - Date/time formatting: 2 hours
  - Measurement conversion: 2 hours
  - Currency conversion: 2 hours

## Dependencies

- `date-fns` library (install: `npm install date-fns`)
- Exchange rate API (exchangerate-api.com - free tier)

## Future Enhancements

1. **Auto-detect currency from IP geolocation**
2. **Remember user's preferences across devices (backend sync)**
3. **Support more measurement types (area, speed, pressure)**
4. **Real-time exchange rates (WebSocket)**
5. **Custom date/time formats (user-defined)**
