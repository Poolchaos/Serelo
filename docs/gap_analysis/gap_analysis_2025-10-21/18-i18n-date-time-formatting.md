# Implementation Plan: Locale-Aware Date, Time, and Number Formatting

**Gap ID:** GAP-I03
**Priority:** MEDIUM
**Category:** Internationalization
**Estimated Effort:** 3 days
**Dependencies:** GAP-I01 (i18n Framework)

---

## Overview

**Problem:** The application formats dates, times, and numbers using hardcoded methods (e.g., `new Date().toLocaleString('en-US')`) or libraries without considering the user's selected locale. This leads to an inconsistent and confusing user experience for non-US users.

**Risk Level:** MEDIUM
- **User Experience:** A German user seeing dates in `MM/DD/YYYY` format is confusing and unprofessional. A South African user seeing prices formatted as `$1,000.00` instead of `R 1 000,00` is incorrect.
- **Data Integrity:** Incorrectly parsed dates or numbers could lead to subtle bugs.
- **Compliance:** While not a direct GDPR violation, it detracts from the "clear and intelligible" information requirement.

**Current State:**
- Dates are formatted inconsistently, often relying on browser defaults or hardcoded `en-US`.
- Numbers and currencies are not formatted for different locales.
- The `CalendarPage.tsx` component specifically hardcodes `en-US` for its date adapter.

**Target State:**
- All dates, times, and numbers are formatted according to the user's selected locale.
- A centralized utility is used for all formatting.
- Third-party libraries (like calendars or charts) are configured to respect the application's locale.

---

## Implementation Plan

### Phase 1: Centralized Formatting Utilities (Day 1)

**Goal:** Create a set of utility functions that use the `i18next` instance to determine the current locale for formatting.

**Step 1.1: Install `date-fns`**

`date-fns` is a modern library for date manipulation that has excellent support for i18n.

```powershell
cd d:\Workspace\Artemis-Innovations\serelo\frontend
npm install date-fns date-fns-tz
```
We also need locale data for `date-fns`.
```powershell
npm install --save-dev @types/date-fns-tz
# Install locales for supported languages
npm install date-fns/locale/af date-fns/locale/de date-fns/locale/fr
```

**Step 1.2: Create Formatting Utility**

Create `frontend/src/lib/formatting.ts`.

```typescript
import { format, parseISO } from 'date-fns';
import { af, de, fr, enUS } from 'date-fns/locale';
import i18n from '@/i18n/config';

// Map i18next language codes to date-fns locales
const locales: { [key: string]: Locale } = {
  'en-US': enUS,
  'af-ZA': af,
  'de-DE': de,
  'fr-FR': fr,
};

function getLocale(): Locale {
  return locales[i18n.language] || enUS;
}

/**
 * Formats a date string or Date object into a localized date.
 * e.g., formatDate('2025-10-21') -> "Oct 21, 2025" (en-US) or "21. Okt. 2025" (de-DE)
 */
export function formatDate(date: string | Date): string {
  const dateObj = typeof date === 'string' ? parseISO(date) : date;
  return format(dateObj, 'PP', { locale: getLocale() });
}

/**
 * Formats a date string or Date object into a localized date and time.
 * e.g., formatDateTime('2025-10-21T14:30:00Z') -> "Oct 21, 2025, 2:30 PM"
 */
export function formatDateTime(date: string | Date): string {
  const dateObj = typeof date === 'string' ? parseISO(date) : date;
  return format(dateObj, 'PPpp', { locale: getLocale() });
}

/**
 * Formats a number into a localized string.
 * e.g., formatNumber(12345.67) -> "12,345.67" (en-US) or "12.345,67" (de-DE)
 */
export function formatNumber(num: number): string {
  return new Intl.NumberFormat(i18n.language).format(num);
}

/**
 * Formats a number as a currency string.
 * NOTE: This requires knowing the currency code.
 * e.g., formatCurrency(99.99, 'ZAR') -> "R99.99"
 */
export function formatCurrency(amount: number, currency: 'ZAR' | 'USD' | 'EUR'): string {
  return new Intl.NumberFormat(i18n.language, {
    style: 'currency',
    currency,
  }).format(amount);
}
```

**Step 1.3: Update `i18n.ts` to Re-render on Language Change**

The formatting functions depend on `i18n.language`. When the language changes, we need to trigger a re-render in components that use these formatters. We can do this by making the locale a part of a React context or by simply re-exporting the `i18n` instance and listening to its events. A simpler approach for now is to ensure components that use these formatters re-render when the language changes. The `useTranslation` hook does this automatically.

---

### Phase 2: Refactor Existing Code (Day 2)

**Goal:** Find all instances of hardcoded formatting and replace them with the new utilities.

**Step 2.1: Find Hardcoded Formatting**

Search the codebase for the following patterns:
- `.toLocaleDateString()`
- `.toLocaleString()`
- `.toLocaleTimeString()`
- `new Date(...)` followed by manual string concatenation.
- Hardcoded currency symbols (`$`, `R`).

**Step 2.2: Refactor `CalendarPage.tsx`**

This was a known issue.

**File:** `frontend/src/pages/calendar/CalendarPage.tsx`

**Before:**
```tsx
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';
import { enUS } from 'date-fns/locale/en-US';
// ...
<LocalizationProvider dateAdapter={AdapterDateFns} adapterLocale={enUS}>
  {/* ... Calendar components */}
</LocalizationProvider>
```

**After:**
```tsx
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';
import { useTranslation } from 'react-i18next';
import { af, de, fr, enUS } from 'date-fns/locale';

const locales = { 'en-US': enUS, 'af-ZA': af, 'de-DE': de, 'fr-FR': fr };

// ...
const { i18n } = useTranslation();
const currentLocale = locales[i18n.language as keyof typeof locales] || enUS;

return (
  <LocalizationProvider dateAdapter={AdapterDateFns} adapterLocale={currentLocale}>
    {/* ... Calendar components */}
  </LocalizationProvider>
);
```

**Step 2.3: Refactor Other Components**

**Example: A component displaying a post's creation date.**

**Before:**
```tsx
const PostMeta = ({ createdAt }) => {
  return (
    <p>Posted on: {new Date(createdAt).toLocaleDateString('en-US')}</p>
  );
};
```

**After:**
```tsx
import { formatDate } from '@/lib/formatting';

const PostMeta = ({ createdAt }) => {
  // The useTranslation hook ensures this component re-renders on language change
  const { i18n } = useTranslation();

  return (
    <p>Posted on: {formatDate(createdAt)}</p>
  );
};
```

**Example: A component displaying pricing.**

**Before:**
```tsx
const PricingTier = ({ price, currency }) => {
  const symbol = currency === 'ZAR' ? 'R' : '$';
  return (
    <div>{symbol}{price.toFixed(2)}</div>
  );
};
```

**After:**
```tsx
import { formatCurrency } from '@/lib/formatting';
import { useTranslation } from 'react-i18next';

const PricingTier = ({ price, currency }) => {
  const { i18n } = useTranslation();

  return (
    <div>{formatCurrency(price, currency)}</div>
  );
};
```

---

### Phase 3: Documentation and Best Practices (Day 3)

**Goal:** Ensure the team uses the new utilities correctly.

**Step 3.1: Update Frontend Testing Guide**

Add a section to `docs/guides/FRONTEND_TESTING_GUIDE.md` on how to test components that use formatting.

```markdown
## Testing Components with i18n Formatting

When testing components that use the `formatDate` or other formatting utilities, you may need to mock the i18n language.

```tsx
import { test, vi, afterEach } from 'vitest';
import i18n from '@/i18n/config';

// Mock the i18n language
vi.spyOn(i18n, 'language', 'get').mockReturnValue('de-DE');

afterEach(() => {
  vi.restoreAllMocks(); // Clean up mocks
});

test('should format date in German', () => {
  render(<MyComponentWithDate date="2025-10-21" />);
  // Expect date in German format, e.g., "21. Okt. 2025"
  expect(screen.getByText(/21\. Okt\. 2025/)).toBeInTheDocument();
});
```

**Step 3.2: Create a Formatting Guide**

Create `docs/guides/FORMATTING_GUIDE.md`.

```markdown
# Data Formatting Guide

This guide explains how to format dates, times, and numbers for international users.

## Do Not Use Browser Defaults
**Never** use the following methods directly:
- `new Date().toString()`
- `date.toLocaleString()`
- `date.toLocaleDateString()`
- `number.toLocaleString()`

These methods are unreliable and depend on the user's system settings, not their chosen language in our app.

## Use Centralized Utilities
All formatting should be done through the utilities in `src/lib/formatting.ts`.

### Dates
```typescript
import { formatDate, formatDateTime } from '@/lib/formatting';

formatDate('2025-10-21'); // -> "Oct 21, 2025" (for en-US)
formatDateTime('2025-10-21T14:30:00Z'); // -> "Oct 21, 2025, 2:30 PM"
```

### Numbers
```typescript
import { formatNumber } from '@/lib/formatting';

formatNumber(12345.67); // -> "12,345.67" (for en-US)
```

### Currency
```typescript
import { formatCurrency } from '@/lib/formatting';

formatCurrency(99.99, 'ZAR'); // -> "R99.99" (for en-US)
formatCurrency(99.99, 'EUR'); // -> "€99.99" (for de-DE)
```

These utilities automatically use the user's selected language. Just make sure your component re-renders on language change, which the `useTranslation()` hook handles for you.
```

---

## Verification Checklist

- [ ] `date-fns` is installed.
- [ ] `src/lib/formatting.ts` utility file is created with `formatDate`, `formatDateTime`, `formatNumber`, and `formatCurrency`.
- [ ] The `CalendarPage.tsx` component is refactored to use the current app locale.
- [ ] At least 5 other components that display dates or numbers are refactored to use the new utilities.
- [ ] A search for `.toLocaleString()` in the codebase yields 0 results (or only in ignored files).
- [ ] The `FORMATTING_GUIDE.md` is created and shared with the team.

---

## Success Criteria

1. ✅ When a user switches the language to German, all dates in the UI change from `MM/DD/YYYY` to `DD.MM.YYYY` format.
2. ✅ When a user switches the language, all numbers with decimal points change from `.` to `,` separators and vice-versa as appropriate.
3. ✅ The main calendar component correctly displays month and day names in the selected language.
4. ✅ All new code uses the centralized formatting utilities.

---

**Status:** � In Progress
**Assigned To:** Frontend Team
**Started:** 2025-10-21
**Completed:** [DATE]
**Verified By:** [TBD]
