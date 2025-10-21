# Implementation Plan: Pluralization Rules for i18n

**Gap ID:** GAP-I05
**Priority:** MEDIUM (i18n)
**Category:** Internationalization - Language Rules
**Estimated Effort:** 3 days
**Dependencies:** Plan 16 (i18n Framework)

---

## Overview

**Problem:** English-only pluralization rules cause incorrect translations:
- "1 posts" instead of "1 post"
- Slavic languages have 3+ plural forms
- Arabic has 6 plural forms
- No support for cardinal/ordinal numbers
- Gender agreement missing in some languages

**Risk Level:** MEDIUM
- **User Experience:** Grammatically incorrect text
- **Professional Image:** Appears unprofessional
- **Market Access:** Limits expansion to non-English markets
- **Accessibility:** Poor experience for non-English speakers

**Current Issues:**
```typescript
// ❌ Incorrect English pluralization
`You have ${count} post${count !== 1 ? 's' : ''}`
// "You have 1 posts" ❌

// ❌ No support for multiple plural forms (Slavic languages)
// Polish: 1 post, 2-4 posty, 5+ postów
// Russian: 1 пост, 2-4 поста, 5+ постов

// ❌ No support for Arabic's 6 plural forms
// 0, 1, 2, 3-10, 11-99, 100+

// ❌ No gender agreement
// French: "1 nouvelle notification" vs "1 nouveau message"
```

---

## Pluralization Rules by Language

### English (2 forms)
- **one:** 1
- **other:** 0, 2-∞

### French (2 forms)
- **one:** 0, 1
- **other:** 2-∞

### Polish (3 forms)
- **one:** 1
- **few:** 2-4, 22-24, 32-34, ...
- **many:** 5-21, 25-31, ...

### Russian (3 forms)
- **one:** 1, 21, 31, 41, ...
- **few:** 2-4, 22-24, 32-34, ...
- **many:** 0, 5-20, 25-30, ...

### Arabic (6 forms)
- **zero:** 0
- **one:** 1
- **two:** 2
- **few:** 3-10
- **many:** 11-99
- **other:** 100+

### Japanese (1 form)
- **other:** All numbers (no pluralization)

---

## Implementation Plan

### Phase 1: Configure Pluralization Rules (4 hours)

**Step 1.1: Install i18next Pluralization Plugin**

```powershell
cd frontend
npm install i18next-intervalplural-postprocessor
```

**Step 1.2: Configure i18next with Pluralization**

Update: `frontend/src/i18n/config.ts`

```typescript
/**
 * i18n configuration with pluralization support.
 */
import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import Backend from 'i18next-http-backend';
import LanguageDetector from 'i18next-browser-languagedetector';
import intervalPlural from 'i18next-intervalplural-postprocessor';

i18n
  .use(Backend)
  .use(LanguageDetector)
  .use(intervalPlural)  // Add pluralization plugin
  .use(initReactI18next)
  .init({
    fallbackLng: 'en',
    debug: process.env.NODE_ENV === 'development',

    interpolation: {
      escapeValue: false,
    },

    // Pluralization configuration
    pluralSeparator: '_',
    contextSeparator: '_',

    // Backend configuration
    backend: {
      loadPath: '/locales/{{lng}}/{{ns}}.json',
    },

    // Enable pluralization postprocessor
    postProcess: ['intervalPlural'],
  });

export default i18n;
```

---

### Phase 2: Create Translation Files with Plurals (6 hours)

**Step 2.1: English Translations**

Create: `frontend/public/locales/en/common.json`

```json
{
  "posts": {
    "count_one": "{{count}} post",
    "count_other": "{{count}} posts",
    "count_zero": "No posts",

    "generated_one": "Generated {{count}} post",
    "generated_other": "Generated {{count}} posts",

    "remaining_one": "{{count}} post remaining",
    "remaining_other": "{{count}} posts remaining",

    "scheduled_one": "{{count}} scheduled post",
    "scheduled_other": "{{count}} scheduled posts"
  },

  "accounts": {
    "count_one": "{{count}} account",
    "count_other": "{{count}} accounts",

    "connected_one": "{{count}} connected account",
    "connected_other": "{{count}} connected accounts"
  },

  "notifications": {
    "count_one": "{{count}} notification",
    "count_other": "{{count}} notifications",

    "unread_one": "{{count}} unread notification",
    "unread_other": "{{count}} unread notifications"
  },

  "time": {
    "minutes_one": "{{count}} minute",
    "minutes_other": "{{count}} minutes",

    "hours_one": "{{count}} hour",
    "hours_other": "{{count}} hours",

    "days_one": "{{count}} day",
    "days_other": "{{count}} days",

    "weeks_one": "{{count}} week",
    "weeks_other": "{{count}} weeks"
  },

  "quota": {
    "used_one": "{{count}} of {{total}} post used",
    "used_other": "{{count}} of {{total}} posts used",

    "interval": "{{count}}-{{to}} posts"
  }
}
```

**Step 2.2: Polish Translations (3 plural forms)**

Create: `frontend/public/locales/pl/common.json`

```json
{
  "posts": {
    "count_one": "{{count}} post",
    "count_few": "{{count}} posty",
    "count_many": "{{count}} postów",
    "count_zero": "Brak postów",

    "generated_one": "Wygenerowano {{count}} post",
    "generated_few": "Wygenerowano {{count}} posty",
    "generated_many": "Wygenerowano {{count}} postów"
  },

  "accounts": {
    "count_one": "{{count}} konto",
    "count_few": "{{count}} konta",
    "count_many": "{{count}} kont"
  },

  "time": {
    "minutes_one": "{{count}} minuta",
    "minutes_few": "{{count}} minuty",
    "minutes_many": "{{count}} minut",

    "hours_one": "{{count}} godzina",
    "hours_few": "{{count}} godziny",
    "hours_many": "{{count}} godzin"
  }
}
```

**Step 2.3: Arabic Translations (6 plural forms)**

Create: `frontend/public/locales/ar/common.json`

```json
{
  "posts": {
    "count_zero": "لا توجد منشورات",
    "count_one": "منشور واحد",
    "count_two": "منشوران",
    "count_few": "{{count}} منشورات",
    "count_many": "{{count}} منشوراً",
    "count_other": "{{count}} منشور",

    "generated_zero": "لم يتم إنشاء أي منشور",
    "generated_one": "تم إنشاء منشور واحد",
    "generated_two": "تم إنشاء منشورين",
    "generated_few": "تم إنشاء {{count}} منشورات",
    "generated_many": "تم إنشاء {{count}} منشوراً",
    "generated_other": "تم إنشاء {{count}} منشور"
  },

  "time": {
    "minutes_zero": "لا توجد دقائق",
    "minutes_one": "دقيقة واحدة",
    "minutes_two": "دقيقتان",
    "minutes_few": "{{count}} دقائق",
    "minutes_many": "{{count}} دقيقة",
    "minutes_other": "{{count}} دقيقة"
  }
}
```

**Step 2.4: Russian Translations (3 plural forms)**

Create: `frontend/public/locales/ru/common.json`

```json
{
  "posts": {
    "count_one": "{{count}} пост",
    "count_few": "{{count}} поста",
    "count_many": "{{count}} постов",
    "count_zero": "Нет постов",

    "generated_one": "Создан {{count}} пост",
    "generated_few": "Создано {{count}} поста",
    "generated_many": "Создано {{count}} постов"
  },

  "accounts": {
    "count_one": "{{count}} аккаунт",
    "count_few": "{{count}} аккаунта",
    "count_many": "{{count}} аккаунтов"
  }
}
```

---

### Phase 3: Create Pluralization Utilities (4 hours)

**Step 3.1: Pluralization Helper Hook**

Create: `frontend/src/hooks/usePlural.ts`

```typescript
/**
 * Hook for pluralization with i18next.
 */
import { useTranslation } from 'react-i18next';

interface UsePluralReturn {
  /**
   * Pluralize a translation key.
   *
   * @example
   * const { plural } = usePlural();
   * plural('posts.count', 5); // "5 posts"
   * plural('posts.count', 1); // "1 post"
   */
  plural: (key: string, count: number, options?: Record<string, any>) => string;

  /**
   * Pluralize with interval ranges.
   *
   * @example
   * pluralInterval('posts.quota.interval', 0, 50); // "0-50 posts"
   */
  pluralInterval: (key: string, from: number, to: number) => string;
}

export function usePlural(): UsePluralReturn {
  const { t } = useTranslation();

  const plural = (
    key: string,
    count: number,
    options: Record<string, any> = {}
  ): string => {
    return t(key, { count, ...options });
  };

  const pluralInterval = (
    key: string,
    from: number,
    to: number
  ): string => {
    return t(key, {
      postProcess: 'interval',
      count: from,
      to: to
    });
  };

  return { plural, pluralInterval };
}
```

**Step 3.2: Pluralization Component**

Create: `frontend/src/components/i18n/Plural.tsx`

```typescript
/**
 * Component for displaying pluralized text.
 */
import React from 'react';
import { useTranslation } from 'react-i18next';

interface PluralProps {
  /**
   * Translation key (without _one, _other suffix).
   * @example "posts.count"
   */
  i18nKey: string;

  /**
   * Count for pluralization.
   */
  count: number;

  /**
   * Additional interpolation values.
   */
  values?: Record<string, any>;

  /**
   * Fallback text if translation missing.
   */
  fallback?: string;
}

export function Plural({ i18nKey, count, values = {}, fallback }: PluralProps) {
  const { t } = useTranslation();

  const text = t(i18nKey, {
    count,
    ...values,
    defaultValue: fallback
  });

  return <>{text}</>;
}
```

**Usage:**
```tsx
<Plural i18nKey="posts.count" count={postCount} />
// Renders: "5 posts" or "1 post"

<Plural
  i18nKey="posts.remaining"
  count={remainingPosts}
  values={{ total: totalQuota }}
/>
// Renders: "45 posts remaining"
```

---

### Phase 4: Update Components to Use Pluralization (8 hours)

**Step 4.1: Update Post Counter**

Update: `frontend/src/components/Dashboard/PostCounter.tsx`

```typescript
import { usePlural } from '@/hooks/usePlural';

export function PostCounter({ count }: { count: number }) {
  const { plural } = usePlural();

  return (
    <div className="post-counter">
      <h3>{plural('posts.count', count)}</h3>
      {/* Instead of: <h3>{count} {count === 1 ? 'post' : 'posts'}</h3> */}
    </div>
  );
}
```

**Step 4.2: Update Quota Display**

Update: `frontend/src/components/Dashboard/QuotaDisplay.tsx`

```typescript
import { Plural } from '@/components/i18n/Plural';

export function QuotaDisplay({ used, total }: { used: number; total: number }) {
  return (
    <div className="quota-display">
      <Plural
        i18nKey="quota.used"
        count={used}
        values={{ total }}
      />
      {/* Renders: "45 of 500 posts used" */}
    </div>
  );
}
```

**Step 4.3: Update Notification Badge**

Update: `frontend/src/components/Layout/NotificationBadge.tsx`

```typescript
import { usePlural } from '@/hooks/usePlural';

export function NotificationBadge({ count }: { count: number }) {
  const { plural } = usePlural();

  if (count === 0) return null;

  return (
    <span className="badge" title={plural('notifications.unread', count)}>
      {count}
    </span>
  );
}
```

**Step 4.4: Update Time Display**

Update: `frontend/src/components/common/TimeAgo.tsx`

```typescript
import { usePlural } from '@/hooks/usePlural';

export function TimeAgo({ date }: { date: Date }) {
  const { plural } = usePlural();

  const minutesAgo = Math.floor((Date.now() - date.getTime()) / 60000);

  if (minutesAgo < 60) {
    return <span>{plural('time.minutes', minutesAgo)} ago</span>;
  }

  const hoursAgo = Math.floor(minutesAgo / 60);
  if (hoursAgo < 24) {
    return <span>{plural('time.hours', hoursAgo)} ago</span>;
  }

  const daysAgo = Math.floor(hoursAgo / 24);
  return <span>{plural('time.days', daysAgo)} ago</span>;
}
```

---

### Phase 5: Backend Pluralization (API Responses) (4 hours)

**Step 5.1: Install Babel Pluralization Library**

```powershell
cd backend
pip install babel
```

**Step 5.2: Create Pluralization Utility**

Create: `backend/app/utils/i18n.py`

```python
"""
Internationalization utilities including pluralization.
"""
from babel.numbers import format_decimal
from babel.plural import PluralRule


class Pluralizer:
    """
    Handle pluralization for different locales.
    """

    # Plural rules cache
    _rules_cache = {}

    @classmethod
    def get_plural_rule(cls, locale: str) -> PluralRule:
        """Get plural rule for locale."""
        if locale not in cls._rules_cache:
            cls._rules_cache[locale] = PluralRule.parse(locale)
        return cls._rules_cache[locale]

    @classmethod
    def pluralize(
        cls,
        count: int,
        translations: dict[str, str],
        locale: str = 'en'
    ) -> str:
        """
        Select correct plural form.

        Args:
            count: Number for pluralization
            translations: Dict of plural forms
                {'one': '1 post', 'other': '{count} posts'}
            locale: Language code

        Returns:
            Pluralized string with count interpolated

        Example:
            >>> pluralize(1, {'one': '1 post', 'other': '{count} posts'})
            '1 post'
            >>> pluralize(5, {'one': '1 post', 'other': '{count} posts'})
            '5 posts'
        """
        rule = cls.get_plural_rule(locale)
        plural_form = rule(count)

        # Get translation for plural form
        text = translations.get(plural_form, translations.get('other', ''))

        # Interpolate count
        return text.replace('{count}', str(count))


# Global instance
pluralizer = Pluralizer()
```

**Step 5.3: Use in API Responses**

Update: `backend/app/api/v1/posts/posts.py`

```python
from app.utils.i18n import pluralizer

@router.get("/quota")
async def get_quota(
    current_user: User = Depends(get_current_user),
    locale: str = Query('en', description="Locale for responses")
):
    """
    Get user's post quota with pluralized message.
    """
    quota = await quota_service.get_quota(current_user.id)

    # Pluralize "posts used" message
    used_message = pluralizer.pluralize(
        count=quota.used,
        translations={
            'one': '{count} post used',
            'other': '{count} posts used',
            'zero': 'No posts used'
        },
        locale=locale
    )

    remaining_message = pluralizer.pluralize(
        count=quota.remaining,
        translations={
            'one': '{count} post remaining',
            'other': '{count} posts remaining',
            'zero': 'No posts remaining'
        },
        locale=locale
    )

    return {
        "quota": quota.total,
        "used": quota.used,
        "remaining": quota.remaining,
        "used_message": used_message,
        "remaining_message": remaining_message
    }
```

---

## Testing

### Unit Tests

Create: `frontend/src/hooks/usePlural.test.ts`

```typescript
import { renderHook } from '@testing-library/react';
import { I18nextProvider } from 'react-i18next';
import i18n from '@/i18n/config';
import { usePlural } from './usePlural';

describe('usePlural', () => {
  it('should pluralize English correctly', () => {
    const { result } = renderHook(() => usePlural(), {
      wrapper: ({ children }) => (
        <I18nextProvider i18n={i18n}>{children}</I18nextProvider>
      )
    });

    expect(result.current.plural('posts.count', 0)).toBe('0 posts');
    expect(result.current.plural('posts.count', 1)).toBe('1 post');
    expect(result.current.plural('posts.count', 5)).toBe('5 posts');
  });

  it('should handle Polish plural forms', async () => {
    await i18n.changeLanguage('pl');

    const { result } = renderHook(() => usePlural(), {
      wrapper: ({ children }) => (
        <I18nextProvider i18n={i18n}>{children}</I18nextProvider>
      )
    });

    expect(result.current.plural('posts.count', 1)).toContain('post');
    expect(result.current.plural('posts.count', 2)).toContain('posty');
    expect(result.current.plural('posts.count', 5)).toContain('postów');
  });
});
```

### Manual Tests

```powershell
# Test in different languages
# 1. English
# Navigate to: http://localhost:5173?lng=en
# Verify: "5 posts", "1 post"

# 2. Polish
# Navigate to: http://localhost:5173?lng=pl
# Verify: "1 post", "2 posty", "5 postów"

# 3. Arabic
# Navigate to: http://localhost:5173?lng=ar
# Verify: Correct Arabic plural forms

# 4. Russian
# Navigate to: http://localhost:5173?lng=ru
# Verify: "1 пост", "2 поста", "5 постов"
```

---

## Verification Checklist

- [ ] i18next pluralization plugin installed
- [ ] Translation files created with plural forms (EN, PL, AR, RU)
- [ ] Pluralization hook (`usePlural`) implemented
- [ ] Pluralization component (`Plural`) implemented
- [ ] All hardcoded plurals replaced with i18n
- [ ] Backend pluralization utility created
- [ ] API responses include pluralized messages
- [ ] Tests passing (English, Polish, Arabic, Russian)
- [ ] Manual testing in all supported languages
- [ ] No grammatically incorrect plurals in any language

---

## Success Criteria

1. ✅ Correct pluralization for all supported languages
2. ✅ Zero hardcoded plural logic (e.g., `count !== 1 ? 's' : ''`)
3. ✅ 100% coverage of countable UI elements
4. ✅ Backend API responses include pluralized messages
5. ✅ Proper handling of zero, one, few, many forms
6. ✅ Performance: <5ms to resolve plural form
7. ✅ Developer experience: Easy to add new plural translations

**Estimated Total Time:** 3 days (1 frontend engineer + 1 translator)

---

## Related Gaps

- **GAP-I01:** i18n Framework (Plan 16) - Foundation for pluralization
- **GAP-I02:** Locale-Aware DateTime (Plan 17) - Complementary i18n feature
- **GAP-I03:** Currency Localization - Uses similar interpolation
- **GAP-I04:** RTL Support - Different text direction for Arabic

---

**Status:** 🔴 Not Started
**Assigned To:** [TBD]
**Started:** [DATE]
**Completed:** [DATE]
**Verified By:** [TBD]
