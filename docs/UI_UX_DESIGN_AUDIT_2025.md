# UI/UX Design Audit & Standardization Plan
**Serelo Content Generation Platform**
**Audit Date:** November 10, 2025
**Auditor:** UI/UX and Design Specialist AI

---

## 1. Design Audit Summary

### Overview
The Serelo platform demonstrates a **strong foundation** with modern UI principles, accessibility considerations (WCAG 2.1 AA standards), and responsive design. However, there are **inconsistencies in visual language, color usage, spacing patterns, and component styling** that create minor friction in user experience.

### Key Strengths
✅ **Accessibility-first approach:** Comprehensive ARIA attributes, skip links, keyboard navigation, screen reader support
✅ **Modern design system foundation:** Tailwind CSS with custom configuration, defined brand colors (Artemis teal, parchment, stone, charcoal)
✅ **Component architecture:** Reusable components (Modal, AccessibleButton, Skeleton loaders, etc.)
✅ **Touch target compliance:** Min 44x44px for mobile (WCAG 2.5.5 Level AAA)
✅ **Loading states:** Skeleton loaders with shimmer animations
✅ **Micro-interactions:** Smooth transitions, hover states, focus indicators

### Critical Issues Identified
❌ **Color inconsistency:** Multiple blue shades used inconsistently (blue-600, indigo-600, brand artemis teal-500/600)
❌ **No dark mode implementation:** Design tokens defined but not applied (no `dark:` utility classes)
❌ **Border radius variation:** Inconsistent rounding (rounded-md, rounded-lg, rounded-xl, rounded-2xl) for similar UI elements
❌ **Button style drift:** Multiple button implementations (btn classes, inline Tailwind, AccessibleButton component) not unified
❌ **Spacing irregularities:** Padding/margin values inconsistent (p-4, p-6, p-8 mixed without clear hierarchy)
❌ **Shadow depth inconsistency:** shadow-sm, shadow-md, shadow-xl, shadow-strong, shadow-soft used arbitrarily
❌ **Typography hierarchy gaps:** Missing systematic heading scale (h1-h6 not consistently styled)

---

## 2. UI/UX Improvements by Category

### 2.1 Spacing & Alignment

**Current Issues:**
- Cards use p-4, p-6, p-8 without clear semantic meaning
- Gap values inconsistent (gap-2, gap-3, gap-4, gap-6 mixed)
- Margins on sections vary (mb-4, mb-6, mb-8) without predictable patterns
- Form fields have inconsistent vertical spacing

**Proposed Standards:**

| Element Type | Padding | Margin | Gap |
|-------------|---------|--------|-----|
| **Cards (default)** | p-6 | mb-6 | — |
| **Cards (compact)** | p-4 | mb-4 | — |
| **Cards (spacious)** | p-8 | mb-8 | — |
| **Forms - Field groups** | — | space-y-4 | — |
| **Forms - Form sections** | — | space-y-6 | — |
| **Buttons in groups** | — | — | gap-3 |
| **Icon + text** | — | — | gap-2 |
| **Section spacing** | — | mb-8 | — |
| **Layout containers** | px-6 py-8 | — | — |

**Design Token (Tailwind Extension):**
```javascript
spacing: {
  'card-compact': '1rem',      // 16px (p-4)
  'card-default': '1.5rem',    // 24px (p-6)
  'card-spacious': '2rem',     // 32px (p-8)
  'section-gap': '2rem',       // 32px (space-y-8)
}
```

---

### 2.2 Typography

**Current Issues:**
- Inconsistent heading sizes (text-xl, text-2xl, text-3xl used arbitrarily)
- Font weight inconsistencies (font-medium, font-semibold, font-bold mixed)
- Line height not systematically applied
- Body text sometimes text-gray-700, sometimes text-gray-900

**Proposed Typography Scale:**

| Element | Size | Weight | Line Height | Color |
|---------|------|--------|-------------|-------|
| **H1 (Page title)** | text-3xl (30px) | font-bold | leading-tight | text-gray-900 |
| **H2 (Section header)** | text-2xl (24px) | font-bold | leading-tight | text-gray-900 |
| **H3 (Card header)** | text-xl (20px) | font-semibold | leading-snug | text-gray-900 |
| **H4 (Subsection)** | text-lg (18px) | font-semibold | leading-normal | text-gray-900 |
| **Body (default)** | text-base (16px) | font-normal | leading-relaxed | text-gray-700 |
| **Body (emphasis)** | text-base (16px) | font-medium | leading-relaxed | text-gray-900 |
| **Small text** | text-sm (14px) | font-normal | leading-normal | text-gray-600 |
| **Caption/meta** | text-xs (12px) | font-normal | leading-tight | text-gray-500 |
| **Button text** | text-sm (14px) | font-medium | leading-none | — |

**Implementation:**
Create utility classes in `index.css`:
```css
.heading-1 {
  @apply text-3xl font-bold leading-tight text-gray-900;
}

.heading-2 {
  @apply text-2xl font-bold leading-tight text-gray-900;
}

.heading-3 {
  @apply text-xl font-semibold leading-snug text-gray-900;
}

.body-text {
  @apply text-base leading-relaxed text-gray-700;
}

.body-emphasis {
  @apply text-base font-medium leading-relaxed text-gray-900;
}

.text-small {
  @apply text-sm leading-normal text-gray-600;
}

.text-caption {
  @apply text-xs leading-tight text-gray-500;
}
```

---

### 2.3 Color & Contrast

**Current Issues:**
- **Primary action color inconsistency:**
  - Blue-600 (most common)
  - Indigo-600 (VerifyEmailPage, login success flow)
  - Artemis teal-500/14B8A6 (brand color defined but underutilized)
- **Success/warning/error colors vary:**
  - Green-600 vs green-500
  - Yellow-500 vs amber-600
  - Red-600 vs red-500
- **Background blues mixing:**
  - bg-blue-50 (most common)
  - bg-indigo-50 (SocialAccountsPage)
  - bg-blue-100 (hover states)

**Proposed Color System:**

#### **Primary Actions (Use Artemis Teal Consistently)**
- **Primary button:** `bg-artemis-500 hover:bg-artemis-600 text-white`
- **Primary link:** `text-artemis-600 hover:text-artemis-700`
- **Primary badge:** `bg-artemis-100 text-artemis-700 border-artemis-300`

#### **Secondary Actions**
- **Secondary button:** `bg-gray-600 hover:bg-gray-700 text-white`
- **Outline button:** `border-2 border-gray-300 bg-white hover:bg-gray-50 text-gray-700`
- **Ghost button:** `bg-transparent hover:bg-gray-100 text-gray-700`

#### **Semantic States**
| State | Background | Text | Border | Icon |
|-------|-----------|------|--------|------|
| **Success** | bg-green-50 | text-green-900 | border-green-200 | text-green-600 |
| **Warning** | bg-amber-50 | text-amber-900 | border-amber-200 | text-amber-600 |
| **Error** | bg-red-50 | text-red-900 | border-red-200 | text-red-600 |
| **Info** | bg-blue-50 | text-blue-900 | border-blue-200 | text-blue-600 |

#### **Neutral Surfaces**
- **Card background:** `bg-white`
- **Page background:** `bg-gray-50`
- **Hover surface:** `hover:bg-gray-50`
- **Divider:** `border-gray-200`

**Design Token (Tailwind Config Update):**
```javascript
colors: {
  primary: {
    DEFAULT: '#14B8A6',  // Artemis teal
    50: '#F0FDFA',
    100: '#CCFBF1',
    200: '#99F6E4',
    300: '#5EEAD4',
    400: '#2DD4BF',
    500: '#14B8A6',
    600: '#0D9488',
    700: '#0F766E',
    800: '#115E59',
    900: '#134E4A'
  }
}
```

**Migration Rule:**
- Replace all `bg-blue-600`, `bg-indigo-600` in buttons → `bg-primary-500`
- Replace all `text-blue-600` links → `text-primary-600`
- Retain blue only for **info states** (non-action contexts)

---

### 2.4 Components

**Current Issues:**
- Three button implementations coexist:
  1. `.btn` classes in index.css
  2. `AccessibleButton` component
  3. Inline Tailwind buttons throughout pages
- Modal component exists but many dialogs use custom implementations
- Form fields have AuthFormField component but many pages use raw inputs
- Cards lack consistent structure (header, body, footer patterns)

**Proposed Component Standards:**

#### **Button Component (Unified)**
Use `AccessibleButton` component everywhere. Update variant names:

| Current Variant | New Variant | Use Case |
|----------------|-------------|----------|
| `primary` → `primary` | Primary action (Artemis teal) |
| `secondary` → `secondary` | Secondary actions (Gray) |
| `outline` → `outline` | Low-emphasis actions |
| `ghost` → `ghost` | Minimal actions (text only) |
| `danger` → `destructive` | Destructive actions (Red) |

**Size scale:**
- `xs` → Extra small (icon buttons, badges)
- `sm` → Small (compact forms, table actions)
- `md` (default) → Medium (standard buttons)
- `lg` → Large (primary CTAs, landing pages)

**Implementation rule:** Remove all inline `<button>` with Tailwind classes, replace with `<AccessibleButton>`.

---

#### **Card Component (New)**
Create standardized `Card` component:

**Structure:**
```tsx
<Card variant="default" padding="default">
  <CardHeader>
    <CardTitle>Title</CardTitle>
    <CardDescription>Optional subtitle</CardDescription>
  </CardHeader>
  <CardContent>
    {/* Main content */}
  </CardContent>
  <CardFooter>
    {/* Actions or metadata */}
  </CardFooter>
</Card>
```

**Variants:**
- `default` → White bg, shadow-sm, rounded-lg
- `bordered` → White bg, border-2, no shadow
- `elevated` → White bg, shadow-md, rounded-xl
- `ghost` → Transparent bg, no border

**Padding options:**
- `compact` → p-4
- `default` → p-6
- `spacious` → p-8

---

#### **Form Field Component (Unified)**
Use `AuthFormField` component (rename to `FormField`) everywhere.

**Enhancements needed:**
- Add `variant` prop: `default`, `inline`, `floating-label`
- Support `textarea`, `select`, `checkbox`, `radio` (currently only text/email/password)
- Add `size` prop: `sm`, `md`, `lg`

**Standard form field styling:**
```css
.form-input {
  @apply w-full px-4 py-3 border-2 border-gray-300 rounded-lg
         focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500
         disabled:bg-gray-50 disabled:text-gray-500
         placeholder:text-gray-400
         transition-colors duration-200;
}

.form-input-error {
  @apply border-red-500 focus:ring-red-500 focus:border-red-500;
}
```

---

#### **Modal Component (Existing - Minor Refinements)**
Current `Modal` component is well-designed. Suggested refinements:

**Size consistency:**
- `sm` → max-w-md (400px) — confirmations
- `md` (default) → max-w-2xl (672px) — forms
- `lg` → max-w-4xl (896px) — content previews
- `xl` → max-w-6xl (1152px) — full editors
- `full` → max-w-[95vw] — full-screen modals

**Visual improvements:**
- Add subtle animation on open (slide up + fade in)
- Increase backdrop opacity: `bg-opacity-50` → `bg-opacity-60`
- Add border to modal: `border border-gray-200`

---

### 2.5 Layout Flow

**Current Issues:**
- Inconsistent container widths (max-w-7xl, max-w-6xl, max-w-4xl)
- Page padding varies (px-4, px-6, px-8)
- No consistent grid system for dashboards

**Proposed Layout Standards:**

#### **Container Widths**
| Context | Max Width | Padding |
|---------|-----------|---------|
| **App shell** | max-w-7xl (1280px) | px-6 |
| **Content pages** | max-w-4xl (896px) | px-6 |
| **Forms** | max-w-2xl (672px) | px-6 |
| **Narrow content** | max-w-xl (576px) | px-4 |

#### **Dashboard Grid**
```tsx
{/* Stats grid - 4 columns on desktop, 2 on tablet, 1 on mobile */}
<div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-6">
  {/* Stat cards */}
</div>

{/* Content grid - 2 columns main + sidebar */}
<div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
  <div className="lg:col-span-2">
    {/* Main content */}
  </div>
  <div>
    {/* Sidebar */}
  </div>
</div>
```

#### **Vertical Rhythm**
- Section spacing: `space-y-8` (consistent 2rem gaps)
- Card stacking: `space-y-6` (1.5rem gaps)
- Form field groups: `space-y-4` (1rem gaps)
- List items: `space-y-3` (0.75rem gaps)

---

### 2.6 Theme Adjustments (Light/Dark)

**Current State:**
❌ **No dark mode implemented** despite design tokens being defined in `tailwind.config.js`.

**Proposed Dark Mode Implementation:**

#### **Step 1: Enable Dark Mode in Tailwind**
Update `tailwind.config.js`:
```javascript
module.exports = {
  darkMode: 'class', // Enable class-based dark mode
  // ...rest of config
}
```

#### **Step 2: Define Dark Mode Color Tokens**

| Element | Light Mode | Dark Mode |
|---------|-----------|-----------|
| **Page background** | bg-gray-50 | dark:bg-gray-900 |
| **Card background** | bg-white | dark:bg-gray-800 |
| **Text primary** | text-gray-900 | dark:text-gray-100 |
| **Text secondary** | text-gray-700 | dark:text-gray-300 |
| **Text muted** | text-gray-500 | dark:text-gray-400 |
| **Border** | border-gray-200 | dark:border-gray-700 |
| **Divider** | border-gray-300 | dark:border-gray-600 |
| **Primary button bg** | bg-primary-500 | dark:bg-primary-600 |
| **Primary button hover** | hover:bg-primary-600 | dark:hover:bg-primary-500 |
| **Secondary button bg** | bg-gray-600 | dark:bg-gray-700 |

#### **Step 3: Update Component Base Classes**

**Card:**
```tsx
<div className="bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg shadow-sm">
```

**Button Primary:**
```tsx
<button className="bg-primary-500 dark:bg-primary-600 hover:bg-primary-600 dark:hover:bg-primary-500 text-white">
```

**Text:**
```tsx
<h2 className="text-gray-900 dark:text-gray-100">
<p className="text-gray-700 dark:text-gray-300">
```

#### **Step 4: Theme Switcher Component**
Create `ThemeToggle.tsx` component for user preference:
```tsx
const ThemeToggle = () => {
  const [theme, setTheme] = useState<'light' | 'dark'>('light');

  useEffect(() => {
    const saved = localStorage.getItem('theme');
    const preference = saved || (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
    setTheme(preference);
    document.documentElement.classList.toggle('dark', preference === 'dark');
  }, []);

  const toggleTheme = () => {
    const newTheme = theme === 'light' ? 'dark' : 'light';
    setTheme(newTheme);
    localStorage.setItem('theme', newTheme);
    document.documentElement.classList.toggle('dark', newTheme === 'dark');
  };

  return (
    <button onClick={toggleTheme} className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800">
      {theme === 'light' ? <Moon /> : <Sun />}
    </button>
  );
};
```

#### **Step 5: Priority Components for Dark Mode**
Start with critical user-facing components:
1. **AppLayout** (header, sidebar, main container)
2. **Cards** (project cards, stat cards, content cards)
3. **Buttons** (all variants)
4. **Forms** (inputs, textareas, selects)
5. **Modals** (all modal dialogs)
6. **Navigation** (sidebar links, breadcrumbs)

**Implementation strategy:**
- Add dark mode classes incrementally (non-breaking)
- Test contrast ratios (WCAG AA minimum 4.5:1 for text)
- Verify all interactive states (hover, focus, active, disabled)

---

## 3. Proposed Design Tokens

### 3.1 Spacing Scale

```javascript
// tailwind.config.js extension
spacing: {
  // Component-specific tokens
  'touch-target': '44px',        // WCAG minimum touch target
  'button-padding-x': '1rem',    // 16px horizontal
  'button-padding-y': '0.75rem', // 12px vertical
  'card-compact': '1rem',        // 16px
  'card-default': '1.5rem',      // 24px
  'card-spacious': '2rem',       // 32px
  'section-gap': '2rem',         // 32px
  'form-field-gap': '1rem',      // 16px
  'icon-text-gap': '0.5rem',     // 8px
}
```

---

### 3.2 Color Palette (Refined)

```javascript
colors: {
  // Brand primary (Artemis teal - use for all primary actions)
  primary: {
    50: '#F0FDFA',
    100: '#CCFBF1',
    200: '#99F6E4',
    300: '#5EEAD4',
    400: '#2DD4BF',
    500: '#14B8A6',  // DEFAULT
    600: '#0D9488',
    700: '#0F766E',
    800: '#115E59',
    900: '#134E4A'
  },

  // Neutral grays (used for text, borders, backgrounds)
  gray: {
    50: '#F9FAFB',   // Page background (light mode)
    100: '#F3F4F6',  // Hover backgrounds
    200: '#E5E7EB',  // Borders
    300: '#D1D5DB',  // Disabled states
    400: '#9CA3AF',  // Placeholder text
    500: '#6B7280',  // Secondary text
    600: '#4B5563',  // Body text (emphasis)
    700: '#374151',  // Body text (default)
    800: '#1F2937',  // Card bg (dark mode)
    900: '#111827'   // Headings (dark mode bg)
  },

  // Semantic colors (standardized)
  success: {
    50: '#F0FDF4',
    100: '#DCFCE7',
    500: '#10B981',
    600: '#059669',  // Use for success states
    900: '#064E3B'
  },

  warning: {
    50: '#FFFBEB',
    100: '#FEF3C7',
    500: '#F59E0B',
    600: '#D97706',  // Use for warning states
    900: '#78350F'
  },

  error: {
    50: '#FEF2F2',
    100: '#FEE2E2',
    500: '#EF4444',
    600: '#DC2626',  // Use for error states
    900: '#7F1D1D'
  },

  info: {
    50: '#EFF6FF',
    100: '#DBEAFE',
    500: '#3B82F6',
    600: '#2563EB',  // Use for info states (non-action)
    900: '#1E3A8A'
  }
}
```

---

### 3.3 Font Sizes and Weights

```javascript
fontSize: {
  'xs': ['0.75rem', { lineHeight: '1rem' }],      // 12px - captions
  'sm': ['0.875rem', { lineHeight: '1.25rem' }],  // 14px - small text, buttons
  'base': ['1rem', { lineHeight: '1.75rem' }],    // 16px - body
  'lg': ['1.125rem', { lineHeight: '1.75rem' }],  // 18px - H4
  'xl': ['1.25rem', { lineHeight: '1.75rem' }],   // 20px - H3
  '2xl': ['1.5rem', { lineHeight: '2rem' }],      // 24px - H2
  '3xl': ['1.875rem', { lineHeight: '2.25rem' }], // 30px - H1
}

fontWeight: {
  normal: '400',    // Body text
  medium: '500',    // Buttons, emphasis
  semibold: '600',  // H3, H4
  bold: '700'       // H1, H2
}
```

---

### 3.4 Border Radius & Shadows

```javascript
borderRadius: {
  'none': '0',
  'sm': '0.25rem',    // 4px - small elements
  'DEFAULT': '0.5rem', // 8px - buttons, inputs, badges (STANDARD)
  'md': '0.5rem',      // 8px - alias for default
  'lg': '0.75rem',     // 12px - cards, modals
  'xl': '1rem',        // 16px - large cards
  '2xl': '1.5rem',     // 24px - hero sections
  'full': '9999px'     // Circular
}

boxShadow: {
  'sm': '0 1px 2px 0 rgba(0, 0, 0, 0.05)',          // Subtle elevation
  'DEFAULT': '0 2px 8px rgba(0, 0, 0, 0.08)',       // Standard cards
  'md': '0 4px 12px rgba(0, 0, 0, 0.1)',            // Hover states
  'lg': '0 8px 24px rgba(0, 0, 0, 0.12)',           // Modals, dropdowns
  'xl': '0 12px 40px rgba(0, 0, 0, 0.15)',          // Popovers
  'glow-primary': '0 0 20px rgba(20, 184, 166, 0.3)' // Primary action focus
}
```

---

## 4. Component Standardization

### 4.1 Button Component (AccessibleButton - Enhanced)

**File:** `src/components/AccessibleButton.tsx`

**Required Updates:**

1. **Rename variant `primary` to use Artemis teal (not blue-600)**
   ```tsx
   primary: `
     bg-primary-500 dark:bg-primary-600 text-white
     hover:bg-primary-600 dark:hover:bg-primary-500
     focus:ring-primary-500 disabled:bg-primary-300
   `
   ```

2. **Add `destructive` variant (for delete actions)**
   ```tsx
   destructive: `
     bg-red-600 text-white hover:bg-red-700
     focus:ring-red-500 disabled:bg-red-300
   `
   ```

3. **Update size padding to match design tokens**
   ```tsx
   md: 'px-4 py-3 text-sm min-h-[48px]'  // Ensure WCAG touch target
   ```

4. **Add dark mode classes to all variants**

**Usage Rule:** All inline button implementations must be replaced with `<AccessibleButton>`.

---

### 4.2 Card Component (New - To Be Created)

**File:** `src/components/common/Card.tsx`

**Structure:**
```tsx
interface CardProps {
  children: React.ReactNode;
  variant?: 'default' | 'bordered' | 'elevated' | 'ghost';
  padding?: 'compact' | 'default' | 'spacious';
  className?: string;
}

export const Card = ({
  children,
  variant = 'default',
  padding = 'default',
  className = ''
}: CardProps) => {
  const variantClasses = {
    default: 'bg-white dark:bg-gray-800 shadow-sm border border-gray-200 dark:border-gray-700',
    bordered: 'bg-white dark:bg-gray-800 border-2 border-gray-300 dark:border-gray-600',
    elevated: 'bg-white dark:bg-gray-800 shadow-md border border-gray-100 dark:border-gray-700',
    ghost: 'bg-transparent'
  };

  const paddingClasses = {
    compact: 'p-4',
    default: 'p-6',
    spacious: 'p-8'
  };

  return (
    <div className={`rounded-lg ${variantClasses[variant]} ${paddingClasses[padding]} ${className}`}>
      {children}
    </div>
  );
};

// Subcomponents for structure
export const CardHeader = ({ children, className = '' }: { children: React.ReactNode, className?: string }) => (
  <div className={`mb-4 pb-4 border-b border-gray-200 dark:border-gray-700 ${className}`}>
    {children}
  </div>
);

export const CardTitle = ({ children, className = '' }: { children: React.ReactNode, className?: string }) => (
  <h3 className={`text-xl font-semibold text-gray-900 dark:text-gray-100 ${className}`}>
    {children}
  </h3>
);

export const CardContent = ({ children, className = '' }: { children: React.ReactNode, className?: string }) => (
  <div className={className}>
    {children}
  </div>
);

export const CardFooter = ({ children, className = '' }: { children: React.ReactNode, className?: string }) => (
  <div className={`mt-4 pt-4 border-t border-gray-200 dark:border-gray-700 ${className}`}>
    {children}
  </div>
);
```

**Migration Path:**
- All `<div className="card">` → `<Card>`
- All `<div className="bg-white rounded-lg shadow-md p-6">` → `<Card variant="default">`

---

### 4.3 FormField Component (AuthFormField → FormField)

**File:** Rename `src/components/auth/AuthFormField.tsx` → `src/components/common/FormField.tsx`

**Required Updates:**

1. **Add support for textarea, select**
   ```tsx
   type?: 'text' | 'email' | 'password' | 'textarea' | 'select';
   options?: { value: string; label: string }[]; // For select
   rows?: number; // For textarea
   ```

2. **Add dark mode classes**
   ```tsx
   className={`
     w-full px-4 py-3 border-2 border-gray-300 dark:border-gray-600
     bg-white dark:bg-gray-800 text-gray-900 dark:text-gray-100
     rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500
     disabled:bg-gray-50 dark:disabled:bg-gray-900
     placeholder:text-gray-400 dark:placeholder:text-gray-500
   `}
   ```

3. **Standardize error state styling**
   ```tsx
   {error && (
     <p className="mt-2 text-sm text-red-600 dark:text-red-400 flex items-center gap-1">
       <AlertCircle className="w-4 h-4" />
       {error}
     </p>
   )}
   ```

**Migration Path:**
- All `<input type="text" className="...">` → `<FormField type="text" />`
- All `AuthFormField` imports → `FormField`

---

### 4.4 Modal Component (Existing - Minor Refinements)

**File:** `src/components/common/Modal.tsx`

**Suggested Enhancements:**

1. **Add entrance animation**
   ```css
   /* Add to index.css */
   @keyframes modalSlideUp {
     from {
       opacity: 0;
       transform: translateY(20px) scale(0.98);
     }
     to {
       opacity: 1;
       transform: translateY(0) scale(1);
     }
   }

   .modal-enter {
     animation: modalSlideUp 0.2s ease-out;
   }
   ```

2. **Darken backdrop**
   ```tsx
   <div className="fixed inset-0 bg-black bg-opacity-60 dark:bg-opacity-75 ...">
   ```

3. **Add dark mode to modal content**
   ```tsx
   <div className={`
     bg-white dark:bg-gray-800 rounded-lg shadow-xl
     border border-gray-200 dark:border-gray-700
     ${sizeClasses[size]} w-full flex flex-col max-h-[90vh]
     modal-enter
   `}>
   ```

4. **Update header and footer borders**
   ```tsx
   border-b border-gray-200 dark:border-gray-700
   border-t border-gray-200 dark:border-gray-700
   bg-gray-50 dark:bg-gray-900
   ```

---

### 4.5 Status Banners (Unified)

**Current:** `StatusBanner`, `NeedsInputBanner` have inconsistent styling.

**Proposed:** Create unified `Banner` component with variants.

**File:** `src/components/common/Banner.tsx`

```tsx
type BannerVariant = 'info' | 'success' | 'warning' | 'error';

interface BannerProps {
  variant: BannerVariant;
  title: string;
  message: string;
  dismissible?: boolean;
  onDismiss?: () => void;
  actions?: React.ReactNode;
}

const Banner = ({ variant, title, message, dismissible, onDismiss, actions }: BannerProps) => {
  const styles = {
    info: {
      bg: 'bg-blue-50 dark:bg-blue-900/20',
      border: 'border-blue-200 dark:border-blue-800',
      text: 'text-blue-900 dark:text-blue-100',
      icon: 'text-blue-600 dark:text-blue-400'
    },
    success: {
      bg: 'bg-green-50 dark:bg-green-900/20',
      border: 'border-green-200 dark:border-green-800',
      text: 'text-green-900 dark:text-green-100',
      icon: 'text-green-600 dark:text-green-400'
    },
    warning: {
      bg: 'bg-amber-50 dark:bg-amber-900/20',
      border: 'border-amber-200 dark:border-amber-800',
      text: 'text-amber-900 dark:text-amber-100',
      icon: 'text-amber-600 dark:text-amber-400'
    },
    error: {
      bg: 'bg-red-50 dark:bg-red-900/20',
      border: 'border-red-200 dark:border-red-800',
      text: 'text-red-900 dark:text-red-100',
      icon: 'text-red-600 dark:text-red-400'
    }
  };

  const currentStyle = styles[variant];

  return (
    <div className={`${currentStyle.bg} ${currentStyle.border} border-l-4 rounded-r-lg p-4 mb-6`}>
      <div className="flex items-start gap-3">
        <div className={currentStyle.icon}>
          {/* Icon based on variant */}
        </div>
        <div className="flex-1">
          <h4 className={`text-sm font-semibold ${currentStyle.text}`}>{title}</h4>
          <p className={`text-sm ${currentStyle.text} mt-1 opacity-90`}>{message}</p>
          {actions && <div className="mt-3">{actions}</div>}
        </div>
        {dismissible && (
          <button onClick={onDismiss} className={`${currentStyle.icon} hover:opacity-70`}>
            <X className="w-5 h-5" />
          </button>
        )}
      </div>
    </div>
  );
};
```

**Migration:**
- `StatusBanner` → `<Banner variant="warning" />`
- `NeedsInputBanner` → `<Banner variant="warning" />`

---

## 5. Implementation Notes

### 5.1 Non-Breaking Changes (Safe Immediate Implementation)

✅ **Phase 1 - Token Standardization (Week 1)**
- Update `tailwind.config.js` with refined color tokens
- Add spacing tokens to config
- Create utility classes in `index.css` (typography, form inputs)
- **Impact:** No visual changes yet, foundation only

✅ **Phase 2 - Component Updates (Week 2-3)**
- Update `AccessibleButton` to use Artemis teal (`bg-primary-500`)
- Create `Card` component with subcomponents
- Rename and extend `AuthFormField` → `FormField`
- Create `Banner` component
- **Impact:** New components available, old ones still work

✅ **Phase 3 - Page Migration (Week 4-6)**
- Migrate DashboardPage to use new components
- Migrate BillingPage to use new Card + Button
- Migrate LoginPage/RegisterPage to use FormField
- Migrate ProjectCard to use Card component
- **Impact:** Visual consistency improves, no functionality breaks

✅ **Phase 4 - Dark Mode Implementation (Week 7-8)**
- Enable dark mode in Tailwind config
- Add `ThemeToggle` component to AppLayout
- Update core components with dark mode classes
- Test contrast ratios (WCAG AA compliance)
- **Impact:** Optional feature, users can toggle

---

### 5.2 Color Migration Strategy

**Replace all instances:**

| Current | Replace With | Context |
|---------|-------------|---------|
| `bg-blue-600` | `bg-primary-500` | Primary action buttons |
| `text-blue-600` | `text-primary-600` | Primary action links |
| `bg-indigo-600` | `bg-primary-500` | Primary buttons (VerifyEmailPage) |
| `hover:bg-blue-700` | `hover:bg-primary-600` | Button hover states |
| `focus:ring-blue-500` | `focus:ring-primary-500` | Focus indicators |
| `border-blue-300` | `border-primary-300` | Primary borders |

**Retain blue for info states only:**
- `bg-blue-50` → Keep for informational banners (non-action)
- `text-blue-600` → Keep for info icons/text (non-clickable)

**Search & replace commands (for safe batch updates):**
```bash
# Example: Replace primary button color
grep -rl "bg-blue-600" frontend/src/components | xargs sed -i 's/bg-blue-600/bg-primary-500/g'
grep -rl "hover:bg-blue-700" frontend/src/components | xargs sed -i 's/hover:bg-blue-700/hover:bg-primary-600/g'
```

**Manual review required for:**
- Info banners (keep blue)
- Semantic states (success=green, warning=amber, error=red)
- External branding (OAuth buttons use provider colors)

---

### 5.3 Testing Checklist (Per Component Update)

Before marking any component update "complete," verify:

**Visual Regression:**
- [ ] Component renders identically to before (if no design change intended)
- [ ] Hover states work correctly
- [ ] Focus indicators visible (keyboard navigation)
- [ ] Loading states display correctly
- [ ] Disabled states have appropriate opacity

**Accessibility:**
- [ ] Color contrast meets WCAG AA (4.5:1 for text, 3:1 for UI components)
- [ ] Focus indicators visible on all interactive elements
- [ ] Screen reader announcements correct (ARIA labels intact)
- [ ] Keyboard navigation functional (Tab, Enter, Esc)
- [ ] Touch targets ≥44x44px on mobile

**Responsive Design:**
- [ ] Component scales correctly on mobile (320px - 768px)
- [ ] Component scales correctly on tablet (768px - 1024px)
- [ ] Component scales correctly on desktop (1024px+)
- [ ] Text remains readable at all breakpoints
- [ ] No horizontal scroll introduced

**Dark Mode (when implemented):**
- [ ] Component visible in dark mode (sufficient contrast)
- [ ] Borders visible in dark mode
- [ ] Focus states visible in dark mode
- [ ] All text readable (contrast ≥4.5:1)

---

### 5.4 File Structure Changes

**New files to create:**
```
frontend/src/components/common/
  ├── Card.tsx                 (New)
  ├── CardHeader.tsx          (New - or export from Card.tsx)
  ├── CardContent.tsx         (New - or export from Card.tsx)
  ├── CardFooter.tsx          (New - or export from Card.tsx)
  ├── Banner.tsx              (New)
  └── ThemeToggle.tsx         (New - for dark mode)

frontend/src/components/common/
  └── FormField.tsx           (Renamed from AuthFormField)
```

**Files to update:**
```
frontend/tailwind.config.js   (Color tokens, spacing tokens)
frontend/src/index.css        (Typography utilities, form base styles)
frontend/src/components/AccessibleButton.tsx  (Primary color, dark mode)
frontend/src/components/common/Modal.tsx      (Dark mode, animation)
```

**Files to deprecate (after migration):**
```
frontend/src/components/auth/AuthFormField.tsx  (→ FormField.tsx)
frontend/src/styles/auth.css                    (Merge into index.css or component styles)
```

---

## 6. Final Summary

### Expected Impact (Visual Only)

✅ **Consistency Benefits:**
- Single primary color (Artemis teal) across all primary actions
- Predictable spacing rhythm (4px, 8px, 16px, 24px, 32px base scale)
- Unified button sizes and styles
- Consistent card layouts and shadows
- Systematic typography scale (text-xs → text-3xl with defined use cases)

✅ **Usability Improvements:**
- Higher contrast ratios (better readability)
- Larger touch targets (better mobile experience)
- Clearer visual hierarchy (headings, body text, captions distinct)
- More intuitive focus indicators (consistent ring styles)
- Reduced cognitive load (fewer color variations to interpret)

✅ **Accessibility Enhancements:**
- WCAG 2.1 AA compliant contrast ratios maintained
- Dark mode support (when implemented) for user preference
- Consistent keyboard navigation patterns
- Screen reader compatibility preserved
- Touch target compliance (WCAG 2.5.5 Level AAA)

✅ **Maintainability:**
- Fewer component variants to manage
- Design tokens as single source of truth
- Easier onboarding for new developers (clear patterns)
- Reduced CSS specificity conflicts
- Atomic component library (Card, Button, FormField, Banner)

---

### Benefits to Consistency, Usability, and Accessibility

| Dimension | Before (Current) | After (Proposed) | Impact |
|-----------|-----------------|------------------|--------|
| **Color consistency** | 3 primary colors (blue-600, indigo-600, artemis-500) | 1 primary color (artemis-500) | ⭐⭐⭐⭐⭐ High |
| **Button styles** | 3 implementations (CSS classes, component, inline) | 1 component (AccessibleButton) | ⭐⭐⭐⭐⭐ High |
| **Spacing predictability** | Arbitrary values (p-4, p-6, p-8 mixed) | Semantic tokens (compact/default/spacious) | ⭐⭐⭐⭐ Medium-High |
| **Typography scale** | Inconsistent sizes and weights | Systematic scale (H1-H4, body, small, caption) | ⭐⭐⭐⭐ Medium-High |
| **Dark mode support** | None | Full implementation with tokens | ⭐⭐⭐⭐⭐ High |
| **Card structure** | Inconsistent layouts | Unified Card component with subcomponents | ⭐⭐⭐⭐ Medium-High |
| **Form consistency** | Mixed input implementations | Single FormField component | ⭐⭐⭐⭐ Medium-High |
| **Accessibility** | Strong foundation (WCAG 2.1 AA) | Maintained + dark mode support | ⭐⭐⭐⭐ Medium-High |

---

### Risks and Mitigation

| Risk | Likelihood | Mitigation |
|------|-----------|------------|
| **Breaking existing pages** | Low | Incremental migration, no forced updates |
| **Developer confusion during transition** | Medium | Clear migration guide, component documentation |
| **Inconsistency during partial rollout** | High | Migrate by page (complete one page fully before next) |
| **Performance impact (dark mode)** | Low | Use CSS variables for theme switching (no JS re-renders) |
| **Accessibility regression** | Very Low | Automated contrast checks, manual keyboard testing |

---

### Next Steps (Recommended Implementation Order)

1. **Week 1:** Update design tokens (Tailwind config, index.css utilities)
2. **Week 2:** Create new components (Card, Banner, ThemeToggle)
3. **Week 3:** Update existing components (AccessibleButton, Modal, FormField)
4. **Week 4:** Migrate DashboardPage (high visibility, sets standard)
5. **Week 5:** Migrate authentication pages (LoginPage, RegisterPage, VerifyEmailPage)
6. **Week 6:** Migrate BillingPage and ProjectCard components
7. **Week 7:** Implement dark mode on core components
8. **Week 8:** Full dark mode rollout + QA testing
9. **Week 9:** Migrate remaining pages (templates, settings, help)
10. **Week 10:** Final audit, documentation, component storybook

---

## Document Status

**Status:** ✅ Complete - Ready for Review
**Approval Required From:**
- Product Owner (scope alignment)
- Senior Architect (technical feasibility)
- Accessibility Lead (WCAG compliance verification)

**Document Version:** 1.0
**Last Updated:** November 10, 2025
**Next Review:** After Phase 1 completion (Week 1)

---

**End of Design Audit**
