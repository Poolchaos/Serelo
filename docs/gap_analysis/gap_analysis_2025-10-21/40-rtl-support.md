# Implementation Plan 40: RTL (Right-to-Left) Support

**Target Gap:** GAP-I04
**Priority:** MEDIUM - Internationalization
**Estimated Effort:** 2 weeks (CSS refactoring + testing)
**Owner:** Frontend engineer

## Overview

Implement comprehensive RTL (Right-to-Left) support for Arabic, Hebrew, and other RTL languages. Currently, UI assumes LTR direction with hardcoded margins, padding, and icon positioning.

## Objectives

1. Refactor CSS to use logical properties (start/end instead of left/right)
2. Implement `dir="rtl"` attribute handling based on language
3. Test with Arabic locale
4. Ensure all components flip correctly (icons, layouts, animations)
5. Document RTL guidelines for future development

## Current State

**Problems:**
- Physical CSS properties: `margin-left`, `padding-right`, `text-align: left`
- Hardcoded icon positioning (chevrons always on right)
- Flexbox/grid layouts assume LTR
- No `dir` attribute on `<html>` element

**Example Problematic Code:**

```css
/* Hardcoded left margin */
.sidebar {
  margin-left: 240px;
}

/* Icon always on right */
.button-icon {
  margin-right: 8px;
}

/* Text alignment */
.text-content {
  text-align: left;
}
```

## Implementation

### Phase 1: Enable RTL Direction Detection (1 day)

**Update Root Component:**

```tsx
// frontend/src/App.tsx
import { useEffect } from 'react';
import { useTranslation } from 'react-i18next';

function App() {
  const { i18n } = useTranslation();

  useEffect(() => {
    // Set document direction based on language
    const direction = i18n.dir(i18n.language);
    document.documentElement.dir = direction;
    document.documentElement.lang = i18n.language;
  }, [i18n.language]);

  return (
    // ... app content
  );
}
```

**Configure i18next for RTL Languages:**

```typescript
// frontend/src/i18n/config.ts
import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';

i18n
  .use(initReactI18next)
  .init({
    resources: {
      en: { translation: enTranslations },
      ar: { translation: arTranslations }, // Arabic (RTL)
      he: { translation: heTranslations }, // Hebrew (RTL)
      fa: { translation: faTranslations }, // Farsi/Persian (RTL)
      ur: { translation: urTranslations }, // Urdu (RTL)
    },
    fallbackLng: 'en',
    interpolation: {
      escapeValue: false,
    },
  });

// Add RTL languages list
export const RTL_LANGUAGES = ['ar', 'he', 'fa', 'ur'];

export default i18n;
```

### Phase 2: Refactor CSS to Logical Properties (1 week)

**Spacing Properties:**

```css
/* ❌ BEFORE: Physical properties */
.container {
  margin-left: 16px;
  margin-right: 8px;
  padding-left: 24px;
  padding-right: 12px;
}

/* ✅ AFTER: Logical properties */
.container {
  margin-inline-start: 16px;  /* Left in LTR, Right in RTL */
  margin-inline-end: 8px;     /* Right in LTR, Left in RTL */
  padding-inline-start: 24px;
  padding-inline-end: 12px;
}
```

**Text Alignment:**

```css
/* ❌ BEFORE: Hardcoded */
.text-content {
  text-align: left;
}

/* ✅ AFTER: Logical */
.text-content {
  text-align: start; /* Left in LTR, Right in RTL */
}
```

**Borders:**

```css
/* ❌ BEFORE: Physical */
.card {
  border-left: 4px solid var(--primary-color);
}

/* ✅ AFTER: Logical */
.card {
  border-inline-start: 4px solid var(--primary-color);
}
```

**Positioning:**

```css
/* ❌ BEFORE: Physical */
.sidebar {
  position: fixed;
  left: 0;
  right: auto;
}

/* ✅ AFTER: Logical */
.sidebar {
  position: fixed;
  inset-inline-start: 0; /* Left in LTR, Right in RTL */
  inset-inline-end: auto;
}
```

**Transforms:**

```css
/* ❌ BEFORE: Hardcoded translation */
.slide-in {
  transform: translateX(-100%);
}

/* ✅ AFTER: RTL-aware */
[dir="ltr"] .slide-in {
  transform: translateX(-100%);
}

[dir="rtl"] .slide-in {
  transform: translateX(100%);
}
```

**Icon Positioning:**

```tsx
// ❌ BEFORE: Icon always on right
<Button>
  Continue
  <ChevronRightIcon style={{ marginLeft: '8px' }} />
</Button>

// ✅ AFTER: RTL-aware icon
<Button>
  {t('continue')}
  <ChevronIcon direction="forward" /> {/* Flips automatically */}
</Button>
```

**Create Reusable ChevronIcon Component:**

```tsx
// frontend/src/components/icons/ChevronIcon.tsx
import { ChevronRight, ChevronLeft } from '@mui/icons-material';
import { useTranslation } from 'react-i18next';

interface ChevronIconProps {
  direction: 'forward' | 'backward';
  className?: string;
}

export function ChevronIcon({ direction, className }: ChevronIconProps) {
  const { i18n } = useTranslation();
  const isRTL = i18n.dir() === 'rtl';

  // In RTL, "forward" means left, "backward" means right
  const showRight = (direction === 'forward' && !isRTL) || (direction === 'backward' && isRTL);

  return showRight ? (
    <ChevronRight className={className} />
  ) : (
    <ChevronLeft className={className} />
  );
}
```

### Phase 3: Component-Specific Refactoring (3 days)

**Sidebar Navigation:**

```tsx
// frontend/src/components/layout/Sidebar.tsx
import { styled } from '@mui/material/styles';

const SidebarContainer = styled('div')(({ theme }) => ({
  position: 'fixed',
  top: 0,
  insetInlineStart: 0, // Left in LTR, Right in RTL
  width: 240,
  height: '100vh',
  backgroundColor: theme.palette.background.paper,
  borderInlineEnd: `1px solid ${theme.palette.divider}`, // Right border in LTR, Left in RTL
  overflowY: 'auto',
}));

const SidebarItem = styled('div')(({ theme }) => ({
  display: 'flex',
  alignItems: 'center',
  padding: theme.spacing(1, 2),
  cursor: 'pointer',

  '& .icon': {
    marginInlineEnd: theme.spacing(1.5), // Right margin in LTR, Left in RTL
  },

  '&:hover': {
    backgroundColor: theme.palette.action.hover,
  },
}));
```

**Breadcrumbs:**

```tsx
// frontend/src/components/navigation/Breadcrumbs.tsx
<BreadcrumbsContainer>
  {items.map((item, index) => (
    <Fragment key={item.path}>
      <BreadcrumbLink to={item.path}>{item.label}</BreadcrumbLink>
      {index < items.length - 1 && (
        <ChevronIcon direction="forward" className="separator" />
      )}
    </Fragment>
  ))}
</BreadcrumbsContainer>

const BreadcrumbsContainer = styled('nav')({
  display: 'flex',
  alignItems: 'center',
  gap: '8px',

  '& .separator': {
    color: 'var(--gray-500)',
    fontSize: '1rem',
  },
});
```

**Notifications/Toasts:**

```tsx
// frontend/src/components/feedback/Toast.tsx
const ToastContainer = styled('div')(({ theme }) => ({
  position: 'fixed',
  bottom: theme.spacing(2),
  insetInlineStart: theme.spacing(2), // Left in LTR, Right in RTL
  minWidth: 300,
  maxWidth: 500,
  padding: theme.spacing(1.5),
  backgroundColor: theme.palette.background.paper,
  borderRadius: theme.shape.borderRadius,
  boxShadow: theme.shadows[4],
  display: 'flex',
  alignItems: 'center',

  '& .icon': {
    marginInlineEnd: theme.spacing(1.5),
  },

  '& .close-button': {
    marginInlineStart: 'auto',
  },
}));
```

**Form Fields:**

```tsx
// frontend/src/components/forms/TextField.tsx
const TextFieldContainer = styled('div')({
  marginBottom: '16px',

  '& label': {
    display: 'block',
    marginBottom: '8px',
    textAlign: 'start', // Left in LTR, Right in RTL
  },

  '& .helper-text': {
    marginTop: '4px',
    fontSize: '0.875rem',
    color: 'var(--gray-600)',
    textAlign: 'start',
  },

  '& .error-icon': {
    position: 'absolute',
    insetInlineEnd: 12, // Right in LTR, Left in RTL
    top: '50%',
    transform: 'translateY(-50%)',
  },
});
```

**Dropdown Menus:**

```tsx
// frontend/src/components/navigation/DropdownMenu.tsx
const MenuContainer = styled('div')({
  position: 'absolute',
  top: '100%',
  insetInlineStart: 0, // Align left in LTR, right in RTL
  minWidth: 200,
  backgroundColor: 'var(--white)',
  boxShadow: 'var(--shadow-lg)',
  borderRadius: 4,
  overflow: 'hidden',
  zIndex: 1000,
});

const MenuItem = styled('button')({
  width: '100%',
  padding: '12px 16px',
  textAlign: 'start',
  border: 'none',
  background: 'none',
  cursor: 'pointer',

  '& .icon': {
    marginInlineEnd: 12,
  },

  '&:hover': {
    backgroundColor: 'var(--gray-100)',
  },
});
```

### Phase 4: Testing with Arabic Locale (2 days)

**Add Arabic Translations:**

```json
// frontend/src/i18n/locales/ar.json
{
  "common": {
    "continue": "متابعة",
    "back": "رجوع",
    "save": "حفظ",
    "cancel": "إلغاء",
    "delete": "حذف",
    "edit": "تعديل"
  },
  "navigation": {
    "dashboard": "لوحة التحكم",
    "posts": "المنشورات",
    "sources": "المصادر",
    "accounts": "الحسابات",
    "settings": "الإعدادات"
  },
  "posts": {
    "generate": "إنشاء منشور",
    "publish": "نشر",
    "schedule": "جدولة",
    "draft": "مسودة"
  }
}
```

**Testing Checklist:**

| Component | Test | Expected Result | Status |
|-----------|------|----------------|--------|
| Sidebar | Switch to Arabic | Sidebar moves to right, items align right | ⏳ |
| Buttons | Check icon placement | Chevrons flip direction | ⏳ |
| Forms | Input text | Text aligns right, labels right-aligned | ⏳ |
| Breadcrumbs | Navigate pages | Chevrons point left (RTL forward) | ⏳ |
| Dropdowns | Open menu | Menu aligns right | ⏳ |
| Toasts | Trigger notification | Toast appears bottom-right | ⏳ |
| Modals | Open dialog | Close button on left (RTL) | ⏳ |
| Tables | View data | Headers/cells align right | ⏳ |
| Tooltips | Hover elements | Tooltip position flips | ⏳ |

**Visual Regression Testing:**

```bash
# Install Playwright for screenshots
npm install -D @playwright/test

# Take screenshots in both directions
npx playwright test --project=chromium --headed
```

```typescript
// tests/e2e/rtl.spec.ts
import { test, expect } from '@playwright/test';

test.describe('RTL Support', () => {
  test('Dashboard in Arabic (RTL)', async ({ page }) => {
    await page.goto('http://localhost:5173');

    // Switch to Arabic
    await page.click('[data-testid="language-selector"]');
    await page.click('[data-testid="language-ar"]');

    // Wait for direction change
    await page.waitForTimeout(500);

    // Verify dir attribute
    const direction = await page.getAttribute('html', 'dir');
    expect(direction).toBe('rtl');

    // Take screenshot
    await page.screenshot({ path: 'screenshots/dashboard-rtl.png', fullPage: true });

    // Check sidebar is on right
    const sidebar = page.locator('[data-testid="sidebar"]');
    const box = await sidebar.boundingBox();
    const viewportWidth = page.viewportSize()!.width;
    expect(box!.x).toBeGreaterThan(viewportWidth / 2); // Sidebar on right half
  });

  test('Form fields in Arabic (RTL)', async ({ page }) => {
    await page.goto('http://localhost:5173/posts/generate');
    await page.click('[data-testid="language-ar"]');

    const input = page.locator('input[name="topic"]');
    const textAlign = await input.evaluate(el => getComputedStyle(el).textAlign);
    expect(textAlign).toBe('right'); // Text input aligns right in RTL
  });
});
```

### Phase 5: Documentation (1 day)

**Create RTL Guidelines:**

```markdown
# RTL (Right-to-Left) Development Guidelines

## When to Use Logical Properties

### Spacing
- ✅ Use: `margin-inline-start`, `padding-inline-end`
- ❌ Avoid: `margin-left`, `padding-right`

### Text Alignment
- ✅ Use: `text-align: start` (auto-adjusts)
- ❌ Avoid: `text-align: left`

### Borders
- ✅ Use: `border-inline-start`
- ❌ Avoid: `border-left`

### Positioning
- ✅ Use: `inset-inline-start`, `inset-inline-end`
- ❌ Avoid: `left`, `right`

## Component Patterns

### Icons
Use `<ChevronIcon direction="forward" />` instead of `<ChevronRight />`.

### Directional Animations
Wrap transforms in direction selectors:

\`\`\`css
[dir="ltr"] .slide-in {
  transform: translateX(-100%);
}

[dir="rtl"] .slide-in {
  transform: translateX(100%);
}
\`\`\`

### Flexbox Order
Flexbox automatically reverses in RTL. No changes needed for most cases.

### Grid
Use logical properties for grid positioning:

\`\`\`css
.grid-item {
  grid-column: 1 / 3; /* Works in both directions */
}
\`\`\`

## Testing
- Always test new components with `?lng=ar` URL parameter
- Check visual regressions with Playwright screenshots
- Verify icon directions (forward/backward semantics)

## Supported RTL Languages
- Arabic (ar)
- Hebrew (he)
- Farsi/Persian (fa)
- Urdu (ur)
```

**File:** `docs/internationalization/RTL_GUIDELINES.md`

## Testing

### Manual Testing

1. **Switch Language:**
   - Open app in English (LTR)
   - Change language to Arabic via selector
   - Verify `<html dir="rtl">` attribute set

2. **Visual Inspection:**
   - Sidebar moves to right
   - Text aligns right
   - Icons flip (forward chevrons point left in RTL)
   - Breadcrumb separators point left
   - Toasts appear bottom-right

3. **Interaction Testing:**
   - Open dropdown menus (align correctly)
   - Submit forms (validation messages align right)
   - Navigate with keyboard (tab order correct)

### Automated Testing

```typescript
// tests/unit/rtl.test.tsx
import { render, screen } from '@testing-library/react';
import { I18nextProvider } from 'react-i18next';
import i18n from '../../src/i18n/config';

describe('RTL Support', () => {
  it('sets dir="rtl" for Arabic', () => {
    i18n.changeLanguage('ar');
    render(
      <I18nextProvider i18n={i18n}>
        <App />
      </I18nextProvider>
    );
    expect(document.documentElement.dir).toBe('rtl');
  });

  it('sets dir="ltr" for English', () => {
    i18n.changeLanguage('en');
    render(
      <I18nextProvider i18n={i18n}>
        <App />
      </I18nextProvider>
    );
    expect(document.documentElement.dir).toBe('ltr');
  });

  it('flips ChevronIcon in RTL', () => {
    i18n.changeLanguage('ar');
    render(<ChevronIcon direction="forward" data-testid="chevron" />);
    const chevron = screen.getByTestId('chevron');
    expect(chevron).toHaveClass('MuiSvgIcon-root'); // ChevronLeft in RTL
  });
});
```

## Rollout

1. **Phase 1:** Enable RTL detection (1 day) - Deploy immediately
2. **Phase 2-3:** Refactor CSS + components (1-2 weeks) - Deploy incrementally
3. **Phase 4:** Arabic translation + testing (2 days) - Deploy with translations
4. **Phase 5:** Documentation (1 day) - Update docs repo

## Success Criteria

- ✅ `dir` attribute set automatically based on language
- ✅ All spacing uses logical properties
- ✅ Icons flip correctly (forward/backward semantics)
- ✅ Sidebar, navigation, forms render correctly in RTL
- ✅ Arabic locale fully functional
- ✅ Visual regression tests pass
- ✅ Developer guidelines documented

## Estimated Time

- **Total:** 2 weeks (1 frontend engineer)
  - RTL detection: 1 day
  - CSS refactoring: 1 week
  - Component testing: 3 days
  - Arabic translation + testing: 2 days
  - Documentation: 1 day

## Dependencies

- i18next configuration
- Arabic translations ready
- Playwright for visual testing

## Future Enhancements

1. **Additional RTL Languages:** Hebrew, Farsi, Urdu
2. **BiDi Text Handling:** Mixed LTR/RTL content (email addresses, URLs)
3. **RTL-Specific Icons:** Custom icons that don't flip (logos, brand marks)
4. **Performance:** Lazy-load RTL stylesheets only when needed
